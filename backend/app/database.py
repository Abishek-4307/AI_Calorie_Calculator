"""SQLAlchemy database engine, session management, and get_db dependency."""

import logging
from collections.abc import Generator
from fastapi import HTTPException, status
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Declarative base class for all SQLAlchemy ORM models."""


def _build_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(
        url,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


engine = _build_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional SQLAlchemy database session per request."""
    db = SessionLocal()
    try:
        yield db
    except OperationalError as exc:
        db.rollback()
        logger.error("PostgreSQL connection error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed. Verify PostgreSQL is running and backend/.env DATABASE_URL is valid.",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("Database session error: %s", exc)
        raise
    finally:
        db.close()


def check_db_connection() -> tuple[bool, str]:
    """Check whether the database responds to a lightweight SELECT 1 query."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed: %s", exc)
        return False, str(exc)

