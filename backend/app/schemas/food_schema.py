"""Pydantic schemas for Phase 7 Food Database, Nutrition Lookup, Favorites, and shared responses."""

from datetime import datetime
from typing import Literal
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


class ServingOptionSchema(BaseModel):
    label: str
    grams: float
    unit_name: str | None = None
    unit_quantity: float | None = None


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
    serving_unit: str | None = Field(default=None, max_length=30)
    unit_type: Literal["count", "weight", "volume"] | None = Field(default=None)
    reference_quantity: float | None = Field(default=None, gt=0, le=2000)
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
    serving_unit: str | None = Field(default=None, max_length=30)
    unit_type: Literal["count", "weight", "volume"] | None = Field(default=None)
    reference_quantity: float | None = Field(default=None, gt=0, le=2000)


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
    serving_unit: str = "grams"
    unit_type: Literal["count", "weight", "volume"] = "weight"
    reference_quantity: float = 100.0
    grams_per_unit: float = 1.0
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
    unit_quantity: float | None = Field(default=None, gt=0, le=5000, description="Quantity in food's natural unit")
    servings: float | None = Field(default=None, gt=0, le=50, description="Number of servings")
    serving_grams: float | None = Field(default=None, gt=0, le=2000, description="Grams per selected serving")

    @model_validator(mode="after")
    def validate_quantity_input(self):
        if self.quantity_grams is None and self.unit_quantity is None:
            if self.servings is not None and self.serving_grams is not None:
                computed = self.servings * self.serving_grams
                if computed <= 0 or computed > 5000:
                    raise ValueError("Computed quantity must be between 1 g and 5,000 g.")
                self.quantity_grams = round(computed, 2)
            else:
                raise ValueError("Provide quantity_grams, unit_quantity, or both servings and serving_grams.")
        return self


class FoodCalculateResponse(BaseModel):
    food_id: int
    food_name: str
    category: str
    quantity_grams: float
    unit_quantity: float | None = None
    serving_unit: str = "grams"
    unit_type: Literal["count", "weight", "volume"] = "weight"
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
    model_name: str = "NutriPulse-MobileNetV2-FoodClassifier"
    model_version: str = "1.0.0"
    predicted_food: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_threshold: float = Field(..., ge=0.0, le=1.0)
    low_confidence: bool
    confidence_warning: str | None = None
    top_5_predictions: list[ScannerPredictionItem] = Field(default_factory=list)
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
    ai_available: bool = False
    model_loaded: bool
    model_name: str
    model_version: str = "1.0.0"
    architecture: str
    supported_class_count: int
    num_classes: int = 0
    integrity_status: str = "unavailable"
    confidence_threshold: float
    initialization_error: str | None = None
    status_message: str


class PortionEstimateSchema(BaseModel):
    food_name: str
    supported_food_type: bool
    canonical_group: str | None = None
    estimated_grams: float | None = None
    min_grams: float | None = None
    max_grams: float | None = None
    uncertainty_percent: int | None = None
    estimation_method: str
    segmentation_detected: bool
    region_count: int = Field(..., ge=0)
    detected_area_ratio: float = Field(..., ge=0.0, le=1.0)
    detected_area_cm2: float | None = None
    estimated_volume_cm3: float | None = None
    density_g_per_cm3: float | None = None
    reference_object: str
    reference_calibrated: bool
    depth_provided: bool
    portion_confidence: float | None = None
    uncertainty_level: str
    manual_confirmation_required: bool
    is_ai_estimate: bool = True
    quantity_source: str
    overlay_image_base64: str | None = None
    notes: list[str] = Field(default_factory=list)


class PortionPresetOption(BaseModel):
    label: str
    grams: float


class ScannerAnalyzePortionResponse(BaseModel):
    success: bool
    predicted_food: str
    recognition_confidence: float | None = None
    recognition_source: str
    low_recognition_confidence: bool = False
    alternatives: list[ScannerPredictionItem] = Field(default_factory=list)
    database_match: bool
    matched_food: FoodItemResponse | None = None
    suggested_foods: list[FoodItemResponse] = Field(default_factory=list)
    portion: PortionEstimateSchema
    portion_presets: list[PortionPresetOption] = Field(default_factory=list)
    estimated_nutrition: FoodCalculateResponse | None = None
    manual_confirmation_required: bool
    latency_ms: float = 0.0
    message: str


class RecalculatePortionRequest(BaseModel):
    food_id: int = Field(..., ge=1, description="PostgreSQL food ID")
    quantity_grams: float = Field(..., gt=0, le=5000, description="Confirmed portion weight in grams")
    quantity_source: Literal["user_confirmed", "preset"] = Field(
        default="user_confirmed",
        description="Distinguishes user-confirmed quantities from preset choices",
    )


class RecalculatePortionResponse(BaseModel):
    food_id: int
    food_name: str
    category: str
    quantity_grams: float
    quantity_source: str
    user_confirmed: bool
    is_estimate: bool = True
    calories: float
    protein: float
    carbohydrates: float
    fat: float
    fiber: float
    default_serving_size: float
    default_serving_unit: str
    note: str


class ScannerPortionStatusResponse(BaseModel):
    available: bool
    segmentation_backend: str
    supported_methods: list[str]
    supported_food_types: list[str]
    reference_objects: list[dict]
    depth_supported: bool
    classifier_loaded: bool
    limitations_note: str
