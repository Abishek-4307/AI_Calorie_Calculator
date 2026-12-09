"""Calorie calculation preview API endpoint (protected by JWT + mandatory profile completion)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.food_schema import CalorieCalculateRequest, CalorieCalculateResponse
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/calorie", tags=["Calorie Calculator"])

CALORIE_SAMPLE_PRESETS: dict[str, dict] = {
    "Sedentary": {"bmr": 1740, "tdee": 2088, "maintenance": 2090, "deficit": 1590, "surplus": 2390},
    "Lightly Active": {"bmr": 1740, "tdee": 2392, "maintenance": 2390, "deficit": 1890, "surplus": 2690},
    "Moderately Active": {"bmr": 1740, "tdee": 2650, "maintenance": 2650, "deficit": 2150, "surplus": 2950},
    "Very Active": {"bmr": 1740, "tdee": 3000, "maintenance": 3000, "deficit": 2500, "surplus": 3300},
    "Extremely Active": {"bmr": 1740, "tdee": 3305, "maintenance": 3305, "deficit": 2805, "surplus": 3605},
}


@router.post(
    "/calculate",
    response_model=CalorieCalculateResponse,
    status_code=status.HTTP_200_OK,
    summary="Preview calorie calculation results",
    description="Requires authenticated user with a completed profile. Final calorie engine will be implemented in Phase 5.",
)
def calculate_calories(
    payload: CalorieCalculateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalar(
        select(UserProfile).where(UserProfile.user_id == current_user.user_id)
    )
    if not profile or not profile.is_completed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Profile completion is required before accessing the calorie calculator.",
        )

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
        note="Sample calculation results returned. Final calorie calculation engine will be implemented in Phase 5.",
    )
