"""Weight History CRUD endpoints backed by PostgreSQL weight_history table."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import UserProfile
from app.models.user import User
from app.models.weight_history import WeightHistory
from app.schemas.weight_schema import (
    WeightCreateRequest,
    WeightHistoryListResponse,
    WeightRecordResponse,
)
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/weight", tags=["Weight History"])


@router.get(
    "",
    response_model=WeightHistoryListResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve user weight history",
    description="Returns historical weight measurements for the authenticated user ordered chronologically.",
)
def get_weight_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    records = db.scalars(
        select(WeightHistory)
        .where(WeightHistory.user_id == current_user.user_id)
        .order_by(WeightHistory.recorded_at.asc(), WeightHistory.record_id.asc())
    ).all()

    return WeightHistoryListResponse(
        count=len(records),
        records=[WeightRecordResponse.model_validate(r) for r in records],
    )


@router.post(
    "",
    response_model=WeightRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add weight measurement",
    description="Records a new weight entry in PostgreSQL and updates the user's current_weight if a profile exists.",
)
def add_weight_record(
    payload: WeightCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = WeightHistory(
        user_id=current_user.user_id,
        weight=payload.weight,
    )
    db.add(record)

    profile = db.scalar(
        select(UserProfile).where(UserProfile.user_id == current_user.user_id)
    )
    if profile:
        profile.current_weight = payload.weight

    db.commit()
    db.refresh(record)
    return WeightRecordResponse.model_validate(record)

