"""Backend configuration loaded from environment variables (development & production)."""

import os
from pathlib import Path
from urllib.parse import quote
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def normalize_database_url(raw_url: str) -> str:
    """
    Normalize DATABASE_URL for SQLAlchemy + psycopg[binary]:
    - Converts Render's `postgres://` or `postgresql://` scheme to `postgresql+psycopg://`.
    - Safely percent-encodes unencoded special characters (e.g. '@') in DB password.
    """
    if "://" not in raw_url:
        return raw_url

    scheme, rest = raw_url.split("://", 1)
    if scheme in ("postgres", "postgresql"):
        scheme = "postgresql+psycopg"

    if "@" not in rest:
        return f"{scheme}://{rest}"

    if "/" in rest:
        authority, db_path = rest.split("/", 1)
        path_part = f"/{db_path}"
    else:
        authority, path_part = rest, ""

    if "@" not in authority:
        return f"{scheme}://{rest}"
    userinfo, hostport = authority.rsplit("@", 1)
    if ":" not in userinfo:
        return f"{scheme}://{authority}{path_part}"
    username, password = userinfo.split(":", 1)
    if any(ch in password for ch in "@:/?#[]!$&'()*+,;="):
        password = quote(password, safe="")
    return f"{scheme}://{username}:{password}@{hostport}{path_part}"


def get_cors_origins() -> list[str]:
    """
    Build explicit allowed CORS origins (never '*' when allow_credentials=True).
    Combines CORS_ORIGINS and optional FRONTEND_URL.
    """
    raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    origins = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
    if frontend_url and frontend_url != "*" and frontend_url not in origins:
        origins.append(frontend_url)
    return origins or ["http://localhost:5173"]


APP_NAME = os.getenv("APP_NAME", "AI Calorie Tracker Backend")
APP_ENV = (os.getenv("ENVIRONMENT") or os.getenv("APP_ENV") or "development").strip().lower()
IS_PRODUCTION = APP_ENV == "production"
CORS_ORIGINS = get_cors_origins()

_raw_database_url = os.getenv("DATABASE_URL")
if not _raw_database_url:
    raise RuntimeError(
        "DATABASE_URL is not configured. Set it in backend/.env or cloud environment variables."
    )
DATABASE_URL = normalize_database_url(_raw_database_url)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or os.getenv("SECRET_KEY")
if not JWT_SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET_KEY / SECRET_KEY is not configured. Set a strong secret in environment variables."
    )
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    or os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES")
    or "60"
)

COOKIE_NAME = os.getenv("COOKIE_NAME", "access_token")
CSRF_COOKIE_NAME = os.getenv("CSRF_COOKIE_NAME", "csrf_token")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true" if IS_PRODUCTION else "false").strip().lower() == "true"
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "none" if IS_PRODUCTION else "lax").strip().lower()

_upload_dir_raw = os.getenv("UPLOAD_DIR", "uploads")
UPLOAD_DIR = (
    Path(_upload_dir_raw)
    if Path(_upload_dir_raw).is_absolute()
    else BASE_DIR / _upload_dir_raw
)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MIN_IMAGE_DIMENSION = int(os.getenv("MIN_IMAGE_DIMENSION", "32"))
MAX_IMAGE_DIMENSION = int(os.getenv("MAX_IMAGE_DIMENSION", "8000"))
SCANNER_CONFIDENCE_THRESHOLD = float(os.getenv("SCANNER_CONFIDENCE_THRESHOLD", "0.60"))
