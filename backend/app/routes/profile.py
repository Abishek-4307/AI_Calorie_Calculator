"""Profile API endpoints for reading, creating, and updating user biometrics."""

from fastapi import APIRouter, status
from app.schemas.profile_schema import ProfileResponse, ProfileSchema
from app.services.store import PROFILE_DB

router = APIRouter(prefix="/api/profile", tags=["Profile"])


@router.get(
    "",
    response_model=ProfileSchema,
    status_code=status.HTTP_200_OK,
    summary="Get user profile",
    description="Retrieve the user's current profile metrics, activity level, and fitness goal.",
)
def get_profile():
    return ProfileSchema(**PROFILE_DB)


@router.post(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or overwrite user profile",
    description="Create or replace the user's temporary profile record with Pydantic validation.",
)
def create_profile(payload: ProfileSchema):
    PROFILE_DB.clear()
    PROFILE_DB.update(payload.model_dump())
    return ProfileResponse(
        message="Profile saved successfully.",
        profile=ProfileSchema(**PROFILE_DB),
    )


@router.put(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update user profile",
    description="Update the user's temporary profile record.",
)
def update_profile(payload: ProfileSchema):
    PROFILE_DB.update(payload.model_dump())
    return ProfileResponse(
        message="Profile updated successfully.",
        profile=ProfileSchema(**PROFILE_DB),
    )

