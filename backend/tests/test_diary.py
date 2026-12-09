"""
Phase 10 Food Diary & Daily Calorie Tracking integration tests:
- Manual add, AI scanner add, custom source tracking, duplicate-allowed intentional multi-logs
- All 4 meals (Breakfast, Lunch, Snacks/Evening Snacks, Dinner)
- Quantity (grams) editing, meal category changes, entry deletion, date changes, future date guard
- Daily calorie + macro + fiber summary vs Phase 5 & 6 targets (remaining & excess calories)
- Snapshot immutability when catalog food nutrients later change
- Dynamic summary recalculation when user calorie/macro target updates
- Paginated diary history, user isolation, and DB persistence
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.config import BASE_DIR
from app.database import get_db
from app.main import app
from app.models.food import Food
from app.models.food_diary import FoodDiary


@pytest.fixture()
def phase10_client(tmp_path: Path):
    db_file = tmp_path / "test_phase10.db"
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
        yield client, test_url, TestingSessionLocal
    app.dependency_overrides.clear()
    engine.dispose()


def _register_login_and_complete_profile(
    client: TestClient, name: str, email: str, goal: str = "Lose Weight"
) -> dict[str, str]:
    client.post(
        "/api/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass1"},
    ).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    client.cookies.clear()

    client.post(
        "/api/profile",
        json={
            "age": 28,
            "gender": "Male",
            "height": 175.0,
            "current_weight": 75.0,
            "target_weight": 70.0,
            "activity_level": "Moderately Active",
            "fitness_goal": goal,
        },
        headers=headers,
    )
    return headers


def test_phase10_diary_crud_meals_dates_summary_and_snapshots(phase10_client):
    client, test_url, SessionLocal = phase10_client

    h1 = _register_login_and_complete_profile(client, "Diary User One", "diary1@example.com")
    h2 = _register_login_and_complete_profile(client, "Diary User Two", "diary2@example.com")

    # Configure Phase 6 NutritionGoal for User 1 so targets come from Phase 5 & Phase 6
    nut_res = client.post(
        "/api/nutrition/calculate",
        json={"plan_type": "High Protein"},
        headers=h1,
    )
    assert nut_res.status_code == 200

    foods = client.get("/api/foods?page=1&page_size=200", headers=h1).json()["foods"]
    by_name = {f["food_name"]: f for f in foods}
    idli = by_name["Idli"]
    white_rice = by_name["White Rice"]
    chicken = by_name["Grilled Chicken"]
    banana = by_name["Banana"]

    today_str = datetime.now(timezone.utc).date().isoformat()
    yesterday_str = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    tomorrow_str = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()

    # Future date rejected (422 on POST, 400 on GET)
    future_post = client.post(
        "/api/diary",
        json={
            "food_id": idli["food_id"],
            "meal_type": "Breakfast",
            "quantity_grams": 120,
            "consumed_at": tomorrow_str,
        },
        headers=h1,
    )
    assert future_post.status_code == 422
    assert client.get(f"/api/diary?date={tomorrow_str}", headers=h1).status_code == 400

    # 1. Add multiple foods to Breakfast (manual search + intentional duplicate Idli)
    e1 = client.post(
        "/api/diary",
        json={
            "food_id": idli["food_id"],
            "meal_type": "Breakfast",
            "quantity_grams": 120.0,
            "source": "manual_search",
        },
        headers=h1,
    )
    assert e1.status_code == 201
    assert e1.json()["source"] == "manual_search"
    assert e1.json()["quantity_grams"] == 120.0

    e2 = client.post(
        "/api/diary",
        json={
            "food_id": idli["food_id"],
            "meal_type": "Breakfast",
            "quantity_grams": 60.0,
            "source": "manual_search",
        },
        headers=h1,
    )
    assert e2.status_code == 201

    # 2. Add White Rice to Lunch via AI Food Scanner source
    e3 = client.post(
        "/api/diary",
        json={
            "food_id": white_rice["food_id"],
            "meal_type": "Lunch",
            "quantity_grams": 200.0,
            "source": "ai_food_scanner",
        },
        headers=h1,
    )
    assert e3.status_code == 201
    assert e3.json()["source"] == "ai_food_scanner"

    # 3. Add Banana using "Snacks" alias -> normalized to "Evening Snacks"
    e4 = client.post(
        "/api/diary",
        json={
            "food_id": banana["food_id"],
            "meal_type": "Snacks",
            "quantity_grams": 118.0,
            "source": "manual_search",
        },
        headers=h1,
    )
    assert e4.status_code == 201
    assert e4.json()["meal_type"] == "Evening Snacks"

    # 4. Add Grilled Chicken to Dinner
    e5 = client.post(
        "/api/diary",
        json={
            "food_id": chicken["food_id"],
            "meal_type": "Dinner",
            "quantity_grams": 150.0,
            "source": "manual_search",
        },
        headers=h1,
    )
    assert e5.status_code == 201

    # 5. Add historical entry for yesterday
    e_yest = client.post(
        "/api/diary",
        json={
            "food_id": white_rice["food_id"],
            "meal_type": "Lunch",
            "quantity_grams": 150.0,
            "consumed_at": yesterday_str,
        },
        headers=h1,
    )
    assert e_yest.status_code == 201

    # 6. Edit quantity_grams & meal_type on Lunch White Rice (200 g -> 250 g, Dinner -> verify scaling)
    lunch_id = e3.json()["entry_id"]
    upd = client.put(
        f"/api/diary/{lunch_id}",
        json={"quantity_grams": 250.0, "meal_type": "Lunch"},
        headers=h1,
    )
    assert upd.status_code == 200
    assert upd.json()["quantity_grams"] == 250.0
    assert upd.json()["total_calories"] == round(white_rice["calories_per_100g"] * 2.5, 2)

    # Change meal_type of e2 from Breakfast -> Dinner, then delete e2
    e2_id = e2.json()["entry_id"]
    move_res = client.put(f"/api/diary/{e2_id}", json={"meal_type": "Dinner"}, headers=h1)
    assert move_res.status_code == 200
    assert move_res.json()["meal_type"] == "Dinner"
    assert client.delete(f"/api/diary/{e2_id}", headers=h1).status_code == 200

    # 7. Verify grouped GET /api/diary?date=today vs yesterday
    today_diary = client.get(f"/api/diary?date={today_str}", headers=h1).json()
    assert today_diary["count"] == 4
    assert today_diary["meals"]["Breakfast"]["count"] == 1
    assert today_diary["meals"]["Lunch"]["count"] == 1
    assert today_diary["meals"]["Evening Snacks"]["count"] == 1
    assert today_diary["meals"]["Dinner"]["count"] == 1

    yest_diary = client.get(f"/api/diary?date={yesterday_str}", headers=h1).json()
    assert yest_diary["count"] == 1

    # 8. Verify daily summary + Phase 5/6 targets
    summary1 = client.get(f"/api/diary/summary?date={today_str}", headers=h1).json()
    expected_cals = round(today_diary["total_calories"], 1)
    assert summary1["calories_consumed"] == expected_cals
    assert summary1["remaining_calories"] == max(0.0, round(summary1["daily_calorie_target"] - expected_cals, 1))
    assert summary1["protein"]["consumed"] == round(today_diary["total_protein"], 1)
    assert summary1["fiber"]["consumed"] == round(today_diary["total_fiber"], 1)
    assert len(summary1["meal_totals"]) == 4

    # 9. Verify historical snapshot immutability when foods catalog changes later
    logged_cal_before = e1.json()["total_calories"]
    with SessionLocal() as db:
        db_idli = db.get(Food, idli["food_id"])
        db_idli.calories_per_100g = 999.0
        db.commit()

    refetched_today = client.get(f"/api/diary?date={today_str}", headers=h1).json()
    breakfast_entry = refetched_today["meals"]["Breakfast"]["entries"][0]
    assert breakfast_entry["total_calories"] == logged_cal_before

    # 10. Changing Phase 5 goal updates summary target dynamically without modifying historical consumed totals
    client.put(
        "/api/profile",
        json={
            "age": 28,
            "gender": "Male",
            "height": 175.0,
            "current_weight": 75.0,
            "target_weight": 80.0,
            "activity_level": "Moderately Active",
            "fitness_goal": "Gain Weight",
        },
        headers=h1,
    )
    summary2 = client.get(f"/api/diary/summary?date={today_str}", headers=h1).json()
    assert summary2["daily_calorie_target"] > summary1["daily_calorie_target"]
    assert summary2["calories_consumed"] == summary1["calories_consumed"]

    # 11. Verify paginated history
    hist = client.get(
        f"/api/diary/history?start_date={yesterday_str}&end_date={today_str}&page=1&page_size=20",
        headers=h1,
    )
    assert hist.status_code == 200
    assert hist.json()["total_entries"] == 5
    assert len(hist.json()["days"]) == 2

    # 12. User 2 isolation
    assert client.get(f"/api/diary?date={today_str}", headers=h2).json()["count"] == 0
    assert client.put(f"/api/diary/{lunch_id}", json={"quantity_grams": 100.0}, headers=h2).status_code == 403
    assert client.delete(f"/api/diary/{lunch_id}", headers=h2).status_code == 403

    # 13. Verify DB persistence in fresh engine
    fresh_engine = create_engine(test_url, connect_args={"check_same_thread": False})
    FreshSession = sessionmaker(bind=fresh_engine)
    with FreshSession() as db:
        assert db.query(FoodDiary).count() == 5
    fresh_engine.dispose()

