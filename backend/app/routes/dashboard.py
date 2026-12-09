"""Dashboard summary API endpoint backed by PostgreSQL food_diary totals."""

from datetime import datetime, time, timezone
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.food_diary import FoodDiary
from app.models.user import User
from app.schemas.food_schema import DashboardResponse
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get(
    "",
    response_model=DashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Get daily dashboard summary",
    description="Aggregates today's logged calories and macronutrients from PostgreSQL alongside placeholder daily targets.",
)
def get_dashboard_summary(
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

    daily_calorie_target = 2150
    calories_consumed = round(sum(e.total_calories for e in entries))
    remaining_calories = max(0, daily_calorie_target - calories_consumed)

    return DashboardResponse(
        daily_calorie_target=daily_calorie_target,
        calories_consumed=calories_consumed,
        remaining_calories=remaining_calories,
        protein_consumed=round(sum(e.total_protein for e in entries), 1),
        protein_target=150.0,
        carbohydrates_consumed=round(sum(e.total_carbohydrates for e in entries), 1),
        carbohydrate_target=220.0,
        fat_consumed=round(sum(e.total_fat for e in entries), 1),
        fat_target=68.0,
    )
