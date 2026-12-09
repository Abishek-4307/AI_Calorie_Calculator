"""Food database CRUD endpoints backed by PostgreSQL foods table."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.food import Food
from app.models.user import User
from app.schemas.food_schema import (
    FoodCreateRequest,
    FoodItemResponse,
    FoodListResponse,
    FoodUpdateRequest,
)
from app.services.auth_context import get_current_user
from app.services.seed import seed_foods

router = APIRouter(prefix="/api/foods", tags=["Food Database"])


@router.get(
    "",
    response_model=FoodListResponse,
    status_code=status.HTTP_200_OK,
    summary="List or search foods",
    description="Retrieves foods from PostgreSQL with optional search query and category filter.",
)
def list_foods(
    search: str | None = Query(default=None, description="Search foods by name or category"),
    category: str | None = Query(default=None, description="Filter by exact food category"),
    db: Session = Depends(get_db),
):
    if db.scalar(select(func.count(Food.food_id))) == 0:
        seed_foods(db)

    stmt = select(Food)

    if category and category.lower() != "all":
        stmt = stmt.where(func.lower(Food.category) == category.strip().lower())

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Food.food_name.ilike(pattern),
                Food.category.ilike(pattern),
            )
        )

    foods = db.scalars(stmt.order_by(Food.food_name.asc())).all()
    return FoodListResponse(
        count=len(foods),
        foods=[FoodItemResponse.model_validate(item) for item in foods],
    )


@router.get(
    "/{food_id}",
    response_model=FoodItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Get food by ID",
    description="Retrieve a single food record by food_id from PostgreSQL.",
)
def get_food_by_id(food_id: int, db: Session = Depends(get_db)):
    food = db.scalar(select(Food).where(Food.food_id == food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {food_id} was not found.",
        )
    return FoodItemResponse.model_validate(food)


@router.post(
    "",
    response_model=FoodItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new food item",
    description="Inserts a new food record into PostgreSQL while preventing duplicate food names.",
)
def create_food(
    payload: FoodCreateRequest,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    duplicate = db.scalar(
        select(Food).where(func.lower(Food.food_name) == payload.food_name.lower())
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Food '{payload.food_name}' already exists.",
        )

    food = Food(**payload.model_dump())
    db.add(food)
    try:
        db.commit()
        db.refresh(food)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Food '{payload.food_name}' already exists.",
        ) from exc

    return FoodItemResponse.model_validate(food)


@router.put(
    "/{food_id}",
    response_model=FoodItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a food item",
    description="Updates nutritional or serving attributes of an existing food record in PostgreSQL.",
)
def update_food(
    food_id: int,
    payload: FoodUpdateRequest,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {food_id} was not found.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "food_name" in updates and updates["food_name"]:
        duplicate = db.scalar(
            select(Food).where(
                func.lower(Food.food_name) == updates["food_name"].lower(),
                Food.food_id != food_id,
            )
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Food '{updates['food_name']}' already exists.",
            )

    for key, value in updates.items():
        setattr(food, key, value)

    db.commit()
    db.refresh(food)
    return FoodItemResponse.model_validate(food)


@router.delete(
    "/{food_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a food item",
    description="Deletes a food item from PostgreSQL if it is not referenced by existing food diary entries.",
)
def delete_food(
    food_id: int,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {food_id} was not found.",
        )

    try:
        db.delete(food)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete food item because it is referenced by existing diary entries.",
        ) from exc

    return {"message": f"Food item {food_id} deleted successfully."}
