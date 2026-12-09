"""FastAPI application entry point for AI Calorie Tracker Backend (Phase 4 JWT Auth & PostgreSQL)."""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import APP_NAME, CORS_ORIGINS
from app.database import check_db_connection
from app.routes import auth, calorie, dashboard, diary, food, nutrition, profile, scanner, user, weight


class RootResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    backend: str
    database: str


app = FastAPI(
    title=APP_NAME,
    description=(
        "Phase 4 REST API for NutriPulse — AI-Powered Calorie Deficit, "
        "Maintenance, and Nutrition Tracker with JWT Authentication & PostgreSQL."
    ),
    version="0.4.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, _exc: Exception):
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
    description="Returns service health status and verifies PostgreSQL database connectivity.",
)
def health_check():
    db_ok, _ = check_db_connection()
    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        backend="FastAPI",
        database="connected" if db_ok else "disconnected",
    )


app.include_router(auth.router)
app.include_router(user.router)
app.include_router(profile.router)
app.include_router(dashboard.router)
app.include_router(food.router)
app.include_router(diary.router)
app.include_router(weight.router)
app.include_router(nutrition.router)
app.include_router(calorie.router)
app.include_router(scanner.router)
