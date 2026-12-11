"""Phase 7 Indian & International Food Database, Lookup, Quantity Calculator, and Favorites API."""

import json
import math
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.food import FavoriteFood, Food
from app.models.user import User
from app.schemas.food_schema import (
    FavoriteStatusResponse,
    FoodCalculateRequest,
    FoodCalculateResponse,
    FoodCreateRequest,
    FoodItemResponse,
    FoodListResponse,
    FoodUpdateRequest,
    ServingOptionSchema,
)
from app.services.auth_context import get_current_user, get_optional_user
from app.services.food_dataset import FOOD_DATASET_100_PLUS
from app.services.seed import seed_foods
from app.services.unit_utils import compute_grams_per_unit, infer_unit_defaults

router = APIRouter(prefix="/api/foods", tags=["Food Database"])

_DAIRY_FOOD_NAMES = (
    "milk",
    "toned milk",
    "curd",
    "buttermilk",
    "paneer",
    "low-fat paneer",
    "greek yogurt",
    "sweet lassi",
    "mango lassi",
    "badam milk",
)

_BREAKFAST_FOOD_NAMES = (
    "idli",
    "dosa",
    "masala dosa",
    "plain dosa",
    "rava dosa",
    "uttapam",
    "pongal",
    "upma",
    "appam",
    "puttu",
    "set dosa",
    "pesarattu",
    "medu vada",
    "poha",
    "boiled egg",
    "omelette",
    "egg bhurji",
    "oats",
    "rolled oats",
    "bread",
    "whole wheat toast",
)

_FOOD_SEED_SYNCED = False


def _ensure_foods_seeded(db: Session) -> None:
    global _FOOD_SEED_SYNCED
    total_count = db.scalar(select(func.count(Food.food_id))) or 0
    if not _FOOD_SEED_SYNCED or total_count < len(FOOD_DATASET_100_PLUS):
        seed_foods(db)
        _FOOD_SEED_SYNCED = True


def _user_favorite_ids(db: Session, user: User | None) -> set[int]:
    if not user:
        return set()
    return set(
        db.scalars(
            select(FavoriteFood.food_id).where(FavoriteFood.user_id == user.user_id)
        ).all()
    )


def _serialize_food(food: Food, fav_ids: set[int]) -> FoodItemResponse:
    serving_options: list[ServingOptionSchema] = []
    if food.serving_options_json:
        try:
            raw_opts = json.loads(food.serving_options_json)
            serving_options = [ServingOptionSchema(**o) for o in raw_opts]
        except (ValueError, TypeError):
            serving_options = []

    if not serving_options:
        serving_options = [
            ServingOptionSchema(label=food.default_serving_unit, grams=food.default_serving_size),
            ServingOptionSchema(label="100 g", grams=100.0),
            ServingOptionSchema(label="150 g", grams=150.0),
            ServingOptionSchema(label="200 g", grams=200.0),
        ]

    serving_unit = getattr(food, "serving_unit", None) or "grams"
    unit_type = getattr(food, "unit_type", None) or "weight"
    reference_quantity = float(getattr(food, "reference_quantity", None) or food.default_serving_size or 100.0)
    grams_per_unit = compute_grams_per_unit(food.default_serving_size, reference_quantity, unit_type)

    return FoodItemResponse(
        food_id=food.food_id,
        food_name=food.food_name,
        category=food.category,
        serving_size=food.serving_size,
        calories=food.calories,
        protein=food.protein,
        carbohydrates=food.carbohydrates,
        fat=food.fat,
        fiber=food.fiber,
        calories_per_100g=food.calories_per_100g,
        protein_per_100g=food.protein_per_100g,
        carbohydrates_per_100g=food.carbohydrates_per_100g,
        fat_per_100g=food.fat_per_100g,
        fiber_per_100g=food.fiber_per_100g,
        default_serving_size=food.default_serving_size,
        default_serving_unit=food.default_serving_unit,
        serving_unit=serving_unit,
        unit_type=unit_type,
        reference_quantity=reference_quantity,
        grams_per_unit=grams_per_unit,
        serving_options=serving_options,
        is_vegetarian=food.is_vegetarian,
        preparation_method=food.preparation_method,
        is_favorite=(food.food_id in fav_ids),
        created_at=food.created_at,
    )


