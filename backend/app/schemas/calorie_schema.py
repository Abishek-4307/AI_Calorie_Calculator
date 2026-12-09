"""Pydantic schemas for Phase 5 Calorie Calculator endpoints."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

GenderType = Literal["Male", "Female", "Other"]
ActivityType = Literal[
    "Sedentary",
    "Lightly Active",
    "Moderately Active",
    "Very Active",
    "Extremely Active",
]
FitnessGoalType = Literal["Lose Weight", "Maintain Weight", "Gain Weight"]
DeficitModeType = Literal["kcal", "percent"]


class CalorieCalculateOverridesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    age: int | None = Field(default=None, ge=12, le=100)
    gender: GenderType | None = Field(default=None)
    height: float | None = Field(default=None, ge=100, le=250, description="Height in cm")
    weight: float | None = Field(default=None, ge=25, le=350, description="Weight in kg")
    target_weight: float | None = Field(default=None, ge=25, le=350, description="Target weight in kg")
    activity_level: ActivityType | None = Field(default=None)
    fitness_goal: FitnessGoalType | None = Field(default=None)
    deficit_mode: DeficitModeType | None = Field(default=None)
    deficit_value: float | None = Field(default=None, gt=0, le=1000)
    surplus_kcal: float | None = Field(default=None, ge=100, le=500)
    weekly_rate_kg: float | None = Field(default=None, ge=0.1, le=1.0)
    custom_bmr: float | None = Field(default=None, ge=800, le=5000)
    save_history: bool = Field(default=True, description="Whether to persist this calculation in calorie_history")


class BMRBreakdown(BaseModel):
    bmr: int
    equation: str
    bmr_source: str
    is_estimate: bool
    note: str


class TDEEBreakdown(BaseModel):
    bmr: int
    activity_level: str
    activity_factor: float
    tdee: int
    is_estimate: bool
    note: str


class MaintenanceBreakdown(BaseModel):
    maintenance_calories: int
    is_estimate: bool
    note: str


class DeficitBreakdown(BaseModel):
    maintenance_calories: int
    deficit_mode: str
    requested_deficit: int
    applied_deficit: int
    daily_calorie_target: int | None
    safety_floor: int
    safe_target_established: bool
    safety_adjusted: bool
    is_estimate: bool
    warning: str | None = None
    note: str


class SurplusBreakdown(BaseModel):
    maintenance_calories: int
    selected_surplus: int
    daily_calorie_target: int
    is_estimate: bool
    note: str


class WeightGoalBreakdown(BaseModel):
    current_weight: float
    target_weight: float
    weight_difference_kg: float
    direction: Literal["lose", "gain", "maintain"]
    desired_weekly_change_kg: float
    approximate_weeks: float
    approximate_months: float
    is_estimate: bool
    note: str


class PersonalizedSummary(BaseModel):
    estimated_maintenance_calories: int
    selected_calorie_target: int | None
    estimated_calorie_difference: int
    selected_fitness_goal: str
    explanation: str
    is_estimate: bool


class ProfileInputsSnapshot(BaseModel):
    age: int
    gender: str
    height: float
    weight: float
    target_weight: float
    activity_level: str
    fitness_goal: str
    deficit_mode: str
    deficit_value: float
    surplus_kcal: float
    weekly_rate_kg: float
    custom_bmr: float | None = None
    using_overrides: bool = False


class CalorieCalculationFullResponse(BaseModel):
    inputs: ProfileInputsSnapshot
    bmr: BMRBreakdown
    tdee: TDEEBreakdown
    maintenance: MaintenanceBreakdown
    deficit: DeficitBreakdown
    surplus: SurplusBreakdown
    weight_goal: WeightGoalBreakdown
    personalized_summary: PersonalizedSummary


class CaloriePreferencesUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deficit_mode: DeficitModeType = Field(default="kcal")
    deficit_value: float = Field(default=500.0, gt=0, le=750)
    surplus_kcal: float = Field(default=300.0, ge=100, le=500)
    weekly_rate_kg: float = Field(default=0.5, ge=0.1, le=1.0)
    custom_bmr: float | None = Field(default=None, ge=800, le=5000)


class CaloriePreferencesReadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    preference_id: int
    user_id: int
    deficit_mode: str
    deficit_value: float
    surplus_kcal: float
    weekly_rate_kg: float
    custom_bmr: float | None = None
    updated_at: datetime


class CaloriePreferencesSaveResponse(BaseModel):
    message: str
    preferences: CaloriePreferencesReadResponse


class CalorieHistoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    history_id: int
    age: int
    gender: str
    height_cm: float
    weight_kg: float
    activity_level: str
    fitness_goal: str
    bmr: int
    tdee: int
    maintenance_calories: int
    deficit_target: int | None
    surplus_target: int
    selected_target: int | None
    calculated_at: datetime


class CalorieHistoryListResponse(BaseModel):
    count: int
    history: list[CalorieHistoryItemResponse]

