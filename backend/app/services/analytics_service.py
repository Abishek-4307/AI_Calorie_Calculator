"""
Phase 11 Dashboard & Analytics Service.

Performs SQL-aggregated queries strictly scoped to the authenticated user:
- Dashboard daily/date-range summary against live Phase 5/6 targets
- Meal-wise calorie distribution
- Weekly analytics (7 days) preserving unlogged days as `None` (never faked as 0 kcal)
- Monthly analytics averaged across recorded days only
- Weight progress overview from WeightHistory & UserProfile
- Paginated recent food activity
"""

from calendar import month_name, monthrange
from collections import defaultdict
from datetime import date as date_type, datetime, time, timedelta, timezone
import math
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.calorie_record import CalorieHistory
from app.models.food_diary import FoodDiary
from app.models.profile import UserProfile
from app.models.user import User
from app.models.weight_history import WeightHistory
from app.routes.diary import MEAL_ORDER, _get_daily_targets, _nutrient_progress


def _today_utc() -> date_type:
    return datetime.now(timezone.utc).date()


def validate_date_or_range(
    date_param: date_type | None = None,
    start_date: date_type | None = None,
    end_date: date_type | None = None,
) -> tuple[date_type, date_type]:
    today = _today_utc()
    if start_date and end_date:
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="start_date cannot be after end_date.",
            )
        if end_date > today:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="end_date cannot be in the future.",
            )
        return start_date, end_date

    if start_date:
        if start_date > today:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="start_date cannot be in the future.",
            )
        return start_date, today

    target = date_param or today
    if target > today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected date cannot be in the future.",
        )
    return target, target


def _resolve_target_for_date(
    db: Session,
    user_id: int,
    target_date: date_type,
    fallback_target: int,
) -> int:
    end_dt = datetime.combine(target_date, time.max, tzinfo=timezone.utc)
    hist = db.scalar(
        select(CalorieHistory)
        .where(
            CalorieHistory.user_id == user_id,
            CalorieHistory.calculated_at <= end_dt,
            CalorieHistory.selected_target.is_not(None),
        )
        .order_by(CalorieHistory.calculated_at.desc(), CalorieHistory.history_id.desc())
        .limit(1)
    )
    if hist and hist.selected_target:
        return int(hist.selected_target)
    return fallback_target


