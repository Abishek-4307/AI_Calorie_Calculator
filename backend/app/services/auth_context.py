"""
Reusable JWT authentication dependency supporting HttpOnly cookies (with double-submit CSRF protection)
and Authorization Bearer headers. Never trusts client-supplied user_id.
"""

import hmac
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import COOKIE_NAME, CSRF_COOKIE_NAME
from app.database import get_db
from app.models.user import User
from app.services.security import decode_access_token

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _extract_token(request: Request) -> tuple[str | None, bool]:
    """Return (token, used_cookie) from Authorization header or HttpOnly cookie."""
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        if token:
            return token, False

    cookie_token = request.cookies.get(COOKIE_NAME)
    if cookie_token:
        return cookie_token, True

    return None, False


def _verify_csrf(request: Request) -> None:
    """Validate double-submit CSRF token for cookie-authenticated mutating requests."""
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    csrf_header = request.headers.get("X-CSRF-Token")
    if not csrf_cookie or not csrf_header or not hmac.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed. Please refresh and try again.",
        )


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    token, used_cookie = _extract_token(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
        )

    if used_cookie and request.method.upper() in MUTATING_METHODS:
        _verify_csrf(request)

    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    user = db.scalar(select(User).where(User.user_id == user_id, User.is_active.is_(True)))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user account not found or inactive.",
        )
    return user


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated user if valid JWT is present, else None (never throws 401)."""
    token, _ = _extract_token(request)
    if not token:
        return None
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (HTTPException, KeyError, TypeError, ValueError):
        return None
    return db.scalar(select(User).where(User.user_id == user_id, User.is_active.is_(True)))
