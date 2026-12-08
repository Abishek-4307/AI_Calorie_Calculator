"""Backend configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def get_cors_origins() -> list[str]:
    raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


APP_NAME = os.getenv("APP_NAME", "AI Calorie Tracker Backend")
APP_ENV = os.getenv("APP_ENV", "development")
CORS_ORIGINS = get_cors_origins()

_upload_dir_raw = os.getenv("UPLOAD_DIR", "uploads")
UPLOAD_DIR = (
    Path(_upload_dir_raw)
    if Path(_upload_dir_raw).is_absolute()
    else BASE_DIR / _upload_dir_raw
)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png"}

