"""Dashboard summary API endpoint."""

from fastapi import APIRouter, status
from app.schemas.food_schema import DashboardResponse
from app.services.store import DASHBOARD_SAMPLE

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get(
    "",
    response_model=DashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Get daily dashboard summary",
    description="Returns sample daily calorie target, calories consumed, remaining calories, and macronutrient progress.",
)
def get_dashboard_summary():
    return DashboardResponse(**DASHBOARD_SAMPLE)

