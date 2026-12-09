"""Unit and integration tests for Phase 6 Advanced Nutrition & Macronutrient Calculator."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app
from app.models.nutrition import NutritionGoal, WaterLog
from app.services.nutrition_service import (
    NutritionCalculationError,
    calculate_carbohydrates,
    calculate_daily_macros,
    calculate_fat,
    calculate_fiber,
    calculate_macro_percentages,
    calculate_protein,
    calculate_water,
)


def test_nutrition_unit_formulas_and_consistency():
    # Protein ranges per goal
    p_loss = calculate_protein(weight_kg=75.0, fitness_goal="Lose Weight", protein_g_per_kg=1.8)
    assert p_loss["protein_grams"] == 135.0

    with pytest.raises(NutritionCalculationError):
        calculate_protein(weight_kg=75.0, fitness_goal="Maintain Weight", protein_g_per_kg=2.5)

    # Fat = (2200 * 0.30) / 9 = 73.3 -> 73g
    fat = calculate_fat(2200, 30.0)
    assert fat["fat_grams"] == 73.0

    # Carbs = remaining calories / 4
    carbs = calculate_carbohydrates(2200, protein_grams=138.0, fat_grams=73.0)
    expected_rem = 2200 - (138 * 4 + 73 * 9)
    assert carbs["carbohydrates_grams"] == round(expected_rem / 4)

    # Fiber & Water
    fib = calculate_fiber(2200)
    assert fib["fiber_grams"] == 31.0

    wat = calculate_water(75.0)
    assert wat["water_liters"] == 2.6
    assert wat["water_ml"] == 2600

    # Macro percentages sum to 100%
    pcts = calculate_macro_percentages(138.0, carbs["carbohydrates_grams"], 73.0)
    assert abs((pcts["protein_percentage"] + pcts["carbohydrates_percentage"] + pcts["fat_percentage"]) - 100.0) < 0.2
    assert abs(pcts["total_macro_calories"] - 2200) <= 15

    # Invalid custom percentages rejected
    with pytest.raises(NutritionCalculationError):
        calculate_daily_macros(
            daily_calories=2200,
            weight_kg=75.0,
            fitness_goal="Maintain Weight",
            plan_type="Custom Distribution",
            protein_percentage=40.0,
            carbohydrates_percentage=40.0,
            fat_percentage=40.0,
        )

    with pytest.raises(NutritionCalculationError):
        calculate_daily_macros(
            daily_calories=2200,
            weight_kg=75.0,
            fitness_goal="Maintain Weight",
            plan_type="Custom Distribution",
            protein_percentage=-10.0,
            carbohydrates_percentage=60.0,
            fat_percentage=50.0,
        )


@pytest.fixture()
def phase6_client(tmp_path: Path):
    db_file = tmp_path / "test_phase6.db"
    test_url = f"sqlite:///{db_file.as_posix()}"

    alembic_cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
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
        yield client, test_url
    app.dependency_overrides.clear()
    engine.dispose()


def _create_user_with_profile(client: TestClient, name: str, email: str, fitness_goal: str):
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

    client.post(
        "/api/profile",
        json={
            "name": name,
            "age": 28,
            "gender": "Male",
            "height": 176.0,
            "current_weight": 78.0,
            "target_weight": 72.0 if fitness_goal == "Lose Weight" else 82.0,
            "activity_level": "Moderately Active",
            "fitness_goal": fitness_goal,
        },
        headers=headers,
    )
    return headers


def test_nutrition_goals_across_all_fitness_goals_and_phase5_sync(phase6_client):
    client, _ = phase6_client

    # 1. Unauthenticated blocked
    assert client.get("/api/nutrition/summary").status_code == 401

    # 2. Weight loss goal uses Phase 5 deficit target (1745 * 1.55 = 2705 - 500 = 2205)
    h_loss = _create_user_with_profile(client, "Loss User", "loss@example.com", "Lose Weight")
    sum_loss = client.get("/api/nutrition/summary", headers=h_loss)
    assert sum_loss.status_code == 200
    d_loss = sum_loss.json()
    assert d_loss["daily_calories"] == 2205
    assert abs(d_loss["total_macro_calories"] - d_loss["daily_calories"]) <= 15

    # 3. Maintenance goal uses Phase 5 maintenance target (2705)
    h_maint = _create_user_with_profile(client, "Maint User", "maint@example.com", "Maintain Weight")
    d_maint = client.get("/api/nutrition/summary", headers=h_maint).json()
    assert d_maint["daily_calories"] == 2705

    # 4. Muscle-building goal uses Phase 5 surplus target (2705 + 300 = 3005)
    h_gain = _create_user_with_profile(client, "Gain User", "gain@example.com", "Gain Weight")
    d_gain = client.get("/api/nutrition/summary", headers=h_gain).json()
    assert d_gain["daily_calories"] == 3005

    # Phase 5 integration sync: change Phase 5 deficit preference -> summary flags out_of_sync -> recalculate picks it up
    client.put(
        "/api/calorie/preferences",
        json={"deficit_mode": "kcal", "deficit_value": 300, "surplus_kcal": 300, "weekly_rate_kg": 0.4},
        headers=h_loss,
    )
    synced_check = client.get("/api/nutrition/summary", headers=h_loss).json()
    assert synced_check["phase5_calorie_target"] == 2405
    assert synced_check["calorie_target_out_of_sync"] is True

    recalc = client.post("/api/nutrition/calculate", json={"plan_type": "High Protein"}, headers=h_loss).json()
    assert recalc["daily_calories"] == 2405
    assert recalc["calorie_target_out_of_sync"] is False
    assert recalc["plan_type"] == "High Protein"


def test_macro_plans_custom_validation_water_tracker_persistence_and_isolation(phase6_client):
    client, test_url = phase6_client
    h1 = _create_user_with_profile(client, "User One", "one@example.com", "Lose Weight")
    h2 = _create_user_with_profile(client, "User Two", "two@example.com", "Maintain Weight")

    # Switch preset to Low Carb
    low_carb = client.post("/api/nutrition/calculate", json={"plan_type": "Low Carb"}, headers=h1)
    assert low_carb.status_code == 200
    assert low_carb.json()["fat_percentage"] == 45.0

    # Invalid custom percentages rejected (422)
    bad_custom = client.put(
        "/api/nutrition/preferences",
        json={
            "plan_type": "Custom Distribution",
            "protein_percentage": 50,
            "carbohydrates_percentage": 30,
            "fat_percentage": 30,
        },
        headers=h1,
    )
    assert bad_custom.status_code == 422

    # Valid custom percentages + fiber + water saved
    ok_custom = client.put(
        "/api/nutrition/preferences",
        json={
            "plan_type": "Custom Distribution",
            "protein_percentage": 30,
            "carbohydrates_percentage": 40,
            "fat_percentage": 30,
            "fiber_grams": 34,
            "water_liters": 3.5,
        },
        headers=h1,
    )
    assert ok_custom.status_code == 200
    assert ok_custom.json()["fiber_grams"] == 34.0
    assert ok_custom.json()["water_liters"] == 3.5

    # Water tracker logging & reset
    w1 = client.post("/api/nutrition/water", json={"amount_ml": 500}, headers=h1)
    assert w1.status_code == 201
    assert w1.json()["water_consumed_liters"] == 0.5
    assert w1.json()["water_remaining_liters"] == 3.0

    w2 = client.post("/api/nutrition/water", json={"amount_liters": 0.75}, headers=h1)
    assert w2.status_code == 201
    assert w2.json()["water_consumed_liters"] == 1.25

    # User 2 is isolated: User 2 has 0 water consumed and Balanced Diet
    u2_sum = client.get("/api/nutrition/summary", headers=h2).json()
    assert u2_sum["water_status"]["water_consumed_liters"] == 0.0
    assert u2_sum["plan_type"] == "Balanced Diet"

    # History contains User 1's saved calculations
    hist = client.get("/api/nutrition/history", headers=h1).json()
    assert hist["count"] >= 2

    # Verify database persistence directly with a fresh engine (simulates backend restart)
    fresh_engine = create_engine(test_url, connect_args={"check_same_thread": False})
    FreshSession = sessionmaker(bind=fresh_engine)
    with FreshSession() as db:
        goals = db.query(NutritionGoal).all()
        water_rows = db.query(WaterLog).all()
        assert len(goals) == 2
        assert len(water_rows) == 2
    fresh_engine.dispose()

    # Reset today's water for User 1
    reset_res = client.delete("/api/nutrition/water/today", headers=h1)
    assert reset_res.status_code == 200
    assert reset_res.json()["water_consumed_liters"] == 0.0

