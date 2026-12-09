"""Protected user account endpoints backed by PostgreSQL and JWT authentication."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user_schema import UserPublicResponse, UserUpdateRequest
from app.services.auth_context import get_current_user

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve current authenticated user",
    description="Returns public account details for the JWT-authenticated user.",
)
def get_current_user_details(current_user: User = Depends(get_current_user)):
    return UserPublicResponse.model_validate(current_user)


@router.get(
    "/{user_id}",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve user information",
    description="Retrieve public user details for the authenticated user without exposing password hashes.",
)
def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access another user's record.",
        )

    user = db.scalar(select(User).where(User.user_id == user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserPublicResponse.model_validate(user)


@router.put(
    "/{user_id}",
    response_model=UserPublicResponse,
    status_code=status.HTTP_200_OK,
    summary="Update user information",
    description="Update full name or email for the authenticated user.",
)
def update_user_by_id(
    user_id: int,
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to modify another user's record.",
        )

    if payload.full_name is not None:
        current_user.full_name = payload.full_name

    if payload.email is not None:
        normalized_email = payload.email.lower()
        duplicate = db.scalar(
            select(User).where(
                User.email == normalized_email,
                User.user_id != current_user.user_id,
            )
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This email is already registered to another account.",
            )
        current_user.email = normalized_email

    db.commit()
    db.refresh(current_user)
    return UserPublicResponse.model_validate(current_user)
