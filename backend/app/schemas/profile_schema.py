"""Pydantic schemas for user profile creation, retrieval, and updates."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

ActivityLevel = Literal[
    "Sedentary",
    "Lightly Active",
    "Moderately Active",
    "Very Active",
    "Extremely Active",
]

FitnessGoal = Literal[
    "Lose Weight",
    "Maintain Weight",
    "Gain Weight",
]


class ProfileInputSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=100, description="Optional user display name")
    age: int = Field(..., ge=12, le=100, description="User age in years")
    gender: Literal["Male", "Female", "Other"] = Field(..., description="Gender selection")
    height: float = Field(..., ge=100, le=250, description="Height in centimeters")
    current_weight: float = Field(..., ge=25, le=350, description="Current weight in kilograms")
    target_weight: float = Field(..., ge=25, le=350, description="Target weight in kilograms")
    activity_level: ActivityLevel = Field(..., description="Daily activity level")
    fitness_goal: FitnessGoal = Field(..., description="Primary fitness goal")

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must contain at least 2 characters.")
        return cleaned


class ProfileReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    profile_id: int
    user_id: int
    name: str
    age: int
    gender: str
    height: float
    current_weight: float
    target_weight: float
    activity_level: str
    fitness_goal: str
    is_completed: bool
    updated_at: datetime


class ProfileResponse(BaseModel):
    message: str
    profile: ProfileReadSchema
