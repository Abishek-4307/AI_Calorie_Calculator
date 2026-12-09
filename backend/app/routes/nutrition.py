"""Phase 6 Nutrition & Macronutrient Calculator API endpoints."""

from datetime import datetime, time, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.food_diary import FoodDiary
from app.models.nutrition import NutritionGoal, NutritionHistory, WaterLog
from app.models.user import User
from app.schemas.food_schema import DailyNutritionResponse
from app.schemas.nutrition_schema import (
    NutritionCalculateRequest,
    NutritionHistoryItemResponse,
    NutritionHistoryListResponse,
    NutritionPreferencesUpdateRequest,
    NutritionSummaryResponse,
    ProteinRangeSchema,
    WaterLogCreateRequest,
    WaterStatusResponse,
)
from app.services.auth_context import get_current_user
from app.services.nutrition_service import (
    PROTEIN_RANGES_BY_GOAL,
    NutritionCalculationError,
    ProfileIncompleteError,
    calculate_daily_macros,
    calculate_fiber,
    calculate_macro_percentages,
    calculate_water,
    resolve_phase5_calorie_target,
)

router = APIRouter(prefix="/api/nutrition", tags=["Nutrition"])


def _today_water_liters(db: Session, user_id: int) -> float:
    today = datetime.now(timezone.utc).date()
    logs = db.scalars(
        select(WaterLog).where(
            WaterLog.user_id == user_id,
            WaterLog.logged_date == today,
        )
    ).all()
    return round(sum(item.amount_liters for item in logs), 2)


def _build_water_status(target_liters: float, consumed_liters: float) -> WaterStatusResponse:
    remaining = round(max(0.0, target_liters - consumed_liters), 2)
    pct = min(100, round((consumed_liters / target_liters) * 100)) if target_liters > 0 else 0
    return WaterStatusResponse(
        water_target_liters=round(target_liters, 2),
        water_target_ml=int(round(target_liters * 1000)),
        water_consumed_liters=round(consumed_liters, 2),
        water_consumed_ml=int(round(consumed_liters * 1000)),
        water_remaining_liters=remaining,
        water_remaining_ml=int(round(remaining * 1000)),
        progress_percentage=pct,
    )


def _upsert_goal_and_record_history(
    db: Session,
    user_id: int,
    calc: dict,
    record_history: bool = True,
) -> NutritionGoal:
    goal = db.scalar(select(NutritionGoal).where(NutritionGoal.user_id == user_id))
    if not goal:
        goal = NutritionGoal(
            user_id=user_id,
            plan_type=calc["plan_type"],
            daily_calories=calc["daily_calories"],
            protein_grams=calc["protein_grams"],
            carbohydrates_grams=calc["carbohydrates_grams"],
            fat_grams=calc["fat_grams"],
            fiber_grams=calc["fiber_grams"],
            water_liters=calc["water_liters"],
            protein_percentage=calc["protein_percentage"],
            carbohydrates_percentage=calc["carbohydrates_percentage"],
            fat_percentage=calc["fat_percentage"],
            protein_g_per_kg=calc["protein_g_per_kg"],
        )
        db.add(goal)
    else:
        goal.plan_type = calc["plan_type"]
        goal.daily_calories = calc["daily_calories"]
        goal.protein_grams = calc["protein_grams"]
        goal.carbohydrates_grams = calc["carbohydrates_grams"]
        goal.fat_grams = calc["fat_grams"]
        goal.fiber_grams = calc["fiber_grams"]
        goal.water_liters = calc["water_liters"]
        goal.protein_percentage = calc["protein_percentage"]
        goal.carbohydrates_percentage = calc["carbohydrates_percentage"]
        goal.fat_percentage = calc["fat_percentage"]
        goal.protein_g_per_kg = calc["protein_g_per_kg"]

    if record_history:
        db.add(
            NutritionHistory(
                user_id=user_id,
                plan_type=calc["plan_type"],
                fitness_goal=calc["fitness_goal"],
                daily_calories=calc["daily_calories"],
                protein_grams=calc["protein_grams"],
                carbohydrates_grams=calc["carbohydrates_grams"],
                fat_grams=calc["fat_grams"],
                fiber_grams=calc["fiber_grams"],
                water_liters=calc["water_liters"],
                protein_percentage=calc["protein_percentage"],
                carbohydrates_percentage=calc["carbohydrates_percentage"],
                fat_percentage=calc["fat_percentage"],
            )
        )

    db.commit()
    db.refresh(goal)
    return goal


