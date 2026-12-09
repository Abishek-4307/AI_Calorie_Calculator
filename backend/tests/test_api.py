"""Phase 4 integration tests covering JWT auth, Argon2, CSRF, profile completion, and data isolation."""

from datetime import timedelta
import io
from pathlib import Path
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.config import COOKIE_NAME, CSRF_COOKIE_NAME, MAX_UPLOAD_SIZE_BYTES, UPLOAD_DIR
from app.database import get_db
from app.main import app
from app.models.user import User
from app.services.security import create_access_token


@pytest.fixture()
def test_client(tmp_path: Path):
    db_file = tmp_path / "test_phase4.db"
    test_url = f"sqlite:///{db_file.as_posix()}"

    alembic_cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(test_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()
    engine.dispose()


def _register_and_login(client: TestClient, full_name: str, email: str, password: str = "StrongPass1"):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
    )
    assert reg.status_code == 201, reg.text
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    data = login.json()
    return data["user"], {"Authorization": f"Bearer {data['access_token']}"}, data["csrf_token"]


def test_registration_validation_and_argon2_hashing(test_client):
    client, SessionLocal = test_client

    # Invalid email
    bad_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "invalid-email",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    assert bad_email.status_code == 422

    # Weak password
    weak_pwd = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "weak@example.com",
            "password": "weak",
            "confirm_password": "weak",
        },
    )
    assert weak_pwd.status_code == 422

    # Mismatched confirm password
    mismatch = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "mismatch@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass2",
        },
    )
    assert mismatch.status_code == 422

    # Valid registration
    ok = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Verma",
            "email": "priya@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    assert ok.status_code == 201
    body = ok.json()
    assert body["email"] == "priya@example.com"
    assert "password" not in body
    assert "password_hash" not in body

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Verma",
            "email": "priya@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    assert dup.status_code == 409

    # Verify Argon2 hash stored in DB
    with SessionLocal() as db:
        stored = db.query(User).filter(User.email == "priya@example.com").one()
        assert stored.password_hash.startswith("$argon2")


def test_login_jwt_expiry_protected_routes_and_logout(test_client):
    client, _ = test_client
    user, auth_headers, _ = _register_and_login(client, "Ananya Roy", "ananya@example.com")

    # Wrong password -> 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "ananya@example.com", "password": "WrongPassword9"},
    )
    assert bad_login.status_code == 401

    # Protected route works with JWT Bearer
    me_res = client.get("/api/auth/me", headers=auth_headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "ananya@example.com"
    assert me_res.json()["profile_completed"] is False

    # Expired token -> 401
    expired_token = create_access_token(
        user_id=user["user_id"],
        email=user["email"],
        expires_delta=timedelta(seconds=-10),
    )
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"}).status_code
        == 401
    )

    # Invalid token -> 401
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code
        == 401
    )

    # Cookie-based auth works and logout clears cookies
    assert client.cookies.get(COOKIE_NAME) is not None
    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/dashboard").status_code == 401


def test_cookie_csrf_protection(test_client):
    client, _ = test_client
    _register_and_login(client, "CSRF User", "csrf@example.com")
    csrf_cookie = client.cookies.get(CSRF_COOKIE_NAME)
    assert csrf_cookie

    # Cookie-authenticated mutating request without X-CSRF-Token -> 403
    no_csrf = client.post("/api/weight", json={"weight": 72.5})
    assert no_csrf.status_code == 403

    # With matching X-CSRF-Token -> 201
    with_csrf = client.post(
        "/api/weight",
        json={"weight": 72.5},
        headers={"X-CSRF-Token": csrf_cookie},
    )
    assert with_csrf.status_code == 201


