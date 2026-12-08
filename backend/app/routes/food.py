"""Food database API endpoints (temporary in-memory sample food items)."""

from fastapi import APIRouter, HTTPException, Query, status
from app.schemas.food_schema import FoodCreateRequest, FoodItemResponse, FoodListResponse
from app.services.store import FOODS_DB, generate_id

router = APIRouter(prefix="/api/foods", tags=["Food Database"])


@router.get(
    "",
    response_model=FoodListResponse,
    status_code=status.HTTP_200_OK,
    summary="List food items",
    description="Returns sample food items with optional search query and category filtering.",
)
def list_foods(
    search: str | None = Query(default=None, description="Filter foods by name or category"),
    category: str | None = Query(default=None, description="Filter by exact food category"),
):
    results = FOODS_DB

    if category and category.lower() != "all":
        results = [f for f in results if f["category"].lower() == category.lower()]

    if search:
        q = search.strip().lower()
        results = [
            f
            for f in results
            if q in f["name"].lower() or q in f["category"].lower()
        ]

    return FoodListResponse(
        count=len(results),
        foods=[FoodItemResponse(**item) for item in results],
    )


@router.get(
    "/{food_id}",
    response_model=FoodItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Get food item details",
    description="Retrieve nutrition details for a specific food item by its Food ID.",
)
def get_food_by_id(food_id: str):
    for item in FOODS_DB:
        if item["id"] == food_id:
            return FoodItemResponse(**item)

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Food item '{food_id}' was not found.",
    )


@router.post(
    "",
    response_model=FoodItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new food item",
    description="Adds a new food item to the temporary in-memory food database.",
)
def create_food(payload: FoodCreateRequest):
    new_food = {
        "id": generate_id("food"),
        **payload.model_dump(),
    }
    FOODS_DB.append(new_food)
    return FoodItemResponse(**new_food)