def _format_summary_from_goal(
    db: Session,
    user_id: int,
    goal: NutritionGoal,
    phase5: dict,
) -> NutritionSummaryResponse:
    consumed_water = _today_water_liters(db, user_id)
    rec_range = PROTEIN_RANGES_BY_GOAL.get(
        phase5["fitness_goal"],
        PROTEIN_RANGES_BY_GOAL["Maintain Weight"],
    )
    pcts = calculate_macro_percentages(
        goal.protein_grams,
        goal.carbohydrates_grams,
        goal.fat_grams,
    )
    water_info = calculate_water(phase5["weight_kg"], custom_water_liters=goal.water_liters)
    fiber_info = calculate_fiber(goal.daily_calories, custom_fiber_grams=goal.fiber_grams)

    return NutritionSummaryResponse(
        id=goal.id,
        plan_type=goal.plan_type,
        fitness_goal=phase5["fitness_goal"],
        weight_kg=phase5["weight_kg"],
        daily_calories=goal.daily_calories,
        phase5_calorie_target=phase5["daily_calories"],
        calorie_target_out_of_sync=(goal.daily_calories != phase5["daily_calories"]),
        protein_grams=goal.protein_grams,
        carbohydrates_grams=goal.carbohydrates_grams,
        fat_grams=goal.fat_grams,
        fiber_grams=goal.fiber_grams,
        water_liters=goal.water_liters,
        water_ml=water_info["water_ml"],
        protein_percentage=goal.protein_percentage,
        carbohydrates_percentage=goal.carbohydrates_percentage,
        fat_percentage=goal.fat_percentage,
        protein_g_per_kg=goal.protein_g_per_kg
        or round(goal.protein_grams / phase5["weight_kg"], 2),
        protein_recommended_range=ProteinRangeSchema(**rec_range),
        total_macro_calories=pcts["total_macro_calories"],
        protein_note=(
            f"Estimated protein target within {rec_range['min']}–{rec_range['max']} g/kg "
            f"guidance for '{phase5['fitness_goal']}'."
        ),
        fiber_note=fiber_info["note"],
        water_note=water_info["note"],
        disclaimer=(
            "All nutrition targets are general estimates derived from your Phase 5 calorie target "
            "and profile—not medical or disease-specific dietary prescriptions."
        ),
        is_estimate=True,
        water_status=_build_water_status(goal.water_liters, consumed_water),
        updated_at=goal.updated_at,
    )


def _run_calculation_and_save(
    db: Session,
    user_id: int,
    payload: NutritionCalculateRequest,
    record_history: bool = True,
) -> NutritionSummaryResponse:
    try:
        phase5 = resolve_phase5_calorie_target(db, user_id)
        calc = calculate_daily_macros(
            daily_calories=phase5["daily_calories"],
            weight_kg=phase5["weight_kg"],
            fitness_goal=phase5["fitness_goal"],
            plan_type=payload.plan_type,
            protein_percentage=payload.protein_percentage,
            carbohydrates_percentage=payload.carbohydrates_percentage,
            fat_percentage=payload.fat_percentage,
            protein_g_per_kg=payload.protein_g_per_kg,
            custom_protein_grams=payload.protein_grams,
            custom_fiber_grams=payload.fiber_grams,
            custom_water_liters=payload.water_liters,
        )
    except ProfileIncompleteError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except NutritionCalculationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    goal = _upsert_goal_and_record_history(db, user_id, calc, record_history=record_history)
    return _format_summary_from_goal(db, user_id, goal, phase5)


