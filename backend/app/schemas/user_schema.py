"""Pydantic schemas for user registration and login."""

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100, description="User's full name")
    email: EmailStr = Field(..., description="Valid user email address")
    password: str = Field(..., min_length=6, max_length=128, description="Account password (min 6 chars)")

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return cleaned


class UserLoginRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered email address")
    password: str = Field(..., min_length=1, max_length=128, description="User password")


class UserPublicResponse(BaseModel):
    id: str = Field(..., description="Unique user identifier")
    full_name: str = Field(..., description="User's full name")
    email: EmailStr = Field(..., description="User's email address")


class UserAuthResponse(BaseModel):
    message: str = Field(..., description="Authentication status message")
    user: UserPublicResponse = Field(..., description="Public user profile without password")