def _paginated_food_response(
    db: Session,
    stmt,
    page: int,
    page_size: int,
    user: User | None,
) -> FoodListResponse:
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    offset = (page - 1) * page_size
    rows = db.scalars(stmt.order_by(Food.food_name.asc()).offset(offset).limit(page_size)).all()
    fav_ids = _user_favorite_ids(db, user)
    return FoodListResponse(
        count=len(rows),
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        foods=[_serialize_food(item, fav_ids) for item in rows],
    )


def _apply_category_filter(stmt, category: str | None):
    if not category or category.strip().lower() == "all":
        return stmt
    key = category.strip().lower()
    if key == "dairy":
        return stmt.where(
            or_(
                func.lower(Food.category) == "dairy",
                func.lower(Food.food_name).in_(_DAIRY_FOOD_NAMES),
            )
        )
    if key in ("non-vegetarian", "non-veg", "non vegetarian"):
        return stmt.where(Food.is_vegetarian.is_(False))
    if key == "breakfast":
        return stmt.where(
            or_(
                func.lower(Food.category) == "breakfast",
                func.lower(Food.food_name).in_(_BREAKFAST_FOOD_NAMES),
            )
        )
    return stmt.where(func.lower(Food.category) == key)


@router.get(
    "",
    response_model=FoodListResponse,
    status_code=status.HTTP_200_OK,
    summary="List foods with pagination and filters",
    description="Retrieves foods from PostgreSQL with pagination, search, and category filtering.",
)
def list_foods(
    search: str | None = Query(default=None, description="Partial search by name, category, or preparation"),
    category: str | None = Query(default=None, description="Filter by category"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=200),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _ensure_foods_seeded(db)
    stmt = _apply_category_filter(select(Food), category)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Food.food_name.ilike(pattern),
                Food.category.ilike(pattern),
                Food.preparation_method.ilike(pattern),
            )
        )

    return _paginated_food_response(db, stmt, page, page_size, current_user)


@router.get(
    "/search",
    response_model=FoodListResponse,
    status_code=status.HTTP_200_OK,
    summary="Search foods by name",
    description="Case-insensitive partial search across food names, categories, and preparation methods.",
)
def search_foods(
    q: str = Query(default="", description="Search term, e.g. idli"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=200),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _ensure_foods_seeded(db)
    stmt = select(Food)
    if q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Food.food_name.ilike(pattern),
                Food.category.ilike(pattern),
                Food.preparation_method.ilike(pattern),
            )
        )
    return _paginated_food_response(db, stmt, page, page_size, current_user)


@router.get(
    "/favorites",
    response_model=FoodListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user's favourite foods",
    description="Returns private favourite foods associated with the JWT-authenticated user.",
)
def get_favorite_foods(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Food)
        .join(FavoriteFood, FavoriteFood.food_id == Food.food_id)
        .where(FavoriteFood.user_id == current_user.user_id)
    )
    return _paginated_food_response(db, stmt, page, page_size, current_user)


@router.get(
    "/category/{category}",
    response_model=FoodListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get foods by category",
    description="Retrieve foods belonging to a specific category (e.g., South Indian, North Indian, Rice, Protein).",
)
def get_foods_by_category(
    category: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    _ensure_foods_seeded(db)
    stmt = _apply_category_filter(select(Food), category)
    return _paginated_food_response(db, stmt, page, page_size, current_user)


@router.post(
    "/calculate",
    response_model=FoodCalculateResponse,
    status_code=status.HTTP_200_OK,
    summary="Calculate nutrition for a food quantity",
    description="Calculates total calories, protein, carbohydrates, fat, and fiber from per-100g nutrition for a custom gram quantity or serving count.",
)
def calculate_food_nutrition(
    payload: FoodCalculateRequest,
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == payload.food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {payload.food_id} was not found.",
        )

    serving_unit = getattr(food, "serving_unit", None) or "grams"
    unit_type = getattr(food, "unit_type", None) or "weight"
    reference_quantity = float(getattr(food, "reference_quantity", None) or food.default_serving_size or 100.0)
    grams_per_unit = compute_grams_per_unit(food.default_serving_size, reference_quantity, unit_type)

    if payload.quantity_grams is not None:
        grams = float(payload.quantity_grams)
        unit_qty = (
            float(payload.unit_quantity)
            if payload.unit_quantity is not None
            else round(grams / grams_per_unit, 2)
        )
    else:
        unit_qty = float(payload.unit_quantity)
        grams = round(unit_qty * grams_per_unit, 2)
        if grams <= 0 or grams > 5000:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Computed weight must be greater than 0 g and at most 5,000 g.",
            )

    factor = grams / 100.0

    return FoodCalculateResponse(
        food_id=food.food_id,
        food_name=food.food_name,
        category=food.category,
        quantity_grams=round(grams, 1),
        unit_quantity=round(unit_qty, 2),
        serving_unit=serving_unit,
        unit_type=unit_type,
        calories=round(food.calories_per_100g * factor, 1),
        protein=round(food.protein_per_100g * factor, 1),
        carbohydrates=round(food.carbohydrates_per_100g * factor, 1),
        fat=round(food.fat_per_100g * factor, 1),
        fiber=round(food.fiber_per_100g * factor, 1),
        default_serving_size=food.default_serving_size,
        default_serving_unit=food.default_serving_unit,
        is_vegetarian=food.is_vegetarian,
        preparation_method=food.preparation_method,
        is_estimate=True,
        note=(
            "Approximate nutritional estimate scaled from per-100g reference values; "
            "actual values vary with recipe oil, sugar, and preparation."
        ),
    )


