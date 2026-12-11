"""Pydantic schemas for Phase 10 Food Diary CRUD, grouped meals, daily summary, and history."""

from datetime import date as date_type, datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CanonicalMealType = Literal["Breakfast", "Lunch", "Evening Snacks", "Dinner"]
DiarySourceType = Literal["manual_search", "ai_food_scanner", "custom_food_entry"]

_MEAL_MAP = {
    "breakfast": "Breakfast",
    "lunch": "Lunch",
    "snacks": "Evening Snacks",
    "evening snacks": "Evening Snacks",
    "dinner": "Dinner",
}


def normalize_meal_type(value: str) -> str:
    key = (value or "").strip().lower()
    if key not in _MEAL_MAP:
        raise ValueError("Meal type must be Breakfast, Lunch, Snacks/Evening Snacks, or Dinner.")
    return _MEAL_MAP[key]


def validate_not_future_dt(value: datetime | date_type | None) -> datetime | None:
    if value is None:
        return None
    today = datetime.now(timezone.utc).date()
    if isinstance(value, datetime):
        target_date = value.astimezone(timezone.utc).date() if value.tzinfo else value.date()
        if target_date > today:
            raise ValueError("Consumption date cannot be in the future.")
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if value > today:
        raise ValueError("Consumption date cannot be in the future.")
    now_t = datetime.now(timezone.utc).time()
    return datetime.combine(value, now_t, tzinfo=timezone.utc)


class DiaryCreateRequest(BaseModel):
    food_id: int = Field(..., gt=0, description="ID of the food item from foods table")
    meal_type: str = Field(..., description="Breakfast, Lunch, Snacks/Evening Snacks, or Dinner")
    quantity_grams: float | None = Field(
        default=None,
        gt=0,
        le=5000,
        description="Consumed weight in grams (preferred Phase 10 input)",
    )
    quantity: float | None = Field(
        default=None,
        gt=0,
        le=50,
        description="Optional serving multiplier when quantity_grams and unit_quantity are omitted",
    )
    unit_quantity: float | None = Field(
        default=None,
        gt=0,
        le=5000,
        description="Quantity entered in food's natural serving unit (e.g. 3 pieces, 250 ml, 150 grams)",
    )
    unit_name: str | None = Field(
        default=None,
        max_length=30,
        description="Unit name snapshot (pieces, slices, grams, ml)",
    )
    consumed_at: datetime | date_type | None = Field(
        default=None,
        description="Consumption date/timestamp (must not be in the future)",
    )
    source: DiarySourceType = Field(
        default="manual_search",
        description="Origin of diary entry: manual_search, ai_food_scanner, or custom_food_entry",
    )

    @field_validator("meal_type")
    @classmethod
    def check_meal(cls, value: str) -> str:
        return normalize_meal_type(value)

    @field_validator("consumed_at")
    @classmethod
    def check_consumed_at(cls, value: datetime | date_type | None) -> datetime | None:
        return validate_not_future_dt(value)

    @model_validator(mode="after")
    def ensure_quantity_present(self):
        if self.quantity_grams is None and self.unit_quantity is None and self.quantity is None:
            self.quantity = 1.0
        return self


class DiaryUpdateRequest(BaseModel):
    meal_type: str | None = Field(default=None, description="Updated meal category")
    quantity_grams: float | None = Field(default=None, gt=0, le=5000, description="Updated weight in grams")
    quantity: float | None = Field(default=None, gt=0, le=50, description="Updated serving multiplier")
    unit_quantity: float | None = Field(default=None, gt=0, le=5000, description="Updated quantity in unit_name")
    unit_name: str | None = Field(default=None, max_length=30, description="Updated unit label")
    consumed_at: datetime | date_type | None = Field(
        default=None,
        description="Updated consumption date (cannot be in the future)",
    )

    @field_validator("meal_type")
    @classmethod
    def check_meal(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_meal_type(value)

    @field_validator("consumed_at")
    @classmethod
    def check_consumed_at(cls, value: datetime | date_type | None) -> datetime | None:
        return validate_not_future_dt(value)


class DiaryEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    entry_id: int
    user_id: int
    food_id: int
    meal_type: str
    quantity: float
    quantity_grams: float
    unit_quantity: float | None = None
    unit_name: str | None = None
    food_name_snapshot: str
    serving_size_snapshot: str
    total_calories: float
    total_protein: float
    total_carbohydrates: float
    total_fat: float
    total_fiber: float
    source: str
    consumed_at: datetime
    created_at: datetime
    updated_at: datetime


class MealGroupSummary(BaseModel):
    meal_type: str
    count: int
    total_calories: float
    total_protein: float
    total_carbohydrates: float
    total_fat: float
    total_fiber: float
    entries: list[DiaryEntryResponse] = Field(default_factory=list)


class DiaryListResponse(BaseModel):
    date: str
    count: int
    total_calories: float
    total_protein: float
    total_carbohydrates: float
    total_fat: float
    total_fiber: float
    entries: list[DiaryEntryResponse]
    meals: dict[str, MealGroupSummary] = Field(default_factory=dict)


class NutrientProgressItem(BaseModel):
    name: str
    unit: str
    target: float
    consumed: float
    remaining: float
    excess: float
    is_over_target: bool
    progress_percent: float


class MealTotalSummary(BaseModel):
    meal_type: str
    count: int
    calories: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float
    calorie_share_percent: float


class DiarySummaryResponse(BaseModel):
    date: str
    daily_calorie_target: int
    calories_consumed: float
    remaining_calories: float
    excess_calories: float
    is_over_target: bool
    calorie_progress_percent: float
    protein: NutrientProgressItem
    carbohydrates: NutrientProgressItem
    fat: NutrientProgressItem
    fiber: NutrientProgressItem
    meal_totals: list[MealTotalSummary]
    target_source: str


class DiaryHistoryDay(BaseModel):
    date: str
    entry_count: int
    total_calories: float
    total_protein: float
    total_carbohydrates: float
    total_fat: float
    total_fiber: float
    entries: list[DiaryEntryResponse]


class DiaryHistoryResponse(BaseModel):
    page: int
    page_size: int
    total_entries: int
    total_pages: int
    days: list[DiaryHistoryDay]
