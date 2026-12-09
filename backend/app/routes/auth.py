"""Authentication routes: register, login (JWT + HttpOnly cookie + CSRF), me, change-password, logout."""

import secrets
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import (
    COOKIE_NAME,
    COOKIE_SAMESITE,
    COOKIE_SECURE,
    CSRF_COOKIE_NAME,
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
)
from app.database import get_db
from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.auth_schema import (
    AuthLoginRequest,
    AuthLoginResponse,
    AuthRegisterRequest,
    AuthRegisterResponse,
    AuthUserSummary,
    ChangePasswordRequest,
    MessageResponse,
)
from app.services.auth_context import get_current_user
from app.services.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _has_completed_profile(db: Session, user_id: int) -> bool:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    return bool(profile and profile.is_completed)


def _set_auth_cookies(response: Response, access_token: str, csrf_token: str) -> None:
    max_age = JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
    response.set_cookie(
        key=COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=max_age,
        path="/",
    )


@router.post(
    "/register",
    response_model=AuthRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description="Validates fields, checks password strength and confirmation, prevents duplicate emails, hashes with Argon2, and persists in PostgreSQL.",
)
def register(payload: AuthRegisterRequest, db: Session = Depends(get_db)):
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

    return AuthRegisterResponse(
        message="Account created successfully. Please sign in to continue.",
        user_id=user.user_id,
        full_name=user.full_name,
        email=user.email,
    )


@router.post(
    "/login",
    response_model=AuthLoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user and issue JWT cookie",
    description="Verifies email and hashed password, generates a signed JWT access token, and sets HttpOnly + CSRF cookies.",
)
def login(payload: AuthLoginRequest, response: Response, db: Session = Depends(get_db)):
    normalized_email = payload.email.lower()
    user = db.scalar(select(User).where(User.email == normalized_email, User.is_active.is_(True)))

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    access_token = create_access_token(user_id=user.user_id, email=user.email)
    csrf_token = secrets.token_urlsafe(32)
    _set_auth_cookies(response, access_token, csrf_token)

    profile_completed = _has_completed_profile(db, user.user_id)
    return AuthLoginResponse(
        message="Login successful.",
        user=AuthUserSummary(
            user_id=user.user_id,
            full_name=user.full_name,
            email=user.email,
            created_at=user.created_at,
            profile_completed=profile_completed,
        ),
        expires_in=JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        access_token=access_token,
        csrf_token=csrf_token,
    )


@router.get(
    "/me",
    response_model=AuthUserSummary,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user info",
    description="Returns current authenticated user metadata and profile completion status.",
)
def get_me(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile_completed = _has_completed_profile(db, current_user.user_id)
    # Ensure CSRF cookie stays present for active cookie sessions
    csrf_token = secrets.token_urlsafe(32)
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    return AuthUserSummary(
        user_id=current_user.user_id,
        full_name=current_user.full_name,
        email=current_user.email,
        created_at=current_user.created_at,
        profile_completed=profile_completed,
    )


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change authenticated user's password",
    description="Verifies current password, validates new password strength, hashes with Argon2, and updates PostgreSQL.",
)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to update password. Please verify your credentials and try again.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return MessageResponse(message="Password updated successfully.")


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign out and clear authentication cookies",
    description="Removes HttpOnly access_token and csrf_token cookies from the client.",
)
def logout(response: Response):
    response.delete_cookie(key=COOKIE_NAME, path="/")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")
    return MessageResponse(message="Logged out successfully.")

