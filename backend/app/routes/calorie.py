"""Calorie calculation preview API endpoint (Phase 2 sample response)."""

from fastapi import APIRouter, status
from app.schemas.food_schema import CalorieCalculateRequest, CalorieCalculateResponse
from app.services.store import CALORIE_SAMPLE_PRESETS

router = APIRouter(prefix="/api/calorie", tags=["Calorie Calculator"])


@router.post(
    "/calculate",
    response_model=CalorieCalculateResponse,
    status_code=status.HTTP_200_OK,
    summary="Preview calorie calculation results",
    description="Accepts user biometrics and goals, returning sample Phase 2 placeholder calculation results. Actual calculation engine will be implemented in Phase 5.",
)
def calculate_calories(payload: CalorieCalculateRequest):
    preset = CALORIE_SAMPLE_PRESETS.get(
        payload.activity_level,
        CALORIE_SAMPLE_PRESETS["Moderately Active"],
    )

    if payload.fitness_goal == "Lose Weight":
        recommended = preset["deficit"]
    elif payload.fitness_goal == "Gain Weight":
        recommended = preset["surplus"]
    else:
        recommended = preset["maintenance"]

    return CalorieCalculateResponse(
        bmr=preset["bmr"],
        tdee=preset["tdee"],
        maintenance_calories=preset["maintenance"],
        calorie_deficit_target=preset["deficit"],
        calorie_surplus_target=preset["surplus"],
        recommended_calories=recommended,
        activity_level=payload.activity_level,
        fitness_goal=payload.fitness_goal,
        is_sample=True,
        note="Sample calculation results returned for Phase 2. Actual calculation engine will be implemented in Phase 5.",
    )

