"""Daily nutrition summary API endpoint backed by PostgreSQL food_diary entries."""

from datetime import datetime, time, timezone
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.food_diary import FoodDiary
from app.models.user import User
from app.schemas.food_schema import DailyNutritionResponse
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/nutrition", tags=["Nutrition"])


@router.get(
    "/daily",
    response_model=DailyNutritionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get daily nutrition totals and targets",
    description="Sums today's consumed nutrients from PostgreSQL food_diary alongside Phase 3 target placeholders.",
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

    return DailyNutritionResponse(
        calories=round(sum(e.total_calories for e in entries), 1),
        calorie_target=2150.0,
        protein=round(sum(e.total_protein for e in entries), 1),
        protein_target=150.0,
        carbohydrates=round(sum(e.total_carbohydrates for e in entries), 1),
        carbohydrate_target=220.0,
        fat=round(sum(e.total_fat for e in entries), 1),
        fat_target=68.0,
        fiber=round(sum(e.total_fiber for e in entries), 1),
        fiber_target=32.0,
        water=2.3,
        water_target=3.2,
        note="Daily nutrients aggregated from PostgreSQL food_diary. Final calorie & macro target formulas arrive in Phase 5.",
    )
