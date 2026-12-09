"""Food Diary CRUD endpoints backed by PostgreSQL food_diary table."""

from datetime import date, datetime, time, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.food import Food
from app.models.food_diary import FoodDiary
from app.models.user import User
from app.schemas.diary_schema import (
    DiaryCreateRequest,
    DiaryEntryResponse,
    DiaryListResponse,
    DiaryUpdateRequest,
)
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/diary", tags=["Food Diary"])


def _compute_nutritional_totals(food: Food, quantity: float) -> dict[str, float]:
    return {
        "total_calories": round(food.calories * quantity, 2),
        "total_protein": round(food.protein * quantity, 2),
        "total_carbohydrates": round(food.carbohydrates * quantity, 2),
        "total_fat": round(food.fat * quantity, 2),
        "total_fiber": round(food.fiber * quantity, 2),
    }


@router.get(
    "",
    response_model=DiaryListResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve daily food diary entries",
    description="Fetches food diary entries for the authenticated user (optionally filtered by date) along with daily macro totals.",
)
def get_daily_diary(
    entry_date: date | None = Query(default=None, description="Filter by YYYY-MM-DD (defaults to today UTC)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_date = entry_date or datetime.now(timezone.utc).date()
    start_dt = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(target_date, time.max, tzinfo=timezone.utc)

    entries = db.scalars(
        select(FoodDiary)
        .where(
            FoodDiary.user_id == current_user.user_id,
            FoodDiary.consumed_at >= start_dt,
            FoodDiary.consumed_at <= end_dt,
        )
        .order_by(FoodDiary.consumed_at.asc(), FoodDiary.entry_id.asc())
    ).all()

    return DiaryListResponse(
        count=len(entries),
        total_calories=round(sum(e.total_calories for e in entries), 2),
        total_protein=round(sum(e.total_protein for e in entries), 2),
        total_carbohydrates=round(sum(e.total_carbohydrates for e in entries), 2),
        total_fat=round(sum(e.total_fat for e in entries), 2),
        total_fiber=round(sum(e.total_fiber for e in entries), 2),
        entries=[DiaryEntryResponse.model_validate(e) for e in entries],
    )


@router.post(
    "",
    response_model=DiaryEntryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add food diary entry",
    description="Logs a food item into the authenticated user's food diary, storing nutritional snapshots scaled by quantity.",
)
def add_diary_entry(
    payload: DiaryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == payload.food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {payload.food_id} was not found.",
        )

    totals = _compute_nutritional_totals(food, payload.quantity)
    entry = FoodDiary(
        user_id=current_user.user_id,
        food_id=food.food_id,
        meal_type=payload.meal_type,
        quantity=payload.quantity,
        food_name_snapshot=food.food_name,
        serving_size_snapshot=food.serving_size,
        **totals,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return DiaryEntryResponse.model_validate(entry)


@router.put(
    "/{entry_id}",
    response_model=DiaryEntryResponse,
    status_code=status.HTTP_200_OK,
    summary="Update food diary entry quantity or meal",
    description="Updates quantity and/or meal_type for a diary entry owned by the authenticated user and recalculates nutritional totals.",
)
def update_diary_entry(
    entry_id: int,
    payload: DiaryUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = db.scalar(select(FoodDiary).where(FoodDiary.entry_id == entry_id))
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} was not found.",
        )
    if entry.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to modify another user's diary entry.",
        )

    if payload.meal_type is not None:
        entry.meal_type = payload.meal_type

    if payload.quantity is not None:
        food = db.scalar(select(Food).where(Food.food_id == entry.food_id))
        if food:
            totals = _compute_nutritional_totals(food, payload.quantity)
            entry.quantity = payload.quantity
            entry.total_calories = totals["total_calories"]
            entry.total_protein = totals["total_protein"]
            entry.total_carbohydrates = totals["total_carbohydrates"]
            entry.total_fat = totals["total_fat"]
            entry.total_fiber = totals["total_fiber"]
        else:
            ratio = payload.quantity / entry.quantity
            entry.quantity = payload.quantity
            entry.total_calories = round(entry.total_calories * ratio, 2)
            entry.total_protein = round(entry.total_protein * ratio, 2)
            entry.total_carbohydrates = round(entry.total_carbohydrates * ratio, 2)
            entry.total_fat = round(entry.total_fat * ratio, 2)
            entry.total_fiber = round(entry.total_fiber * ratio, 2)

    db.commit()
    db.refresh(entry)
    return DiaryEntryResponse.model_validate(entry)


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete food diary entry",
    description="Removes a food diary entry owned by the authenticated user from PostgreSQL.",
)
def delete_diary_entry(
    entry_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = db.scalar(select(FoodDiary).where(FoodDiary.entry_id == entry_id))
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diary entry {entry_id} was not found.",
        )
    if entry.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete another user's diary entry.",
        )

    db.delete(entry)
    db.commit()
    return {"message": f"Diary entry {entry_id} deleted successfully."}

