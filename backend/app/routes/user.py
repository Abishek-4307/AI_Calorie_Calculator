"""User registration and login API endpoints (Phase 2 in-memory store)."""

from fastapi import APIRouter, HTTPException, status
from app.schemas.user_schema import (
    UserAuthResponse,
    UserLoginRequest,
    UserPublicResponse,
    UserRegisterRequest,
)
from app.services.store import USERS_DB, generate_id, hash_password, verify_password

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.post(
    "/register",
    response_model=UserAuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Validates registration input, checks for duplicate email, hashes the password, and stores the user in temporary in-memory storage.",
)
def register_user(payload: UserRegisterRequest):
    normalized_email = payload.email.lower()
    if normalized_email in USERS_DB:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user_record = {
        "id": generate_id("usr"),
        "full_name": payload.full_name,
        "email": normalized_email,
        "password_hash": hash_password(payload.password),
    }
    USERS_DB[normalized_email] = user_record

    return UserAuthResponse(
        message="Account registered successfully.",
        user=UserPublicResponse(
            id=user_record["id"],
            full_name=user_record["full_name"],
            email=user_record["email"],
        ),
    )


@router.post(
    "/login",
    response_model=UserAuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user credentials",
    description="Verifies email and hashed password against temporary in-memory user records. JWT tokens will be added in a later phase.",
)
def login_user(payload: UserLoginRequest):
    normalized_email = payload.email.lower()
    user_record = USERS_DB.get(normalized_email)

    if not user_record or not verify_password(payload.password, user_record["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    return UserAuthResponse(
        message="Login successful.",
        user=UserPublicResponse(
            id=user_record["id"],
            full_name=user_record["full_name"],
            email=user_record["email"],
        ),
    )

