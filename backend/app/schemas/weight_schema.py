"""Pydantic schemas for Weight History CRUD endpoints."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class WeightCreateRequest(BaseModel):
    weight: float = Field(..., ge=25, le=350, description="Body weight in kilograms")


class WeightRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    record_id: int
    user_id: int
    weight: float
    recorded_at: datetime


class WeightHistoryListResponse(BaseModel):
    count: int
    records: list[WeightRecordResponse]

