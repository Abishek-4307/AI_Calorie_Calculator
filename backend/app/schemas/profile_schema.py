"""Pydantic schemas for user profile management."""

from typing import Literal
from pydantic import BaseModel, Field, field_validator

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


class ProfileSchema(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, description="User display name")
    age: int = Field(..., ge=12, le=100, description="User age in years")
    gender: Literal["Male", "Female", "Other"] = Field(..., description="Gender selection")
    height: float = Field(..., ge=100, le=250, description="Height in centimeters")
    current_weight: float = Field(..., ge=25, le=350, description="Current weight in kilograms")
    target_weight: float = Field(..., ge=25, le=350, description="Target weight in kilograms")
    activity_level: ActivityLevel = Field(..., description="Daily activity level")
    fitness_goal: FitnessGoal = Field(..., description="Primary fitness goal")

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must contain at least 2 characters.")
        return cleaned


class ProfileResponse(BaseModel):
    message: str
    profile: ProfileSchema

