"""Phase 3 integration tests covering Alembic schema, CRUD persistence, and cross-user isolation."""

import io
from pathlib import Path
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.config import MAX_UPLOAD_SIZE_BYTES, UPLOAD_DIR
from app.database import get_db
from app.main import app


@pytest.fixture()
def test_client(tmp_path: Path):
    db_file = tmp_path / "test_phase3.db"
    test_url = f"sqlite:///{db_file.as_posix()}"

    # Run Alembic initial migration against clean test DB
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


def test_root_endpoint(test_client):
    client, _ = test_client
    res = client.get("/")
    assert res.status_code == 200
    assert res.json() == {"message": "AI Calorie Tracker Backend is Running"}


def test_user_registration_duplicate_login_and_isolation(test_client):
    client, _ = test_client

    reg_payload = {
        "full_name": "Priya Verma",
        "email": "priya@example.com",
        "password": "securepassword123",
    }
    reg_res = client.post("/api/users/register", json=reg_payload)
    assert reg_res.status_code == 201
    user_1 = reg_res.json()["user"]
    assert user_1["email"] == "priya@example.com"
    assert "password" not in user_1
    assert "password_hash" not in user_1

    # Duplicate email returns 409
    assert client.post("/api/users/register", json=reg_payload).status_code == 409

    # Valid login
    login_res = client.post(
        "/api/users/login",
        json={"email": "priya@example.com", "password": "securepassword123"},
    )
    assert login_res.status_code == 200

    # Wrong password returns 401
    assert (
        client.post(
            "/api/users/login",
            json={"email": "priya@example.com", "password": "wrongpassword"},
        ).status_code
        == 401
    )

    # Register second user and verify cross-user isolation
    user_2_res = client.post(
        "/api/users/register",
        json={"full_name": "Rohan Das", "email": "rohan@example.com", "password": "password123"},
    )
    user_2_id = user_2_res.json()["user"]["user_id"]

    # User 2 cannot fetch or update User 1's record
    assert (
        client.get(f"/api/users/{user_1['user_id']}", headers={"X-User-Id": str(user_2_id)}).status_code
        == 403
    )
    assert (
        client.put(
            f"/api/users/{user_1['user_id']}",
            json={"full_name": "Hacked"},
            headers={"X-User-Id": str(user_2_id)},
        ).status_code
        == 403
    )

    # User 1 can retrieve and update their own record
    upd_res = client.put(
        f"/api/users/{user_1['user_id']}",
        json={"full_name": "Priya Verma-Updated"},
        headers={"X-User-Id": str(user_1["user_id"])},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["full_name"] == "Priya Verma-Updated"


def test_profile_create_retrieve_and_update(test_client):
    client, _ = test_client
    reg_res = client.post(
        "/api/users/register",
        json={"full_name": "Kiran Rao", "email": "kiran@example.com", "password": "password123"},
    )
    uid = str(reg_res.json()["user"]["user_id"])

    # Profile doesn't exist yet -> 404
    assert client.get("/api/profile", headers={"X-User-Id": uid}).status_code == 404

    payload = {
        "name": "Kiran Rao",
        "age": 26,
        "gender": "Female",
        "height": 165.0,
        "current_weight": 64.0,
        "target_weight": 59.0,
        "activity_level": "Lightly Active",
        "fitness_goal": "Lose Weight",
    }
    create_res = client.post("/api/profile", json=payload, headers={"X-User-Id": uid})
    assert create_res.status_code == 201
    assert create_res.json()["profile"]["age"] == 26

    # Duplicate POST -> 409
    assert client.post("/api/profile", json=payload, headers={"X-User-Id": uid}).status_code == 409

    # Update via PUT
    payload["current_weight"] = 63.2
    payload["activity_level"] = "Moderately Active"
    put_res = client.put("/api/profile", json=payload, headers={"X-User-Id": uid})
    assert put_res.status_code == 200
    assert put_res.json()["profile"]["current_weight"] == 63.2

    # Retrieve persisted profile
    get_res = client.get("/api/profile", headers={"X-User-Id": uid})
    assert get_res.status_code == 200
    assert get_res.json()["activity_level"] == "Moderately Active"


def test_foods_crud_search_and_duplicate_guard(test_client):
    client, _ = test_client

    # Initial GET auto-seeds the 17 sample Indian & global foods
    list_res = client.get("/api/foods")
    assert list_res.status_code == 200
    assert list_res.json()["count"] >= 14
    names = {f["food_name"] for f in list_res.json()["foods"]}
    for required in ["Idli", "Dosa", "Rice", "Chapati", "Boiled Egg", "Paneer", "Biryani"]:
        assert required in names

    # Search filter
    search_res = client.get("/api/foods?search=Paneer")
    assert search_res.status_code == 200
    assert any(f["food_name"] == "Paneer" for f in search_res.json()["foods"])

    # Create new food
    new_food = {
        "food_name": "Moong Dal Chilla",
        "category": "Indian Food",
        "serving_size": "2 chillas (120g)",
        "calories": 240.0,
        "protein": 14.0,
        "carbohydrates": 32.0,
        "fat": 5.5,
        "fiber": 6.0,
    }
    create_res = client.post("/api/foods", json=new_food)
    assert create_res.status_code == 201
    fid = create_res.json()["food_id"]

    # Duplicate food name blocked (409)
    assert client.post("/api/foods", json=new_food).status_code == 409

    # Update food
    upd_res = client.put(f"/api/foods/{fid}", json={"calories": 250.0})
    assert upd_res.status_code == 200
    assert upd_res.json()["calories"] == 250.0

    # Delete food
    del_res = client.delete(f"/api/foods/{fid}")
    assert del_res.status_code == 200
    assert client.get(f"/api/foods/{fid}").status_code == 404


def test_food_diary_crud_calculation_and_isolation(test_client):
    client, _ = test_client
    u1 = client.post(
        "/api/users/register",
        json={"full_name": "User One", "email": "u1@example.com", "password": "password123"},
    ).json()["user"]["user_id"]
    u2 = client.post(
        "/api/users/register",
        json={"full_name": "User Two", "email": "u2@example.com", "password": "password123"},
    ).json()["user"]["user_id"]

    foods = client.get("/api/foods").json()["foods"]
    idli = next(f for f in foods if f["food_name"] == "Idli")

    # Add 2 servings of Idli for User 1
    add_res = client.post(
        "/api/diary",
        json={"food_id": idli["food_id"], "meal_type": "Breakfast", "quantity": 2.0},
        headers={"X-User-Id": str(u1)},
    )
    assert add_res.status_code == 201
    entry = add_res.json()
    assert entry["total_calories"] == round(idli["calories"] * 2.0, 2)

    # Dashboard & Nutrition endpoints reflect DB totals
    dash_res = client.get("/api/dashboard", headers={"X-User-Id": str(u1)})
    assert dash_res.status_code == 200
    assert dash_res.json()["calories_consumed"] == round(idli["calories"] * 2.0)

    # User 2 cannot modify or delete User 1's diary entry
    assert (
        client.put(
            f"/api/diary/{entry['entry_id']}",
            json={"quantity": 3.0},
            headers={"X-User-Id": str(u2)},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/diary/{entry['entry_id']}",
            headers={"X-User-Id": str(u2)},
        ).status_code
        == 403
    )

    # User 1 updates quantity to 1.5 -> calories recalculate
    upd_res = client.put(
        f"/api/diary/{entry['entry_id']}",
        json={"quantity": 1.5, "meal_type": "Evening Snacks"},
        headers={"X-User-Id": str(u1)},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["total_calories"] == round(idli["calories"] * 1.5, 2)
    assert upd_res.json()["meal_type"] == "Evening Snacks"

    # User 1 deletes entry
    assert client.delete(f"/api/diary/{entry['entry_id']}", headers={"X-User-Id": str(u1)}).status_code == 200
    assert client.get("/api/diary", headers={"X-User-Id": str(u1)}).json()["count"] == 0


def test_weight_history_and_persistence(test_client):
    client, SessionLocal = test_client
    u1 = client.post(
        "/api/users/register",
        json={"full_name": "Weight User", "email": "w@example.com", "password": "password123"},
    ).json()["user"]["user_id"]

    res1 = client.post("/api/weight", json={"weight": 78.2}, headers={"X-User-Id": str(u1)})
    assert res1.status_code == 201
    res2 = client.post("/api/weight", json={"weight": 77.6}, headers={"X-User-Id": str(u1)})
    assert res2.status_code == 201

    hist = client.get("/api/weight", headers={"X-User-Id": str(u1)})
    assert hist.status_code == 200
    assert hist.json()["count"] == 2
    assert hist.json()["records"][1]["weight"] == 77.6

    # Verify persistence directly in fresh DB session
    from app.models.weight_history import WeightHistory

    with SessionLocal() as db:
        rows = db.query(WeightHistory).filter(WeightHistory.user_id == u1).all()
        assert len(rows) == 2


def test_scanner_and_calorie_endpoints(test_client):
    client, _ = test_client

    calc_res = client.post(
        "/api/calorie/calculate",
        json={
            "age": 28,
            "gender": "Male",
            "height": 176,
            "weight": 78,
            "activity_level": "Moderately Active",
            "fitness_goal": "Lose Weight",
        },
    )
    assert calc_res.status_code == 200
    assert "Phase 5" in calc_res.json()["note"]

    oversized = io.BytesIO(b"\xff\xd8\xff" + b"0" * (MAX_UPLOAD_SIZE_BYTES + 10))
    assert (
        client.post(
            "/api/scanner/upload",
            files={"file": ("big.jpg", oversized, "image/jpeg")},
        ).status_code
        == 413
    )

    valid_png = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    ok_res = client.post(
        "/api/scanner/upload",
        files={"file": ("meal.png", valid_png, "image/png")},
    )
    assert ok_res.status_code == 201
    uploaded_name = ok_res.json()["filename"]
    (UPLOAD_DIR / uploaded_name).unlink(missing_ok=True)

    analyze_res = client.post("/api/scanner/analyze", json={"filename": uploaded_name})
    assert analyze_res.status_code == 200
    assert analyze_res.json()["ai_implemented"] is False
