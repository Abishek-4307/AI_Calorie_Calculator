"""User registration, login, retrieval, and update API endpoints backed by PostgreSQL."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user_schema import (
    UserAuthResponse,
    UserLoginRequest,
    UserPublicResponse,
    UserRegisterRequest,
    UserUpdateRequest,
)
from app.services.auth_context import get_current_user
from app.services.security import hash_password, verify_password

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.post(
    "/register",
    response_model=UserAuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Validates registration input, hashes the password with bcrypt, checks duplicate email, and stores the user in PostgreSQL.",
)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    return UserAuthResponse(
        message="Account registered successfully.",
        user=UserPublicResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=UserAuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user credentials",
    description="Verifies email and bcrypt password hash against PostgreSQL user records.",
)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.lower()
    user = db.scalar(select(User).where(User.email == normalized_email))

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    return UserAuthResponse(
        message="Login successful.",
        user=UserPublicResponse.model_validate(user),
    )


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
