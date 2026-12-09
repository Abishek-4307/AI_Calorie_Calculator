"""Pydantic schemas for Food Diary CRUD endpoints."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

MealType = Literal["Breakfast", "Lunch", "Evening Snacks", "Dinner"]


class DiaryCreateRequest(BaseModel):
    food_id: int = Field(..., gt=0, description="ID of the food item from foods table")
    meal_type: MealType = Field(..., description="Meal category")
    quantity: float = Field(1.0, gt=0, le=50, description="Serving quantity multiplier")


class DiaryUpdateRequest(BaseModel):
    meal_type: MealType | None = Field(default=None, description="Updated meal category")
    quantity: float | None = Field(default=None, gt=0, le=50, description="Updated serving quantity multiplier")


class DiaryEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    entry_id: int
    user_id: int
    food_id: int
    meal_type: str
    quantity: float
    food_name_snapshot: str
    serving_size_snapshot: str
    total_calories: float
    total_protein: float
    total_carbohydrates: float
    total_fat: float
    total_fiber: float
    consumed_at: datetime


class DiaryListResponse(BaseModel):
    count: int
    total_calories: float
    total_protein: float
    total_carbohydrates: float
    total_fat: float
    total_fiber: float
    entries: list[DiaryEntryResponse]

