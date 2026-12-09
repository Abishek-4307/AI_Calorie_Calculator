"""Profile API endpoints backed by PostgreSQL user_profiles table and protected by JWT."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.profile_schema import ProfileInputSchema, ProfileReadSchema, ProfileResponse
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/profile", tags=["Profile"])


def _to_read_schema(profile: UserProfile, user: User) -> ProfileReadSchema:
    return ProfileReadSchema(
        profile_id=profile.profile_id,
        user_id=profile.user_id,
        name=user.full_name,
        age=profile.age,
        gender=profile.gender,
        height=profile.height,
        current_weight=profile.current_weight,
        target_weight=profile.target_weight,
        activity_level=profile.activity_level,
        fitness_goal=profile.fitness_goal,
        is_completed=profile.is_completed,
        updated_at=profile.updated_at,
    )


@router.get(
    "/me",
    response_model=ProfileReadSchema,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user's profile",
    description="Retrieve the authenticated user's profile from PostgreSQL using JWT identity.",
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalar(
        select(UserProfile).where(UserProfile.user_id == current_user.user_id)
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile is incomplete. Please complete your profile first.",
        )
    return _to_read_schema(profile, current_user)


@router.post(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create authenticated user's profile",
    description="Creates the authenticated user's profile in PostgreSQL. Uses JWT user_id only.",
)
def create_profile(
    payload: ProfileInputSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.scalar(
        select(UserProfile).where(UserProfile.user_id == current_user.user_id)
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Profile already exists for this user. Use PUT /api/profile to update.",
        )

    if payload.name:
        current_user.full_name = payload.name

    profile = UserProfile(
        user_id=current_user.user_id,
        age=payload.age,
        gender=payload.gender,
        height=payload.height,
        current_weight=payload.current_weight,
        target_weight=payload.target_weight,
        activity_level=payload.activity_level,
        fitness_goal=payload.fitness_goal,
        is_completed=True,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    db.refresh(current_user)

    return ProfileResponse(
        message="Profile completed and saved successfully.",
        profile=_to_read_schema(profile, current_user),
    )


@router.put(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update authenticated user's profile",
    description="Creates or updates the authenticated user's profile in PostgreSQL using JWT user_id only.",
)
def update_profile(
    payload: ProfileInputSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name:
        current_user.full_name = payload.name

    profile = db.scalar(
        select(UserProfile).where(UserProfile.user_id == current_user.user_id)
    )
    if not profile:
        profile = UserProfile(
            user_id=current_user.user_id,
            age=payload.age,
            gender=payload.gender,
            height=payload.height,
            current_weight=payload.current_weight,
            target_weight=payload.target_weight,
            activity_level=payload.activity_level,
            fitness_goal=payload.fitness_goal,
            is_completed=True,
        )
        db.add(profile)
    else:
        profile.age = payload.age
        profile.gender = payload.gender
        profile.height = payload.height
        profile.current_weight = payload.current_weight
        profile.target_weight = payload.target_weight
        profile.activity_level = payload.activity_level
        profile.fitness_goal = payload.fitness_goal
        profile.is_completed = True

    db.commit()
    db.refresh(profile)
    db.refresh(current_user)

    return ProfileResponse(
        message="Profile saved successfully.",
        profile=_to_read_schema(profile, current_user),
    )