def test_profile_completion_mandatory_before_calorie_calculator(test_client):
    client, _ = test_client
    _, auth_headers, _ = _register_and_login(client, "Kiran Rao", "kiran@example.com")

    # Profile incomplete -> 404 on /api/profile/me and 403 on /api/calorie/calculate
    assert client.get("/api/profile/me", headers=auth_headers).status_code == 404
    calc_blocked = client.post(
        "/api/calorie/calculate",
        json={
            "age": 26,
            "gender": "Female",
            "height": 165,
            "weight": 64,
            "activity_level": "Moderately Active",
            "fitness_goal": "Lose Weight",
        },
        headers=auth_headers,
    )
    assert calc_blocked.status_code == 403

    # Cannot inject user_id into profile payload
    tampered = client.post(
        "/api/profile",
        json={
            "user_id": 999,
            "age": 26,
            "gender": "Female",
            "height": 165.0,
            "current_weight": 64.0,
            "target_weight": 59.0,
            "activity_level": "Lightly Active",
            "fitness_goal": "Lose Weight",
        },
        headers=auth_headers,
    )
    assert tampered.status_code == 422

    # Create profile cleanly
    profile_payload = {
        "name": "Kiran Rao",
        "age": 26,
        "gender": "Female",
        "height": 165.0,
        "current_weight": 64.0,
        "target_weight": 59.0,
        "activity_level": "Lightly Active",
        "fitness_goal": "Lose Weight",
    }
    created = client.post("/api/profile", json=profile_payload, headers=auth_headers)
    assert created.status_code == 201
    assert created.json()["profile"]["is_completed"] is True

    # Update profile
    profile_payload["current_weight"] = 63.0
    updated = client.put("/api/profile", json=profile_payload, headers=auth_headers)
    assert updated.status_code == 200
    assert updated.json()["profile"]["current_weight"] == 63.0

    # Now /api/auth/me shows profile_completed=True and calorie calculator succeeds
    assert client.get("/api/auth/me", headers=auth_headers).json()["profile_completed"] is True
    calc_ok = client.post(
        "/api/calorie/calculate",
        json={
            "age": 26,
            "gender": "Female",
            "height": 165,
            "weight": 63,
            "activity_level": "Lightly Active",
            "fitness_goal": "Lose Weight",
        },
        headers=auth_headers,
    )
    assert calc_ok.status_code == 200


def test_change_password_and_relogin(test_client):
    client, _ = test_client
    _, auth_headers, _ = _register_and_login(client, "Vikram Sen", "vikram@example.com", "OldPass123")

    # Wrong current password -> 400 generic error
    bad_change = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "WrongOld123",
            "new_password": "NewStrong99",
            "confirm_new_password": "NewStrong99",
        },
        headers=auth_headers,
    )
    assert bad_change.status_code == 400

    # Valid change password -> 200
    ok_change = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "OldPass123",
            "new_password": "NewStrong99",
            "confirm_new_password": "NewStrong99",
        },
        headers=auth_headers,
    )
    assert ok_change.status_code == 200

    # Old password rejected, new password succeeds
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "vikram@example.com", "password": "OldPass123"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "vikram@example.com", "password": "NewStrong99"},
        ).status_code
        == 200
    )


def test_user_data_isolation_across_diary_users_and_scanner(test_client):
    client, _ = test_client
    u1, h1, _ = _register_and_login(client, "User One", "u1@example.com")
    u2, h2, _ = _register_and_login(client, "User Two", "u2@example.com")

    # Cross-user access on /api/users/{id} blocked
    assert client.get(f"/api/users/{u1['user_id']}", headers=h2).status_code == 403

    # Seeded foods available; User 1 logs Idli
    foods = client.get("/api/foods/search?q=Idli").json()["foods"]
    idli = next(f for f in foods if f["food_name"] == "Idli")
    added = client.post(
        "/api/diary",
        json={"food_id": idli["food_id"], "meal_type": "Breakfast", "quantity": 2.0},
        headers=h1,
    )
    assert added.status_code == 201
    eid = added.json()["entry_id"]

    # User 2 cannot see, edit, or delete User 1's diary entry
    assert client.get("/api/diary", headers=h2).json()["count"] == 0
    assert client.put(f"/api/diary/{eid}", json={"quantity": 3.0}, headers=h2).status_code == 403
    assert client.delete(f"/api/diary/{eid}", headers=h2).status_code == 403

    # Unauthenticated scanner blocked (401); authenticated scanner works
    client.cookies.clear()
    valid_png = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    assert (
        client.post("/api/scanner/upload", files={"file": ("meal.png", valid_png, "image/png")}).status_code
        == 401
    )
    valid_png.seek(0)
    up_ok = client.post(
        "/api/scanner/upload",
        files={"file": ("meal.png", valid_png, "image/png")},
        headers=h1,
    )
    assert up_ok.status_code == 201
    (UPLOAD_DIR / up_ok.json()["filename"]).unlink(missing_ok=True)
