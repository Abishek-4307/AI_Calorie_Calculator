"""
Temporary Phase 3 user-scoping dependency using X-User-Id header.
Full JWT authentication will replace this in a later phase while preserving per-user ownership checks.
"""

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.services.seed import ensure_demo_user_and_defaults


def get_current_user(
    x_user_id: int | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    if x_user_id is None:
        return ensure_demo_user_and_defaults(db)

    user = db.scalar(select(User).where(User.user_id == x_user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active user session not found.",
        )
    return user