@router.post(
    "/calculate",
    response_model=NutritionSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Calculate daily nutrition and macronutrient targets",
    description="Obtains daily calories from Phase 5 automatically, calculates protein, carbs, fat, fiber, and water targets, saves the user's NutritionGoal, and records history.",
)
def calculate_nutrition(
    payload: NutritionCalculateRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = payload or NutritionCalculateRequest()
    return _run_calculation_and_save(db, current_user.user_id, req, record_history=True)


@router.get(
    "/summary",
    response_model=NutritionSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get latest nutrition targets and water progress",
    description="Returns the authenticated user's saved NutritionGoal (auto-initializing from Phase 5 on first visit), Phase 5 sync status, and today's water consumption.",
)
def get_nutrition_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        phase5 = resolve_phase5_calorie_target(db, current_user.user_id)
    except ProfileIncompleteError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except NutritionCalculationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    goal = db.scalar(
        select(NutritionGoal).where(NutritionGoal.user_id == current_user.user_id)
    )
    if not goal:
        return _run_calculation_and_save(
            db,
            current_user.user_id,
            NutritionCalculateRequest(plan_type="Balanced Diet"),
            record_history=True,
        )

    return _format_summary_from_goal(db, current_user.user_id, goal, phase5)


@router.put(
    "/preferences",
    response_model=NutritionSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Update nutrition and macro preferences",
    description="Updates macro distribution, protein target, water goal, and fiber goal consistently with the Phase 5 calorie target.",
)
def update_nutrition_preferences(
    payload: NutritionPreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _run_calculation_and_save(db, current_user.user_id, payload, record_history=True)


@router.get(
    "/history",
    response_model=NutritionHistoryListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get nutrition calculation history",
    description="Returns previously calculated nutrition targets stored in PostgreSQL for the authenticated user.",
)
def get_nutrition_history(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(NutritionHistory)
        .where(NutritionHistory.user_id == current_user.user_id)
        .order_by(NutritionHistory.calculated_at.desc(), NutritionHistory.history_id.desc())
        .limit(limit)
    ).all()

    return NutritionHistoryListResponse(
        count=len(rows),
        history=[NutritionHistoryItemResponse.model_validate(r) for r in rows],
    )


@router.post(
    "/water",
    response_model=WaterStatusResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log daily water intake",
    description="Records a water intake entry for today in PostgreSQL and returns updated progress.",
)
def log_water_intake(
    payload: WaterLogCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    liters = (
        round(payload.amount_liters, 3)
        if payload.amount_liters is not None
        else round(payload.amount_ml / 1000.0, 3)
    )
    today = datetime.now(timezone.utc).date()
    db.add(
        WaterLog(
            user_id=current_user.user_id,
            amount_liters=liters,
            logged_date=today,
        )
    )
    db.commit()

    goal = db.scalar(select(NutritionGoal).where(NutritionGoal.user_id == current_user.user_id))
    target_liters = goal.water_liters if goal else 2.8
    consumed = _today_water_liters(db, current_user.user_id)
    return _build_water_status(target_liters, consumed)


@router.delete(
    "/water/today",
    response_model=WaterStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset today's water logs",
    description="Clears today's logged water entries for the authenticated user.",
)
def reset_today_water(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    today = datetime.now(timezone.utc).date()
    db.execute(
        delete(WaterLog).where(
            WaterLog.user_id == current_user.user_id,
            WaterLog.logged_date == today,
        )
    )
    db.commit()
    goal = db.scalar(select(NutritionGoal).where(NutritionGoal.user_id == current_user.user_id))
    target_liters = goal.water_liters if goal else 2.8
    return _build_water_status(target_liters, 0.0)


@router.get(
    "/daily",
    response_model=DailyNutritionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get daily nutrition totals and targets",
    description="Aggregates today's consumed nutrients from PostgreSQL food_diary and water_logs alongside the user's NutritionGoal.",
)
def get_daily_nutrition(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    today = datetime.now(timezone.utc).date()
    start_dt = datetime.combine(today, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(today, time.max, tzinfo=timezone.utc)

    entries = db.scalars(
        select(FoodDiary).where(
            FoodDiary.user_id == current_user.user_id,
            FoodDiary.consumed_at >= start_dt,
            FoodDiary.consumed_at <= end_dt,
        )
    ).all()

    goal = db.scalar(select(NutritionGoal).where(NutritionGoal.user_id == current_user.user_id))
    water_consumed = _today_water_liters(db, current_user.user_id)

    return DailyNutritionResponse(
        calories=round(sum(e.total_calories for e in entries), 1),
        calorie_target=float(goal.daily_calories) if goal else 2150.0,
        protein=round(sum(e.total_protein for e in entries), 1),
        protein_target=goal.protein_grams if goal else 150.0,
        carbohydrates=round(sum(e.total_carbohydrates for e in entries), 1),
        carbohydrate_target=goal.carbohydrates_grams if goal else 220.0,
        fat=round(sum(e.total_fat for e in entries), 1),
        fat_target=goal.fat_grams if goal else 68.0,
        fiber=round(sum(e.total_fiber for e in entries), 1),
        fiber_target=goal.fiber_grams if goal else 30.0,
        water=water_consumed,
        water_target=goal.water_liters if goal else 2.8,
        note="Daily nutrients from PostgreSQL paired with your Phase 6 nutrition targets.",
    )
