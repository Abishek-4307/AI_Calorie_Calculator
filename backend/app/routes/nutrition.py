"""Daily nutrition summary API endpoint."""

from fastapi import APIRouter, status
from app.schemas.food_schema import DailyNutritionResponse
from app.services.store import DAILY_NUTRITION_SAMPLE

router = APIRouter(prefix="/api/nutrition", tags=["Nutrition"])


@router.get(
    "/daily",
    response_model=DailyNutritionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get daily nutrition targets and sample intake",
    description="Returns sample daily calories, protein, carbohydrates, fat, fiber, and water data without running live calculations yet.",
)
def get_daily_nutrition():
    return DailyNutritionResponse(**DAILY_NUTRITION_SAMPLE)

