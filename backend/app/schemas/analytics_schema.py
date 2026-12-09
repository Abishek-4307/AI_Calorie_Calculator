"""Pydantic response schemas for Phase 11 Dashboard Summary, Meal Distribution, Analytics, and Weight Overview."""

from datetime import datetime
from pydantic import BaseModel, Field

from app.schemas.diary_schema import NutrientProgressItem


class DashboardSummaryV2Response(BaseModel):
    start_date: str
    end_date: str
    days_in_range: int
    daily_calorie_target: int
    period_calorie_target: int
    calories_consumed: float
    remaining_calories: float
    excess_calories: float
    is_over_target: bool
    calorie_progress_percent: float
    protein: NutrientProgressItem
    carbohydrates: NutrientProgressItem
    fat: NutrientProgressItem
    fiber: NutrientProgressItem
    entry_count: int
    has_entries: bool
    target_source: str


class MealDistributionItem(BaseModel):
    meal_type: str
    display_name: str
    entry_count: int
    total_calories: float
    percentage: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float


class DashboardMealsResponse(BaseModel):
    start_date: str
    end_date: str
    total_calories: float
    has_entries: bool
    meals: list[MealDistributionItem]


class WeeklyAnalyticsDay(BaseModel):
    date: str
    day_label: str
    has_records: bool
    entry_count: int
    calories_consumed: float | None = None
    protein: float | None = None
    carbohydrates: float | None = None
    fat: float | None = None
    fiber: float | None = None
    daily_calorie_target: int
    within_target: bool | None = None


class WeeklyAnalyticsResponse(BaseModel):
    start_date: str
    end_date: str
    recorded_days: int
    average_recorded_calories: float
    days: list[WeeklyAnalyticsDay]


class MonthlyCalorieExtremum(BaseModel):
    date: str
    calories: float


class MonthlyAnalyticsResponse(BaseModel):
    year: int
    month: int
    month_label: str
    days_with_records: int
    total_entries: int
    days_within_target: int
    average_calories: float
    average_protein: float
    average_carbohydrates: float
    average_fat: float
    average_fiber: float
    highest_calorie_day: MonthlyCalorieExtremum | None = None
    lowest_calorie_day: MonthlyCalorieExtremum | None = None


class WeightPointItem(BaseModel):
    record_id: int
    weight: float
    recorded_at: datetime
    date_label: str


class DashboardWeightResponse(BaseModel):
    has_records: bool
    starting_weight: float | None = None
    latest_weight: float | None = None
    target_weight: float | None = None
    total_weight_change: float | None = None
    remaining_weight_difference: float | None = None
    fitness_goal: str | None = None
    records: list[WeightPointItem] = Field(default_factory=list)


class RecentActivityItem(BaseModel):
    entry_id: int
    food_name: str
    meal_type: str
    quantity_grams: float
    serving_size: str
    total_calories: float
    source: str
    consumed_at: datetime


class RecentActivityResponse(BaseModel):
    page: int
    limit: int
    total_entries: int
    total_pages: int
    entries: list[RecentActivityItem]

