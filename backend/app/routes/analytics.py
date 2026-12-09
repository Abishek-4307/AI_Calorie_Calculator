"""Phase 11 Weekly & Monthly Nutrition Analytics API endpoints."""

from datetime import date as date_type
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.analytics_schema import (
    MonthlyAnalyticsResponse,
    WeeklyAnalyticsResponse,
)
from app.services.analytics_service import (
    get_monthly_analytics_data,
    get_weekly_analytics_data,
)
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get(
    "/weekly",
    response_model=WeeklyAnalyticsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get 7-day weekly nutrition analytics",
    description="Returns daily calories and macros for a 7-day window starting from start_date (defaults to last 7 days), distinguishing missing days from logged days.",
)
def get_weekly_analytics(
    start_date: date_type | None = Query(default=None, description="Start date YYYY-MM-DD"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return WeeklyAnalyticsResponse(**get_weekly_analytics_data(db, current_user, start_date))


@router.get(
    "/monthly",
    response_model=MonthlyAnalyticsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get monthly nutrition analytics",
    description="Computes average daily intake, min/max days, and days within target across recorded diary days for the requested year/month.",
)
def get_monthly_analytics(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return MonthlyAnalyticsResponse(**get_monthly_analytics_data(db, current_user, year, month))

