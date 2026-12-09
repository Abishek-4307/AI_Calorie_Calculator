"""FastAPI application entry point for AI Calorie Tracker Backend (Phase 12 Production Ready)."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.config import APP_ENV, APP_NAME, CORS_ORIGINS
from app.database import SessionLocal, check_db_connection
from app.routes import (
    analytics,
    auth,
    calorie,
    dashboard,
    diary,
    food,
    nutrition,
    profile,
    scanner,
    user,
    weight,
)
from app.services.food_recognition_service import food_recognition_service
from app.services.seed import seed_foods

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("nutripulse.api")


class RootResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    environment: str
    backend: str
    database: str
    ai_model_loaded: bool


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize ML model assets and idempotently seed foods on application startup."""
    logger.info("Starting %s in %s mode...", APP_NAME, APP_ENV)
    food_recognition_service.initialize()
    try:
        with SessionLocal() as db:
            inserted = seed_foods(db)
            if inserted:
                logger.info("Seeded %d food database items.", inserted)
    except SQLAlchemyError as exc:
        logger.warning("Startup seed skipped (tables may not be migrated yet): %s", exc)
    yield
    logger.info("Shutting down %s cleanly.", APP_NAME)


app = FastAPI(
    title=APP_NAME,
    description=(
        "Production REST API for NutriPulse — AI-Powered Calorie Deficit, "
        "Maintenance, Nutrition & Food Recognition Platform."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal server error occurred."},
    )


@app.get(
    "/",
    response_model=RootResponse,
    tags=["Health"],
    summary="API root endpoint",
    description="Confirms that the AI Calorie Tracker FastAPI backend is running.",
)
def read_root():
    return RootResponse(message="AI Calorie Tracker Backend is Running")


@app.get(
    "/api/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health & database check endpoint",
    description="Returns service health status, PostgreSQL connectivity, and AI model status.",
)
def health_check():
    db_ok, _ = check_db_connection()
    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        environment=APP_ENV,
        backend="FastAPI",
        database="connected" if db_ok else "disconnected",
        ai_model_loaded=food_recognition_service.predictor.is_loaded,
    )


app.include_router(auth.router)
app.include_router(user.router)
app.include_router(profile.router)
app.include_router(dashboard.router)
app.include_router(analytics.router)
app.include_router(food.router)
app.include_router(diary.router)
app.include_router(weight.router)
app.include_router(nutrition.router)
app.include_router(calorie.router)
app.include_router(scanner.router)
