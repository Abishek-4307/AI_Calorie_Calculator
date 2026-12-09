"""Pydantic schemas for food database, dashboard, nutrition, calorie, and scanner endpoints."""

from typing import Literal
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


class FoodCreateRequest(BaseModel):
    food_name: str = Field(
        ...,
        min_length=2,
        max_length=120,
        validation_alias=AliasChoices("food_name", "name"),
        description="Food item name",
    )
    category: str = Field(..., min_length=2, max_length=60, description="Food category")
    serving_size: str = Field(..., min_length=1, max_length=60, description="Serving description")
    calories: float = Field(..., ge=0, le=5000, description="Calories per serving (kcal)")
    protein: float = Field(..., ge=0, le=500, description="Protein grams per serving")
    carbohydrates: float = Field(..., ge=0, le=500, description="Carbohydrates grams per serving")
    fat: float = Field(..., ge=0, le=500, description="Fat grams per serving")
    fiber: float = Field(0, ge=0, le=200, description="Fiber grams per serving")

    @field_validator("food_name", "category", "serving_size")
    @classmethod
    def non_empty_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class FoodUpdateRequest(BaseModel):
    food_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=120,
        validation_alias=AliasChoices("food_name", "name"),
    )
    category: str | None = Field(default=None, min_length=2, max_length=60)
    serving_size: str | None = Field(default=None, min_length=1, max_length=60)
    calories: float | None = Field(default=None, ge=0, le=5000)
    protein: float | None = Field(default=None, ge=0, le=500)
    carbohydrates: float | None = Field(default=None, ge=0, le=500)
    fat: float | None = Field(default=None, ge=0, le=500)
    fiber: float | None = Field(default=None, ge=0, le=200)


class FoodItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    food_id: int = Field(..., description="Unique food ID")
    food_name: str = Field(..., description="Food item name")
    category: str = Field(..., description="Food category")
    serving_size: str = Field(..., description="Defined serving size")
    calories: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float


class FoodListResponse(BaseModel):
    count: int
    foods: list[FoodItemResponse]


class DashboardResponse(BaseModel):
    daily_calorie_target: int
    calories_consumed: int
    remaining_calories: int
    protein_consumed: float
    protein_target: float
    carbohydrates_consumed: float
    carbohydrate_target: float
    fat_consumed: float
    fat_target: float


class DailyNutritionResponse(BaseModel):
    calories: float
    calorie_target: float
    protein: float
    protein_target: float
    carbohydrates: float
    carbohydrate_target: float
    fat: float
    fat_target: float
    fiber: float
    fiber_target: float
    water: float
    water_target: float
    note: str


class CalorieCalculateRequest(BaseModel):
    age: int = Field(..., ge=12, le=100, description="Age in years")
    gender: Literal["Male", "Female", "Other"] = Field(..., description="Gender")
    height: float = Field(..., ge=100, le=250, description="Height in cm")
    weight: float = Field(..., ge=25, le=350, description="Weight in kg")
    activity_level: Literal[
        "Sedentary",
        "Lightly Active",
        "Moderately Active",
        "Very Active",
        "Extremely Active",
    ]
    fitness_goal: Literal["Lose Weight", "Maintain Weight", "Gain Weight"]


class CalorieCalculateResponse(BaseModel):
    bmr: int
    tdee: int
    maintenance_calories: int
    calorie_deficit_target: int
    calorie_surplus_target: int
    recommended_calories: int
    activity_level: str
    fitness_goal: str
    is_sample: bool = True
    note: str


class ScannerUploadResponse(BaseModel):
    message: str
    filename: str
    original_filename: str
    content_type: str
    file_size_bytes: int


class ScannerAnalyzeRequest(BaseModel):
    filename: str | None = Field(default=None, description="Uploaded filename to analyze")


class ScannerAnalyzeResponse(BaseModel):
    status: str
    phase: str
    filename: str | None = None
    ai_implemented: bool = False
    message: str
