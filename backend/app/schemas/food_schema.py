"""Pydantic schemas for Phase 7 Food Database, Nutrition Lookup, Favorites, and shared responses."""

from datetime import datetime
from typing import Literal
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


class ServingOptionSchema(BaseModel):
    label: str
    grams: float


class FoodCreateRequest(BaseModel):
    food_name: str = Field(
        ...,
        min_length=2,
        max_length=120,
        validation_alias=AliasChoices("food_name", "name"),
        description="Food item name",
    )
    category: str = Field(..., min_length=2, max_length=60, description="Food category")
    serving_size: str = Field(..., min_length=1, max_length=60, description="Default serving label")
    calories: float = Field(..., ge=0, le=5000, description="Calories per default serving (kcal)")
    protein: float = Field(..., ge=0, le=500, description="Protein grams per default serving")
    carbohydrates: float = Field(..., ge=0, le=500, description="Carbohydrates grams per default serving")
    fat: float = Field(..., ge=0, le=500, description="Fat grams per default serving")
    fiber: float = Field(0, ge=0, le=200, description="Fiber grams per default serving")
    calories_per_100g: float | None = Field(default=None, ge=0, le=5000)
    protein_per_100g: float | None = Field(default=None, ge=0, le=500)
    carbohydrates_per_100g: float | None = Field(default=None, ge=0, le=500)
    fat_per_100g: float | None = Field(default=None, ge=0, le=500)
    fiber_per_100g: float | None = Field(default=None, ge=0, le=200)
    default_serving_size: float = Field(default=100.0, gt=0, le=2000)
    default_serving_unit: str | None = Field(default=None, max_length=60)
    is_vegetarian: bool = Field(default=True)
    preparation_method: str | None = Field(default=None, max_length=140)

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
    serving_size: str = Field(..., description="Default serving description")
    calories: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float
    calories_per_100g: float
    protein_per_100g: float
    carbohydrates_per_100g: float
    fat_per_100g: float
    fiber_per_100g: float
    default_serving_size: float
    default_serving_unit: str
    serving_options: list[ServingOptionSchema] = []
    is_vegetarian: bool = True
    preparation_method: str | None = None
    is_favorite: bool = False
    created_at: datetime | None = None


class FoodListResponse(BaseModel):
    count: int
    total: int
    page: int
    page_size: int
    total_pages: int
    foods: list[FoodItemResponse]


class FoodCalculateRequest(BaseModel):
    food_id: int = Field(..., gt=0, description="Food ID to calculate nutrition for")
    quantity_grams: float | None = Field(default=None, gt=0, le=5000, description="Custom quantity in grams")
    servings: float | None = Field(default=None, gt=0, le=50, description="Number of servings")
    serving_grams: float | None = Field(default=None, gt=0, le=2000, description="Grams per selected serving")

    @model_validator(mode="after")
    def validate_quantity_input(self):
        if self.quantity_grams is None:
            if self.servings is not None and self.serving_grams is not None:
                computed = self.servings * self.serving_grams
                if computed <= 0 or computed > 5000:
                    raise ValueError("Computed quantity must be between 1 g and 5,000 g.")
                self.quantity_grams = round(computed, 2)
            else:
                raise ValueError("Provide quantity_grams, or both servings and serving_grams.")
        return self


class FoodCalculateResponse(BaseModel):
    food_id: int
    food_name: str
    category: str
    quantity_grams: float
    calories: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float
    default_serving_size: float
    default_serving_unit: str
    is_vegetarian: bool
    preparation_method: str | None = None
    is_estimate: bool = True
    note: str


class FavoriteStatusResponse(BaseModel):
    message: str
    food_id: int
    is_favorite: bool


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


class ScannerPredictionItem(BaseModel):
    food_name: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class ScannerPredictResponse(BaseModel):
    success: bool
    predicted_food: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_threshold: float = Field(..., ge=0.0, le=1.0)
    low_confidence: bool
    alternatives: list[ScannerPredictionItem] = Field(default_factory=list)
    database_match: bool
    matched_food: FoodItemResponse | None = None
    suggested_foods: list[FoodItemResponse] = Field(default_factory=list)
    latency_ms: float = Field(..., ge=0.0)
    message: str


class ScannerClassesResponse(BaseModel):
    count: int
    classes: list[str]
    model_loaded: bool


class ScannerStatusResponse(BaseModel):
    model_loaded: bool
    model_name: str
    architecture: str
    supported_class_count: int
    confidence_threshold: float
    status_message: str