def get_dashboard_summary_data(
    db: Session,
    user: User,
    date_param: date_type | None = None,
    start_date: date_type | None = None,
    end_date: date_type | None = None,
) -> dict:
    s_date, e_date = validate_date_or_range(date_param, start_date, end_date)
    start_dt = datetime.combine(s_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(e_date, time.max, tzinfo=timezone.utc)
    days_in_range = (e_date - s_date).days + 1

    agg = db.execute(
        select(
            func.count(FoodDiary.entry_id).label("cnt"),
            func.coalesce(func.sum(FoodDiary.total_calories), 0.0).label("cal"),
            func.coalesce(func.sum(FoodDiary.total_protein), 0.0).label("pro"),
            func.coalesce(func.sum(FoodDiary.total_carbohydrates), 0.0).label("carb"),
            func.coalesce(func.sum(FoodDiary.total_fat), 0.0).label("fat"),
            func.coalesce(func.sum(FoodDiary.total_fiber), 0.0).label("fib"),
        ).where(
            FoodDiary.user_id == user.user_id,
            FoodDiary.consumed_at >= start_dt,
            FoodDiary.consumed_at <= end_dt,
        )
    ).one()

    daily_calorie_target, macro_targets, target_source = _get_daily_targets(db, user)
    period_calorie_target = daily_calorie_target * days_in_range

    cal_consumed = round(float(agg.cal or 0.0), 1)
    remaining = max(0.0, round(period_calorie_target - cal_consumed, 1))
    excess = max(0.0, round(cal_consumed - period_calorie_target, 1))
    cal_pct = round((cal_consumed / period_calorie_target) * 100.0, 1) if period_calorie_target > 0 else 0.0

    return {
        "start_date": s_date.isoformat(),
        "end_date": e_date.isoformat(),
        "days_in_range": days_in_range,
        "daily_calorie_target": daily_calorie_target,
        "period_calorie_target": period_calorie_target,
        "calories_consumed": cal_consumed,
        "remaining_calories": remaining,
        "excess_calories": excess,
        "is_over_target": cal_consumed > period_calorie_target,
        "calorie_progress_percent": cal_pct,
        "protein": _nutrient_progress(
            "Protein", "g", macro_targets["protein"] * days_in_range, float(agg.pro or 0.0)
        ),
        "carbohydrates": _nutrient_progress(
            "Carbohydrates",
            "g",
            macro_targets["carbohydrates"] * days_in_range,
            float(agg.carb or 0.0),
        ),
        "fat": _nutrient_progress(
            "Fat", "g", macro_targets["fat"] * days_in_range, float(agg.fat or 0.0)
        ),
        "fiber": _nutrient_progress(
            "Fiber", "g", macro_targets["fiber"] * days_in_range, float(agg.fib or 0.0)
        ),
        "entry_count": int(agg.cnt or 0),
        "has_entries": int(agg.cnt or 0) > 0,
        "target_source": target_source,
    }


def get_meal_distribution_data(
    db: Session,
    user: User,
    date_param: date_type | None = None,
    start_date: date_type | None = None,
    end_date: date_type | None = None,
) -> dict:
    s_date, e_date = validate_date_or_range(date_param, start_date, end_date)
    start_dt = datetime.combine(s_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(e_date, time.max, tzinfo=timezone.utc)

    rows = db.execute(
        select(
            FoodDiary.meal_type,
            func.count(FoodDiary.entry_id).label("cnt"),
            func.coalesce(func.sum(FoodDiary.total_calories), 0.0).label("cal"),
            func.coalesce(func.sum(FoodDiary.total_protein), 0.0).label("pro"),
            func.coalesce(func.sum(FoodDiary.total_carbohydrates), 0.0).label("carb"),
            func.coalesce(func.sum(FoodDiary.total_fat), 0.0).label("fat"),
            func.coalesce(func.sum(FoodDiary.total_fiber), 0.0).label("fib"),
        )
        .where(
            FoodDiary.user_id == user.user_id,
            FoodDiary.consumed_at >= start_dt,
            FoodDiary.consumed_at <= end_dt,
        )
        .group_by(FoodDiary.meal_type)
    ).all()

    by_meal = {r.meal_type: r for r in rows}
    total_cals = round(sum(float(r.cal or 0.0) for r in rows), 1)
    has_entries = sum(int(r.cnt or 0) for r in rows) > 0

    meals = []
    for meal_type in MEAL_ORDER:
        row = by_meal.get(meal_type)
        cals = round(float(row.cal), 1) if row else 0.0
        cnt = int(row.cnt) if row else 0
        pct = round((cals / total_cals) * 100.0, 1) if total_cals > 0 else 0.0
        meals.append(
            {
                "meal_type": meal_type,
                "display_name": "Snacks" if meal_type == "Evening Snacks" else meal_type,
                "entry_count": cnt,
                "total_calories": cals,
                "percentage": pct,
                "protein": round(float(row.pro), 1) if row else 0.0,
                "carbohydrates": round(float(row.carb), 1) if row else 0.0,
                "fat": round(float(row.fat), 1) if row else 0.0,
                "fiber": round(float(row.fib), 1) if row else 0.0,
            }
        )

    return {
        "start_date": s_date.isoformat(),
        "end_date": e_date.isoformat(),
        "total_calories": total_cals,
        "has_entries": has_entries,
        "meals": meals,
    }


def _aggregate_entries_by_day(
    db: Session,
    user_id: int,
    start_dt: datetime,
    end_dt: datetime,
) -> dict[date_type, dict]:
    rows = db.execute(
        select(
            FoodDiary.consumed_at,
            FoodDiary.total_calories,
            FoodDiary.total_protein,
            FoodDiary.total_carbohydrates,
            FoodDiary.total_fat,
            FoodDiary.total_fiber,
        ).where(
            FoodDiary.user_id == user_id,
            FoodDiary.consumed_at >= start_dt,
            FoodDiary.consumed_at <= end_dt,
        )
    ).all()

    buckets: dict[date_type, dict] = defaultdict(
        lambda: {"count": 0, "cal": 0.0, "pro": 0.0, "carb": 0.0, "fat": 0.0, "fib": 0.0}
    )
    for r in rows:
        d = r.consumed_at.astimezone(timezone.utc).date() if r.consumed_at.tzinfo else r.consumed_at.date()
        b = buckets[d]
        b["count"] += 1
        b["cal"] += float(r.total_calories or 0.0)
        b["pro"] += float(r.total_protein or 0.0)
        b["carb"] += float(r.total_carbohydrates or 0.0)
        b["fat"] += float(r.total_fat or 0.0)
        b["fib"] += float(r.total_fiber or 0.0)
    return buckets


def get_weekly_analytics_data(
    db: Session,
    user: User,
    start_date: date_type | None = None,
) -> dict:
    today = _today_utc()
    s_date = start_date if start_date is not None else (today - timedelta(days=6))
    if s_date > today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Weekly analytics start_date cannot be in the future.",
        )

    e_date = min(today, s_date + timedelta(days=6))
    start_dt = datetime.combine(s_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(e_date, time.max, tzinfo=timezone.utc)

    current_target, _macros, _src = _get_daily_targets(db, user)
    day_buckets = _aggregate_entries_by_day(db, user.user_id, start_dt, end_dt)

    days_list = []
    recorded_cals: list[float] = []
    cur = s_date
    while cur <= e_date:
        day_target = _resolve_target_for_date(db, user.user_id, cur, current_target)
        b = day_buckets.get(cur)
        if b and b["count"] > 0:
            cals = round(b["cal"], 1)
            recorded_cals.append(cals)
            days_list.append(
                {
                    "date": cur.isoformat(),
                    "day_label": cur.strftime("%a %d"),
                    "has_records": True,
                    "entry_count": b["count"],
                    "calories_consumed": cals,
                    "protein": round(b["pro"], 1),
                    "carbohydrates": round(b["carb"], 1),
                    "fat": round(b["fat"], 1),
                    "fiber": round(b["fib"], 1),
                    "daily_calorie_target": day_target,
                    "within_target": cals <= day_target,
                }
            )
        else:
            # Do NOT report missing days as 0 kcal; expose has_records=False and None intake
            days_list.append(
                {
                    "date": cur.isoformat(),
                    "day_label": cur.strftime("%a %d"),
                    "has_records": False,
                    "entry_count": 0,
                    "calories_consumed": None,
                    "protein": None,
                    "carbohydrates": None,
                    "fat": None,
                    "fiber": None,
                    "daily_calorie_target": day_target,
                    "within_target": None,
                }
            )
        cur += timedelta(days=1)

    avg_recorded = round(sum(recorded_cals) / len(recorded_cals), 1) if recorded_cals else 0.0
    return {
        "start_date": s_date.isoformat(),
        "end_date": e_date.isoformat(),
        "recorded_days": len(recorded_cals),
        "average_recorded_calories": avg_recorded,
        "days": days_list,
    }


def get_monthly_analytics_data(
    db: Session,
    user: User,
    year: int | None = None,
    month: int | None = None,
) -> dict:
    today = _today_utc()
    y = year if year is not None else today.year
    m = month if month is not None else today.month
    if m < 1 or m > 12 or y < 2000 or y > 2100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid year or month parameter.",
        )
    if (y, m) > (today.year, today.month):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot query monthly analytics for a future month.",
        )

    last_day_num = monthrange(y, m)[1]
    s_date = date_type(y, m, 1)
    e_date = min(today, date_type(y, m, last_day_num))

    start_dt = datetime.combine(s_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(e_date, time.max, tzinfo=timezone.utc)

    current_target, _macros, _src = _get_daily_targets(db, user)
    day_buckets = _aggregate_entries_by_day(db, user.user_id, start_dt, end_dt)

    recorded_days = {d: b for d, b in day_buckets.items() if b["count"] > 0}
    n_days = len(recorded_days)

    if n_days == 0:
        return {
            "year": y,
            "month": m,
            "month_label": f"{month_name[m]} {y}",
            "days_with_records": 0,
            "total_entries": 0,
            "days_within_target": 0,
            "average_calories": 0.0,
            "average_protein": 0.0,
            "average_carbohydrates": 0.0,
            "average_fat": 0.0,
            "average_fiber": 0.0,
            "highest_calorie_day": None,
            "lowest_calorie_day": None,
        }

    total_entries = sum(b["count"] for b in recorded_days.values())
    avg_cal = round(sum(b["cal"] for b in recorded_days.values()) / n_days, 1)
    avg_pro = round(sum(b["pro"] for b in recorded_days.values()) / n_days, 1)
    avg_carb = round(sum(b["carb"] for b in recorded_days.values()) / n_days, 1)
    avg_fat = round(sum(b["fat"] for b in recorded_days.values()) / n_days, 1)
    avg_fib = round(sum(b["fib"] for b in recorded_days.values()) / n_days, 1)

    highest_date, highest_b = max(recorded_days.items(), key=lambda kv: kv[1]["cal"])
    lowest_date, lowest_b = min(recorded_days.items(), key=lambda kv: kv[1]["cal"])

    days_within_target = 0
    for d, b in recorded_days.items():
        d_target = _resolve_target_for_date(db, user.user_id, d, current_target)
        if b["cal"] <= d_target:
            days_within_target += 1

    return {
        "year": y,
        "month": m,
        "month_label": f"{month_name[m]} {y}",
        "days_with_records": n_days,
        "total_entries": total_entries,
        "days_within_target": days_within_target,
        "average_calories": avg_cal,
        "average_protein": avg_pro,
        "average_carbohydrates": avg_carb,
        "average_fat": avg_fat,
        "average_fiber": avg_fib,
        "highest_calorie_day": {
            "date": highest_date.isoformat(),
            "calories": round(highest_b["cal"], 1),
        },
        "lowest_calorie_day": {
            "date": lowest_date.isoformat(),
            "calories": round(lowest_b["cal"], 1),
        },
    }


def get_weight_overview_data(db: Session, user: User) -> dict:
    records = db.scalars(
        select(WeightHistory)
        .where(WeightHistory.user_id == user.user_id)
        .order_by(WeightHistory.recorded_at.asc(), WeightHistory.record_id.asc())
    ).all()
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.user_id))
    target_weight = round(float(profile.target_weight), 1) if profile and profile.target_weight else None
    fitness_goal = profile.fitness_goal if profile else None

    if not records:
        return {
            "has_records": False,
            "starting_weight": None,
            "latest_weight": None,
            "target_weight": target_weight,
            "total_weight_change": None,
            "remaining_weight_difference": None,
            "fitness_goal": fitness_goal,
            "records": [],
        }

    starting_weight = round(float(records[0].weight), 1)
    latest_weight = round(float(records[-1].weight), 1)
    total_change = round(latest_weight - starting_weight, 1)
    remaining_diff = round(latest_weight - target_weight, 1) if target_weight is not None else None

    return {
        "has_records": True,
        "starting_weight": starting_weight,
        "latest_weight": latest_weight,
        "target_weight": target_weight,
        "total_weight_change": total_change,
        "remaining_weight_difference": remaining_diff,
        "fitness_goal": fitness_goal,
        "records": [
            {
                "record_id": r.record_id,
                "weight": round(float(r.weight), 1),
                "recorded_at": r.recorded_at,
                "date_label": r.recorded_at.strftime("%b %d"),
            }
            for r in records
        ],
    }


def get_recent_activity_data(
    db: Session,
    user: User,
    page: int = 1,
    limit: int = 8,
) -> dict:
    total_entries = (
        db.scalar(
            select(func.count(FoodDiary.entry_id)).where(FoodDiary.user_id == user.user_id)
        )
        or 0
    )
    total_pages = max(1, math.ceil(total_entries / limit)) if total_entries else 1
    offset = (page - 1) * limit

    rows = db.scalars(
        select(FoodDiary)
        .where(FoodDiary.user_id == user.user_id)
        .order_by(FoodDiary.consumed_at.desc(), FoodDiary.entry_id.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return {
        "page": page,
        "limit": limit,
        "total_entries": total_entries,
        "total_pages": total_pages,
        "entries": [
            {
                "entry_id": r.entry_id,
                "food_name": r.food_name_snapshot,
                "meal_type": r.meal_type,
                "quantity_grams": round(float(r.quantity_grams), 1),
                "serving_size": r.serving_size_snapshot,
                "total_calories": round(float(r.total_calories), 1),
                "source": r.source,
                "consumed_at": r.consumed_at,
            }
            for r in rows
        ],
    }

