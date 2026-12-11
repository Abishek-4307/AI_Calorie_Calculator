"""Phase 10 Food Diary CRUD, meal grouping, daily nutrition summary, and history endpoints."""

from collections import defaultdict
from datetime import date as date_type, datetime, time, timezone
import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.calorie_record import CaloriePreference
from app.models.food import Food
from app.models.food_diary import FoodDiary
from app.models.nutrition import NutritionGoal
from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.diary_schema import (
    DiaryCreateRequest,
    DiaryEntryResponse,
    DiaryHistoryDay,
    DiaryHistoryResponse,
    DiaryListResponse,
    DiarySummaryResponse,
    DiaryUpdateRequest,
    MealGroupSummary,
    MealTotalSummary,
    NutrientProgressItem,
)
from app.services.auth_context import get_current_user
from app.services.calorie_service import (
    CalorieCalculationError,
    FullCaloriePlanInput,
    build_calorie_plan,
)
from app.services.unit_utils import compute_grams_per_unit, format_serving_snapshot

router = APIRouter(prefix="/api/diary", tags=["Food Diary"])

MEAL_ORDER = ["Breakfast", "Lunch", "Evening Snacks", "Dinner"]


def _resolve_target_date(date_param: date_type | None, entry_date: date_type | None) -> date_type:
    target = date_param or entry_date or datetime.now(timezone.utc).date()
    if target > datetime.now(timezone.utc).date():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Diary date cannot be in the future.",
        )
    return target


def _compute_nutritional_totals_from_grams(food: Food, quantity_grams: float) -> dict[str, float]:
    factor = float(quantity_grams) / 100.0
    return {
        "total_calories": round(food.calories_per_100g * factor, 2),
        "total_protein": round(food.protein_per_100g * factor, 2),
        "total_carbohydrates": round(food.carbohydrates_per_100g * factor, 2),
        "total_fat": round(food.fat_per_100g * factor, 2),
        "total_fiber": round(food.fiber_per_100g * factor, 2),
    }


def _group_entries_by_meal(entries: list[FoodDiary]) -> dict[str, MealGroupSummary]:
    buckets: dict[str, list[FoodDiary]] = {m: [] for m in MEAL_ORDER}
    for e in entries:
        key = e.meal_type if e.meal_type in buckets else "Breakfast"
        buckets[key].append(e)

    result: dict[str, MealGroupSummary] = {}
    for meal_name in MEAL_ORDER:
        items = buckets[meal_name]
        result[meal_name] = MealGroupSummary(
            meal_type=meal_name,
            count=len(items),
            total_calories=round(sum(x.total_calories for x in items), 2),
            total_protein=round(sum(x.total_protein for x in items), 2),
            total_carbohydrates=round(sum(x.total_carbohydrates for x in items), 2),
            total_fat=round(sum(x.total_fat for x in items), 2),
            total_fiber=round(sum(x.total_fiber for x in items), 2),
            entries=[DiaryEntryResponse.model_validate(x) for x in items],
        )
    return result


def _get_daily_targets(db: Session, user: User) -> tuple[int, dict[str, float], str]:
    """
    Resolve dynamic Phase 5 calorie target and Phase 6 macro/fiber targets for the authenticated user.
    If calorie target changes in Phase 5, the summary reflects the new target immediately.
    """
    nutrition_goal = db.scalar(
        select(NutritionGoal).where(NutritionGoal.user_id == user.user_id)
    )
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.user_id))

    daily_calories: int | None = None
    source_parts: list[str] = []

    if profile and profile.is_completed:
        pref = db.scalar(
            select(CaloriePreference).where(CaloriePreference.user_id == user.user_id)
        )
        try:
            plan = build_calorie_plan(
                FullCaloriePlanInput(
                    age=profile.age,
                    gender=profile.gender,
                    height_cm=profile.height,
                    weight_kg=profile.current_weight,
                    target_weight_kg=profile.target_weight,
                    activity_level=profile.activity_level,
                    fitness_goal=profile.fitness_goal,
                    deficit_mode=pref.deficit_mode if pref else "kcal",
                    deficit_value=pref.deficit_value if pref else 500.0,
                    surplus_kcal=pref.surplus_kcal if pref else 300.0,
                    weekly_rate_kg=pref.weekly_rate_kg if pref else 0.5,
                    custom_bmr=pref.custom_bmr if pref else None,
                )
            )
            sel = plan["personalized_summary"].get("selected_calorie_target")
            if sel:
                daily_calories = int(sel)
                source_parts.append("Phase 5 Calorie Plan")
        except CalorieCalculationError:
            pass

    if daily_calories is None:
        if nutrition_goal:
            daily_calories = int(nutrition_goal.daily_calories)
            source_parts.append("Phase 6 Nutrition Goal")
        else:
            daily_calories = 2150
            source_parts.append("Default Estimate")

    if nutrition_goal:
        macros = {
            "protein": float(nutrition_goal.protein_grams),
            "carbohydrates": float(nutrition_goal.carbohydrates_grams),
            "fat": float(nutrition_goal.fat_grams),
            "fiber": float(nutrition_goal.fiber_grams),
        }
        if "Phase 6 Nutrition Goal" not in source_parts:
            source_parts.append("Phase 6 Nutrition Goal")
    else:
        # Derive balanced 25/45/30 estimates dynamically from daily_calories
        macros = {
            "protein": round((daily_calories * 0.25) / 4.0, 1),
            "carbohydrates": round((daily_calories * 0.45) / 4.0, 1),
            "fat": round((daily_calories * 0.30) / 9.0, 1),
            "fiber": round((daily_calories / 1000.0) * 14.0, 1),
        }

    return daily_calories, macros, " + ".join(source_parts)


