"""Comprehensive endpoint tests using FastAPI TestClient."""

import io
from fastapi.testclient import TestClient

from app.main import app
from app.config import MAX_UPLOAD_SIZE_BYTES, UPLOAD_DIR

client = TestClient(app)


def test_root_and_health():
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json() == {"message": "AI Calorie Tracker Backend is Running"}

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"status": "healthy", "backend": "FastAPI"}


def test_user_registration_duplicate_and_login():
    payload = {
        "full_name": "Priya Verma",
        "email": "priya.verma@example.com",
        "password": "securepassword123",
    }
    reg_res = client.post("/api/users/register", json=payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["user"]["email"] == "priya.verma@example.com"
    assert "password" not in reg_data["user"]
    assert "password_hash" not in reg_data["user"]

    # Duplicate email returns 409
    dup_res = client.post("/api/users/register", json=payload)
    assert dup_res.status_code == 409

    # Valid login returns 200
    login_res = client.post(
        "/api/users/login",
        json={"email": "priya.verma@example.com", "password": "securepassword123"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["full_name"] == "Priya Verma"

    # Invalid password returns 401
    bad_login = client.post(
        "/api/users/login",
        json={"email": "priya.verma@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401


def test_user_validation_errors():
    invalid_res = client.post(
        "/api/users/register",
        json={"full_name": "A", "email": "not-an-email", "password": "123"},
    )
    assert invalid_res.status_code == 422


def test_profile_get_post_put():
    get_res = client.get("/api/profile")
    assert get_res.status_code == 200
    assert "name" in get_res.json()

    updated = {
        "name": "Aarav Sharma",
        "age": 29,
        "gender": "Male",
        "height": 177.0,
        "current_weight": 77.5,
        "target_weight": 72.0,
        "activity_level": "Very Active",
        "fitness_goal": "Lose Weight",
    }
    put_res = client.put("/api/profile", json=updated)
    assert put_res.status_code == 200
    assert put_res.json()["profile"]["age"] == 29

    post_res = client.post("/api/profile", json=updated)
    assert post_res.status_code == 201
    assert post_res.json()["profile"]["activity_level"] == "Very Active"


def test_dashboard_and_nutrition():
    dash_res = client.get("/api/dashboard")
    assert dash_res.status_code == 200
    dash_data = dash_res.json()
    for field in [
        "daily_calorie_target",
        "calories_consumed",
        "remaining_calories",
        "protein_consumed",
        "protein_target",
        "carbohydrates_consumed",
        "carbohydrate_target",
        "fat_consumed",
        "fat_target",
    ]:
        assert field in dash_data

    nut_res = client.get("/api/nutrition/daily")
    assert nut_res.status_code == 200
    nut_data = nut_res.json()
    for field in ["calories", "protein", "carbohydrates", "fat", "fiber", "water"]:
        assert field in nut_data


def test_food_endpoints():
    list_res = client.get("/api/foods")
    assert list_res.status_code == 200
    assert list_res.json()["count"] >= 1

    single_res = client.get("/api/foods/food-1")
    assert single_res.status_code == 200
    assert single_res.json()["id"] == "food-1"

    missing_res = client.get("/api/foods/nonexistent-id")
    assert missing_res.status_code == 404

    new_food = {
        "name": "Moong Dal Chilla",
        "category": "Indian Food",
        "serving_size": "2 chillas",
        "calories": 240,
        "protein": 14,
        "carbohydrates": 32,
        "fat": 5.5,
        "fiber": 6,
    }
    create_res = client.post("/api/foods", json=new_food)
    assert create_res.status_code == 201
    created_id = create_res.json()["id"]
    assert client.get(f"/api/foods/{created_id}").status_code == 200


def test_calorie_calculate():
    res = client.post(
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
    assert res.status_code == 200
    data = res.json()
    assert data["is_sample"] is True
    assert "Phase 5" in data["note"]


def test_scanner_upload_and_analyze():
    # Reject unsupported format
    bad_file = io.BytesIO(b"hello text")
    bad_res = client.post(
        "/api/scanner/upload",
        files={"file": ("notes.txt", bad_file, "text/plain")},
    )
    assert bad_res.status_code == 400

    # Reject oversized image
    oversized = io.BytesIO(b"\xff\xd8\xff" + b"0" * (MAX_UPLOAD_SIZE_BYTES + 10))
    big_res = client.post(
        "/api/scanner/upload",
        files={"file": ("huge.jpg", oversized, "image/jpeg")},
    )
    assert big_res.status_code == 413

    # Accept valid PNG image
    valid_png = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
    ok_res = client.post(
        "/api/scanner/upload",
        files={"file": ("lunch.png", valid_png, "image/png")},
    )
    assert ok_res.status_code == 201
    uploaded_name = ok_res.json()["filename"]
    uploaded_path = UPLOAD_DIR / uploaded_name
    assert uploaded_path.exists()

    # Clean up test uploaded file
    uploaded_path.unlink(missing_ok=True)

    # Analyze endpoint returns Phase 8 placeholder
    analyze_res = client.post("/api/scanner/analyze", json={"filename": uploaded_name})
    assert analyze_res.status_code == 200
    analyze_data = analyze_res.json()
    assert analyze_data["ai_implemented"] is False
    assert "Phase 8" in analyze_data["message"]