@router.post(
    "/{food_id}/favorite",
    response_model=FavoriteStatusResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a food to user's favourites",
    description="Marks a food item as a private favourite for the authenticated user.",
)
def add_favorite_food(
    food_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {food_id} was not found.",
        )

    existing = db.scalar(
        select(FavoriteFood).where(
            FavoriteFood.user_id == current_user.user_id,
            FavoriteFood.food_id == food_id,
        )
    )
    if not existing:
        db.add(FavoriteFood(user_id=current_user.user_id, food_id=food_id))
        db.commit()

    return FavoriteStatusResponse(
        message=f"Added '{food.food_name}' to favourites.",
        food_id=food_id,
        is_favorite=True,
    )


@router.delete(
    "/{food_id}/favorite",
    response_model=FavoriteStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Remove a food from user's favourites",
    description="Removes a food item from the authenticated user's private favourites.",
)
def remove_favorite_food(
    food_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fav = db.scalar(
        select(FavoriteFood).where(
            FavoriteFood.user_id == current_user.user_id,
            FavoriteFood.food_id == food_id,
        )
    )
    if not fav:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food item is not in your favourites.",
        )

    db.delete(fav)
    db.commit()
    return FavoriteStatusResponse(
        message="Removed food from favourites.",
        food_id=food_id,
        is_favorite=False,
    )


@router.get(
    "/{food_id}",
    response_model=FoodItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Get food details by ID",
    description="Retrieve complete nutritional information, per-100g macros, serving options, and favourite status.",
)
def get_food_by_id(
    food_id: int,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {food_id} was not found.",
        )
    fav_ids = _user_favorite_ids(db, current_user)
    return _serialize_food(food, fav_ids)


@router.post(
    "",
    response_model=FoodItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new food item",
    description="Inserts a new food record into PostgreSQL while preventing duplicate food names.",
)
def create_food(
    payload: FoodCreateRequest,
    current_user: User = Depends(get_current_user),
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

    serving_g = payload.default_serving_size or 100.0
    scale = 100.0 / serving_g
    data = payload.model_dump()
    data["calories_per_100g"] = (
        payload.calories_per_100g
        if payload.calories_per_100g is not None
        else round(payload.calories * scale, 1)
    )
    data["protein_per_100g"] = (
        payload.protein_per_100g
        if payload.protein_per_100g is not None
        else round(payload.protein * scale, 1)
    )
    data["carbohydrates_per_100g"] = (
        payload.carbohydrates_per_100g
        if payload.carbohydrates_per_100g is not None
        else round(payload.carbohydrates * scale, 1)
    )
    data["fat_per_100g"] = (
        payload.fat_per_100g
        if payload.fat_per_100g is not None
        else round(payload.fat * scale, 1)
    )
    data["fiber_per_100g"] = (
        payload.fiber_per_100g
        if payload.fiber_per_100g is not None
        else round(payload.fiber * scale, 1)
    )
    data["default_serving_unit"] = payload.default_serving_unit or payload.serving_size
    inferred_unit, inferred_type, inferred_ref = infer_unit_defaults(
        data["default_serving_unit"],
        serving_g,
    )
    data["serving_unit"] = payload.serving_unit or inferred_unit
    data["unit_type"] = payload.unit_type or inferred_type
    data["reference_quantity"] = payload.reference_quantity or inferred_ref

    food = Food(**data)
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

    return _serialize_food(food, _user_favorite_ids(db, current_user))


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
    current_user: User = Depends(get_current_user),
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
    return _serialize_food(food, _user_favorite_ids(db, current_user))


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
