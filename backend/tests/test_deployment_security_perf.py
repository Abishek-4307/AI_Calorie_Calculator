"""
Phase 12 Production Configuration, Security & Performance Tests:
- Render postgres:// and postgresql:// URL normalization & special password character escaping
- CORS explicit-origin enforcement (no '*' wildcard with credentials, FRONTEND_URL support)
- SQL injection resistance via SQLAlchemy ORM parameterization
- Production error sanitization (no stack trace / credential exposure)
- Local endpoint latency benchmarks across health, food search, dashboard summary, meals, weekly analytics
"""

from pathlib import Path
import time

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.config import BASE_DIR, get_cors_origins, normalize_database_url
from app.database import get_db
from app.main import app


@pytest.fixture()
def phase12_client(tmp_path: Path):
    db_file = tmp_path / "test_phase12.db"
    test_url = f"sqlite:///{db_file.as_posix()}"

    alembic_cfg = Config(str(BASE_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(test_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_fks(dbapi_conn, _conn_record):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_render_database_url_normalization_and_cors_config(monkeypatch):
    # Render legacy postgres:// and postgresql:// -> postgresql+psycopg:// + '@' password escaping
    assert (
        normalize_database_url("postgres://user:p@ss#1@dpg-123.render.com/calorie_tracker_db")
        == "postgresql+psycopg://user:p%40ss%231@dpg-123.render.com/calorie_tracker_db"
    )
    assert (
        normalize_database_url("postgresql://user:plainpass@db.internal:5432/calorie_tracker_db")
        == "postgresql+psycopg://user:plainpass@db.internal:5432/calorie_tracker_db"
    )

    # Wildcard '*' filtered out; FRONTEND_URL included explicitly
    monkeypatch.setenv("CORS_ORIGINS", "*, https://nutripulse.vercel.app/")
    monkeypatch.setenv("FRONTEND_URL", "https://custom-preview.vercel.app/")
    origins = get_cors_origins()
    assert "*" not in origins
    assert "https://nutripulse.vercel.app" in origins
    assert "https://custom-preview.vercel.app" in origins


def test_security_sqli_cors_sanitized_errors_and_latency_benchmarks(phase12_client):
    client = phase12_client

    # Register & sign in user
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Prod Security User",
            "email": "prodsec@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    login = client.post(
        "/api/auth/login",
        json={"email": "prodsec@example.com", "password": "StrongPass1"},
    ).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    client.cookies.clear()

    # 1. SQL injection attempt in search query returns safe 0-match without error or leakage
    sqli_res = client.get("/api/foods/search?q=' OR 1=1; DROP TABLE users; --")
    assert sqli_res.status_code == 200
    assert sqli_res.json()["count"] == 0
    # Confirm food table still intact
    assert client.get("/api/foods/search?q=Idli").json()["count"] >= 1

    # 2. CORS check: allowed origin passes, untrusted origin does not get echoed
    ok_cors = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert ok_cors.headers.get("access-control-allow-origin") == "http://localhost:5173"

    bad_cors = client.options(
        "/api/health",
        headers={
            "Origin": "https://evil-untrusted-site.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert bad_cors.headers.get("access-control-allow-origin") != "https://evil-untrusted-site.example"

    # 3. Ensure 401/404 responses do not leak stack traces or DB credentials
    unauth = client.get("/api/dashboard/summary")
    assert unauth.status_code == 401
    assert "Traceback" not in unauth.text
    assert "psycopg" not in unauth.text

    # 4. Measure local API latency across core DB-backed endpoints
    health_res = client.get("/api/health")
    assert health_res.status_code == 200

    endpoints = [
        ("food_search", "/api/foods/search?q=Idli", {}),
        ("dashboard_summary", "/api/dashboard/summary", headers),
        ("dashboard_meals", "/api/dashboard/meals", headers),
        ("weekly_analytics", "/api/analytics/weekly", headers),
    ]
    timings_ms: dict[str, float] = {}
    for label, url, req_headers in endpoints:
        t0 = time.perf_counter()
        res = client.get(url, headers=req_headers)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert res.status_code == 200
        timings_ms[label] = round(elapsed_ms, 2)
        assert elapsed_ms < 2000.0, f"{label} latency too high: {elapsed_ms:.1f} ms"

