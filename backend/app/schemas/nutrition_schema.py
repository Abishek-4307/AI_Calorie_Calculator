"""Pydantic schemas for Phase 6 Advanced Nutrition & Macronutrient Calculator."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

MacroPlanType = Literal[
    "Balanced Diet",
    "High Protein",
    "Low Carb",
    "Custom Distribution",
]


class NutritionCalculateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_type: MacroPlanType = Field(default="Balanced Diet")
    protein_percentage: float | None = Field(default=None, ge=0, le=100)
    carbohydrates_percentage: float | None = Field(default=None, ge=0, le=100)
    fat_percentage: float | None = Field(default=None, ge=0, le=100)
    protein_g_per_kg: float | None = Field(default=None, ge=0.8, le=3.0)
    protein_grams: float | None = Field(default=None, gt=0, le=500)
    fiber_grams: float | None = Field(default=None, ge=10, le=70)
    water_liters: float | None = Field(default=None, ge=1.0, le=8.0)

    @model_validator(mode="after")
    def validate_custom_percentages(self):
        if self.plan_type == "Custom Distribution":
            if (
                self.protein_percentage is None
                or self.carbohydrates_percentage is None
                or self.fat_percentage is None
            ):
                raise ValueError(
                    "Custom Distribution requires protein_percentage, carbohydrates_percentage, and fat_percentage."
                )
            total = round(
                self.protein_percentage + self.carbohydrates_percentage + self.fat_percentage,
                2,
            )
            if abs(total - 100.0) > 0.01:
                raise ValueError(f"Macro percentages must equal 100% (currently {total}%).")
        return self


class NutritionPreferencesUpdateRequest(NutritionCalculateRequest):
    pass


class ProteinRangeSchema(BaseModel):
    min: float
    max: float
    default: float


class WaterStatusResponse(BaseModel):
    water_target_liters: float
    water_target_ml: int
    water_consumed_liters: float
    water_consumed_ml: int
    water_remaining_liters: float
    water_remaining_ml: int
    progress_percentage: int


class NutritionSummaryResponse(BaseModel):
    id: int | None = None
    plan_type: str
    fitness_goal: str
    weight_kg: float
    daily_calories: int
    phase5_calorie_target: int
    calorie_target_out_of_sync: bool = False
    protein_grams: float
    carbohydrates_grams: float
    fat_grams: float
    fiber_grams: float
    water_liters: float
    water_ml: int
    protein_percentage: float
    carbohydrates_percentage: float
    fat_percentage: float
    protein_g_per_kg: float
    protein_recommended_range: ProteinRangeSchema
    total_macro_calories: int
    protein_note: str
    fiber_note: str
    water_note: str
    disclaimer: str
    is_estimate: bool = True
    water_status: WaterStatusResponse
    updated_at: datetime | None = None


class WaterLogCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount_ml: float | None = Field(default=None, gt=0, le=5000)
    amount_liters: float | None = Field(default=None, gt=0, le=5.0)

    @model_validator(mode="after")
    def require_one_unit(self):
        if self.amount_ml is None and self.amount_liters is None:
            raise ValueError("Provide either amount_ml or amount_liters.")
        return self


class NutritionHistoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    history_id: int
    plan_type: str
    fitness_goal: str
    daily_calories: int
    protein_grams: float
    carbohydrates_grams: float
    fat_grams: float
    fiber_grams: float
    water_liters: float
    protein_percentage: float
    carbohydrates_percentage: float
    fat_percentage: float
    calculated_at: datetime


class NutritionHistoryListResponse(BaseModel):
    count: int
    history: list[NutritionHistoryItemResponse]

