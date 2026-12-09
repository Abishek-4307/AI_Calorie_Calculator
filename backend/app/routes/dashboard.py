"""Dashboard summary, meal distribution, weight overview, and recent activity API endpoints."""

from datetime import date as date_type, datetime, time, timezone
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.calorie_record import CaloriePreference
from app.models.food_diary import FoodDiary
from app.models.nutrition import NutritionGoal
from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.analytics_schema import (
    DashboardMealsResponse,
    DashboardSummaryV2Response,
    DashboardWeightResponse,
    RecentActivityResponse,
)
from app.schemas.food_schema import DashboardResponse
from app.services.analytics_service import (
    get_dashboard_summary_data,
    get_meal_distribution_data,
    get_recent_activity_data,
    get_weight_overview_data,
)
from app.services.auth_context import get_current_user
from app.services.calorie_service import (
    CalorieCalculationError,
    FullCaloriePlanInput,
    build_calorie_plan,
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get(
    "",
    response_model=DashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Get daily dashboard summary",
    description="Aggregates today's logged calories and macronutrients from PostgreSQL alongside the user's calculated calorie target.",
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
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == current_user.user_id))
    if profile and profile.is_completed:
        pref = db.scalar(
            select(CaloriePreference).where(CaloriePreference.user_id == current_user.user_id)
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
            if plan["personalized_summary"]["selected_calorie_target"]:
                daily_calorie_target = plan["personalized_summary"]["selected_calorie_target"]
        except CalorieCalculationError:
            pass

    calories_consumed = round(sum(e.total_calories for e in entries))
    remaining_calories = max(0, daily_calorie_target - calories_consumed)

    nutrition_goal = db.scalar(
        select(NutritionGoal).where(NutritionGoal.user_id == current_user.user_id)
    )

    return DashboardResponse(
        daily_calorie_target=daily_calorie_target,
        calories_consumed=calories_consumed,
        remaining_calories=remaining_calories,
        protein_consumed=round(sum(e.total_protein for e in entries), 1),
        protein_target=nutrition_goal.protein_grams if nutrition_goal else 150.0,
        carbohydrates_consumed=round(sum(e.total_carbohydrates for e in entries), 1),
        carbohydrate_target=nutrition_goal.carbohydrates_grams if nutrition_goal else 220.0,
        fat_consumed=round(sum(e.total_fat for e in entries), 1),
        fat_target=nutrition_goal.fat_grams if nutrition_goal else 68.0,
    )


@router.get(
    "/summary",
    response_model=DashboardSummaryV2Response,
    status_code=status.HTTP_200_OK,
    summary="Get detailed Phase 11 dashboard summary",
    description="Returns calorie, protein, carb, fat, and fiber targets vs consumed values for a date or custom date range using SQL aggregation.",
)
def get_dashboard_summary_v2(
    date: date_type | None = Query(default=None, description="Target date YYYY-MM-DD"),
    start_date: date_type | None = Query(default=None, description="Optional range start YYYY-MM-DD"),
    end_date: date_type | None = Query(default=None, description="Optional range end YYYY-MM-DD"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DashboardSummaryV2Response(
        **get_dashboard_summary_data(db, current_user, date, start_date, end_date)
    )


@router.get(
    "/meals",
    response_model=DashboardMealsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get meal-wise calorie and macro distribution",
    description="Groups calories and macronutrients across Breakfast, Lunch, Snacks, and Dinner for the selected date or range.",
)
def get_dashboard_meals(
    date: date_type | None = Query(default=None, description="Target date YYYY-MM-DD"),
    start_date: date_type | None = Query(default=None, description="Optional range start YYYY-MM-DD"),
    end_date: date_type | None = Query(default=None, description="Optional range end YYYY-MM-DD"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DashboardMealsResponse(
        **get_meal_distribution_data(db, current_user, date, start_date, end_date)
    )


@router.get(
    "/weight",
    response_model=DashboardWeightResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user weight progress overview",
    description="Returns chronological WeightHistory records, total weight change, and remaining distance to target weight.",
)
def get_dashboard_weight(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return DashboardWeightResponse(**get_weight_overview_data(db, current_user))


@router.get(
    "/recent",
    response_model=RecentActivityResponse,
    status_code=status.HTTP_200_OK,
    summary="Get paginated recent food diary activity",
    description="Returns latest logged food entries for the authenticated user with pagination.",
)
def get_dashboard_recent_activity(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=8, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return RecentActivityResponse(**get_recent_activity_data(db, current_user, page=page, limit=limit))