def _nutrient_progress(name: str, unit: str, target: float, consumed: float) -> NutrientProgressItem:
    t = max(round(target, 1), 0.0)
    c = round(consumed, 1)
    remaining = max(0.0, round(t - c, 1))
    excess = max(0.0, round(c - t, 1))
    pct = round((c / t) * 100.0, 1) if t > 0 else 0.0
    return NutrientProgressItem(
        name=name,
        unit=unit,
        target=t,
        consumed=c,
        remaining=remaining,
        excess=excess,
        is_over_target=c > t,
        progress_percent=pct,
    )


@router.get(
    "",
    response_model=DiaryListResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve daily food diary entries",
    description="Fetches food diary entries for the authenticated user for YYYY-MM-DD, grouped by meal along with daily macro totals.",
)
def get_daily_diary(
    date: date_type | None = Query(default=None, description="Date filter (YYYY-MM-DD)"),
    entry_date: date_type | None = Query(default=None, description="Alias for date filter (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_date = _resolve_target_date(date, entry_date)
    start_dt = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(target_date, time.max, tzinfo=timezone.utc)

    entries = db.scalars(
        select(FoodDiary)
        .where(
            FoodDiary.user_id == current_user.user_id,
            FoodDiary.consumed_at >= start_dt,
            FoodDiary.consumed_at <= end_dt,
        )
        .order_by(FoodDiary.consumed_at.asc(), FoodDiary.entry_id.asc())
    ).all()

    return DiaryListResponse(
        date=target_date.isoformat(),
        count=len(entries),
        total_calories=round(sum(e.total_calories for e in entries), 2),
        total_protein=round(sum(e.total_protein for e in entries), 2),
        total_carbohydrates=round(sum(e.total_carbohydrates for e in entries), 2),
        total_fat=round(sum(e.total_fat for e in entries), 2),
        total_fiber=round(sum(e.total_fiber for e in entries), 2),
        entries=[DiaryEntryResponse.model_validate(e) for e in entries],
        meals=_group_entries_by_meal(list(entries)),
    )


@router.get(
    "/summary",
    response_model=DiarySummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get daily calorie and macronutrient summary",
    description="Compares consumed calories, protein, carbs, fat, and fiber against live Phase 5 & Phase 6 targets, including meal-wise totals and remaining/excess amounts.",
)
def get_daily_diary_summary(
    date: date_type | None = Query(default=None, description="Summary date (YYYY-MM-DD)"),
    entry_date: date_type | None = Query(default=None, description="Alias for summary date"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_date = _resolve_target_date(date, entry_date)
    start_dt = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(target_date, time.max, tzinfo=timezone.utc)

    entries = db.scalars(
        select(FoodDiary).where(
            FoodDiary.user_id == current_user.user_id,
            FoodDiary.consumed_at >= start_dt,
            FoodDiary.consumed_at <= end_dt,
        )
    ).all()

    daily_calorie_target, macro_targets, target_source = _get_daily_targets(db, current_user)
    calories_consumed = round(sum(e.total_calories for e in entries), 1)
    remaining_calories = max(0.0, round(daily_calorie_target - calories_consumed, 1))
    excess_calories = max(0.0, round(calories_consumed - daily_calorie_target, 1))
    cal_pct = round((calories_consumed / daily_calorie_target) * 100.0, 1) if daily_calorie_target > 0 else 0.0

    grouped = _group_entries_by_meal(list(entries))
    meal_totals: list[MealTotalSummary] = []
    for meal_name in MEAL_ORDER:
        g = grouped[meal_name]
        share = round((g.total_calories / calories_consumed) * 100.0, 1) if calories_consumed > 0 else 0.0
        meal_totals.append(
            MealTotalSummary(
                meal_type=meal_name,
                count=g.count,
                calories=round(g.total_calories, 1),
                protein=round(g.total_protein, 1),
                carbohydrates=round(g.total_carbohydrates, 1),
                fat=round(g.total_fat, 1),
                fiber=round(g.total_fiber, 1),
                calorie_share_percent=share,
            )
        )

    return DiarySummaryResponse(
        date=target_date.isoformat(),
        daily_calorie_target=daily_calorie_target,
        calories_consumed=calories_consumed,
        remaining_calories=remaining_calories,
        excess_calories=excess_calories,
        is_over_target=calories_consumed > daily_calorie_target,
        calorie_progress_percent=cal_pct,
        protein=_nutrient_progress("Protein", "g", macro_targets["protein"], sum(e.total_protein for e in entries)),
        carbohydrates=_nutrient_progress(
            "Carbohydrates", "g", macro_targets["carbohydrates"], sum(e.total_carbohydrates for e in entries)
        ),
        fat=_nutrient_progress("Fat", "g", macro_targets["fat"], sum(e.total_fat for e in entries)),
        fiber=_nutrient_progress("Fiber", "g", macro_targets["fiber"], sum(e.total_fiber for e in entries)),
        meal_totals=meal_totals,
        target_source=target_source,
    )


@router.get(
    "/history",
    response_model=DiaryHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve paginated food diary history",
    description="Returns authenticated user's food diary entries grouped by day across an optional date range.",
)
def get_diary_history(
    start_date: date_type | None = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: date_type | None = Query(default=None, description="End date YYYY-MM-DD"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date cannot be after end_date.",
        )

    stmt = select(FoodDiary).where(FoodDiary.user_id == current_user.user_id)
    if start_date:
        stmt = stmt.where(FoodDiary.consumed_at >= datetime.combine(start_date, time.min, tzinfo=timezone.utc))
    if end_date:
        stmt = stmt.where(FoodDiary.consumed_at <= datetime.combine(end_date, time.max, tzinfo=timezone.utc))

    total_entries = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    total_pages = max(1, math.ceil(total_entries / page_size)) if total_entries else 1
    offset = (page - 1) * page_size

    rows = db.scalars(
        stmt.order_by(FoodDiary.consumed_at.desc(), FoodDiary.entry_id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()

    by_day: dict[str, list[FoodDiary]] = defaultdict(list)
    for row in rows:
        day_str = row.consumed_at.astimezone(timezone.utc).date().isoformat() if row.consumed_at.tzinfo else row.consumed_at.date().isoformat()
        by_day[day_str].append(row)

    days = [
        DiaryHistoryDay(
            date=day_str,
            entry_count=len(items),
            total_calories=round(sum(x.total_calories for x in items), 2),
            total_protein=round(sum(x.total_protein for x in items), 2),
            total_carbohydrates=round(sum(x.total_carbohydrates for x in items), 2),
            total_fat=round(sum(x.total_fat for x in items), 2),
            total_fiber=round(sum(x.total_fiber for x in items), 2),
            entries=[DiaryEntryResponse.model_validate(x) for x in items],
        )
        for day_str, items in sorted(by_day.items(), reverse=True)
    ]

    return DiaryHistoryResponse(
        page=page,
        page_size=page_size,
        total_entries=total_entries,
        total_pages=total_pages,
        days=days,
    )


@router.post(
    "",
    response_model=DiaryEntryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add food diary entry",
    description="Logs a food item into the authenticated user's food diary using backend PostgreSQL nutrition calculation and historical snapshots.",
)
def add_diary_entry(
    payload: DiaryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == payload.food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {payload.food_id} was not found.",
        )

    base_serving_g = food.default_serving_size if food.default_serving_size and food.default_serving_size > 0 else 100.0
    grams_per_unit = compute_grams_per_unit(
        food.default_serving_size,
        getattr(food, "reference_quantity", None),
        getattr(food, "unit_type", None),
    )
    resolved_unit_name = (payload.unit_name or getattr(food, "serving_unit", None) or "grams").strip()

    if payload.quantity_grams is not None:
        grams = round(float(payload.quantity_grams), 2)
        multiplier = round(grams / base_serving_g, 3)
        unit_qty = (
            round(float(payload.unit_quantity), 2)
            if payload.unit_quantity is not None
            else round(grams / grams_per_unit, 2)
        )
    elif payload.unit_quantity is not None:
        unit_qty = round(float(payload.unit_quantity), 2)
        grams = round(unit_qty * grams_per_unit, 2)
        if grams <= 0 or grams > 5000:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Computed weight must be greater than 0 g and at most 5,000 g.",
            )
        multiplier = round(grams / base_serving_g, 3)
    else:
        multiplier = round(float(payload.quantity or 1.0), 3)
        grams = round(base_serving_g * multiplier, 2)
        unit_qty = round(grams / grams_per_unit, 2)

    serving_snapshot = format_serving_snapshot(unit_qty, resolved_unit_name, grams)
    totals = _compute_nutritional_totals_from_grams(food, grams)
    consumed_ts = payload.consumed_at or datetime.now(timezone.utc)

    entry = FoodDiary(
        user_id=current_user.user_id,
        food_id=food.food_id,
        meal_type=payload.meal_type,
        quantity=max(0.01, multiplier),
        quantity_grams=grams,
        unit_quantity=unit_qty,
        unit_name=resolved_unit_name[:30],
        food_name_snapshot=food.food_name,
        serving_size_snapshot=serving_snapshot[:60],
        source=payload.source,
        consumed_at=consumed_ts,
        **totals,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return DiaryEntryResponse.model_validate(entry)


@router.put(
    "/{entry_id}",
    response_model=DiaryEntryResponse,
    status_code=status.HTTP_200_OK,
    summary="Update food diary entry quantity, meal, or date",
    description="Updates quantity_grams/quantity, meal_type, or consumed_at for an owned diary entry while preserving snapshot nutrition ratios.",
)
def update_diary_entry(
    entry_id: int,
    payload: DiaryUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = db.scalar(select(FoodDiary).where(FoodDiary.entry_id == entry_id))
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} was not found.",
        )
    if entry.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to modify another user's diary entry.",
        )

    if payload.meal_type is not None:
        entry.meal_type = payload.meal_type

    if payload.consumed_at is not None:
        entry.consumed_at = payload.consumed_at

    # Scale from existing entry snapshot so updating the foods catalog later never alters historical records
    old_grams = entry.quantity_grams if entry.quantity_grams and entry.quantity_grams > 0 else 100.0
    old_unit_qty = entry.unit_quantity if entry.unit_quantity and entry.unit_quantity > 0 else old_grams
    active_unit_name = (payload.unit_name or entry.unit_name or "grams").strip()

    ratio: float | None = None
    if payload.unit_quantity is not None and payload.quantity_grams is None:
        new_unit_qty = round(float(payload.unit_quantity), 2)
        ratio = new_unit_qty / old_unit_qty
        new_grams = round(old_grams * ratio, 2)
        if new_grams <= 0 or new_grams > 5000:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Updated weight must be greater than 0 g and at most 5,000 g.",
            )
        entry.quantity = max(0.01, round(entry.quantity * ratio, 3))
    elif payload.quantity_grams is not None:
        new_grams = round(float(payload.quantity_grams), 2)
        ratio = new_grams / old_grams
        new_unit_qty = (
            round(float(payload.unit_quantity), 2)
            if payload.unit_quantity is not None
            else (
                new_grams
                if active_unit_name.lower() in ("grams", "gram", "g")
                else round(old_unit_qty * ratio, 2)
            )
        )
        entry.quantity = max(0.01, round(entry.quantity * ratio, 3))
    elif payload.quantity is not None:
        old_mult = entry.quantity if entry.quantity and entry.quantity > 0 else 1.0
        new_mult = round(float(payload.quantity), 3)
        ratio = new_mult / old_mult
        new_grams = round(old_grams * ratio, 2)
        new_unit_qty = round(old_unit_qty * ratio, 2)
        entry.quantity = new_mult

    if ratio is not None:
        entry.quantity_grams = new_grams
        entry.unit_quantity = new_unit_qty
        entry.unit_name = active_unit_name[:30]
        entry.serving_size_snapshot = format_serving_snapshot(
            new_unit_qty, active_unit_name, new_grams
        )[:60]
        entry.total_calories = round(entry.total_calories * ratio, 2)
        entry.total_protein = round(entry.total_protein * ratio, 2)
        entry.total_carbohydrates = round(entry.total_carbohydrates * ratio, 2)
        entry.total_fat = round(entry.total_fat * ratio, 2)
        entry.total_fiber = round(entry.total_fiber * ratio, 2)

    db.commit()
    db.refresh(entry)
    return DiaryEntryResponse.model_validate(entry)


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete food diary entry",
    description="Removes a food diary entry owned by the authenticated user from PostgreSQL.",
)
def delete_diary_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = db.scalar(select(FoodDiary).where(FoodDiary.entry_id == entry_id))
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} was not found.",
        )
    if entry.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete another user's diary entry.",
        )

    db.delete(entry)
    db.commit()
    return {"message": f"Diary entry {entry_id} deleted successfully."}
