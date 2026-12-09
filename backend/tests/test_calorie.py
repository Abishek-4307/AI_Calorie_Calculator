"""Unit and API integration tests for Phase 5 Advanced Calorie Calculator."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app
from app.services.calorie_service import (
    ACTIVITY_MULTIPLIERS,
    CalorieCalculationError,
    calculate_bmr,
    calculate_calorie_deficit,
    calculate_calorie_surplus,
    calculate_maintenance_calories,
    calculate_tdee,
    estimate_weight_change,
)


def test_male_and_female_bmr_mifflin_st_jeor():
    # Male: (10 * 78) + (6.25 * 176) - (5 * 28) + 5 = 780 + 1100 - 140 + 5 = 1745
    male = calculate_bmr(age=28, gender="Male", height_cm=176, weight_kg=78)
    assert male["bmr"] == 1745
    assert male["bmr_source"] == "mifflin_st_jeor"

    # Female: (10 * 64) + (6.25 * 165) - (5 * 26) - 161 = 640 + 1031.25 - 130 - 161 = 1380.25 -> 1380
    female = calculate_bmr(age=26, gender="Female", height_cm=165, weight_kg=64)
    assert female["bmr"] == 1380


def test_other_gender_requires_custom_bmr():
    with pytest.raises(CalorieCalculationError, match="Mifflin-St Jeor"):
        calculate_bmr(age=30, gender="Other", height_cm=170, weight_kg=70)

    manual = calculate_bmr(age=30, gender="Other", height_cm=170, weight_kg=70, custom_bmr=1620)
    assert manual["bmr"] == 1620
    assert manual["bmr_source"] == "manual_or_clinician"


def test_all_activity_multipliers_and_maintenance():
    bmr = 1745
    expected_factors = {
        "Sedentary": 1.2,
        "Lightly Active": 1.375,
        "Moderately Active": 1.55,
        "Very Active": 1.725,
        "Extremely Active": 1.9,
    }
    assert ACTIVITY_MULTIPLIERS == expected_factors

    for level, factor in expected_factors.items():
        res = calculate_tdee(bmr, level)
        assert res["activity_factor"] == factor
        assert res["tdee"] == round(bmr * factor)
        maint = calculate_maintenance_calories(res["tdee"])
        assert maint["maintenance_calories"] == res["tdee"]


def test_calorie_deficit_safety_and_aggressive_rejection():
    # Normal moderate fixed deficit
    normal = calculate_calorie_deficit(2500, gender="Male", deficit_mode="kcal", deficit_value=500)
    assert normal["daily_calorie_target"] == 2000
    assert normal["safe_target_established"] is True
    assert normal["safety_adjusted"] is False

    # Percentage-based deficit (20% of 2500 = 500)
    pct = calculate_calorie_deficit(2500, gender="Male", deficit_mode="percent", deficit_value=20)
    assert pct["daily_calorie_target"] == 2000

    # Reject aggressive deficit > 750 kcal or > 25%
    with pytest.raises(CalorieCalculationError):
        calculate_calorie_deficit(2500, gender="Male", deficit_mode="kcal", deficit_value=1000)
    with pytest.raises(CalorieCalculationError):
        calculate_calorie_deficit(2500, gender="Male", deficit_mode="percent", deficit_value=35)

    # Clamp when maintenance - deficit < safety floor (1200 Female)
    clamped = calculate_calorie_deficit(1500, gender="Female", deficit_mode="kcal", deficit_value=500)
    assert clamped["daily_calorie_target"] == 1200
    assert clamped["safety_adjusted"] is True
    assert clamped["safe_target_established"] is True

    # Flag unsafe when maintenance <= safety floor
    unsafe = calculate_calorie_deficit(1180, gender="Female", deficit_mode="kcal", deficit_value=300)
    assert unsafe["safe_target_established"] is False
    assert unsafe["daily_calorie_target"] is None


def test_calorie_surplus_and_weight_goal_estimates():
    surplus = calculate_calorie_surplus(2500, surplus_kcal=300)
    assert surplus["daily_calorie_target"] == 2800

    with pytest.raises(CalorieCalculationError):
        calculate_calorie_surplus(2500, surplus_kcal=900)

    lose = estimate_weight_change(current_weight=80.0, target_weight=72.0, weekly_rate_kg=0.5)
    assert lose["weight_difference_kg"] == 8.0
    assert lose["direction"] == "lose"
    assert lose["approximate_weeks"] == 16.0

    gain = estimate_weight_change(current_weight=60.0, target_weight=65.0, weekly_rate_kg=0.25)
    assert gain["direction"] == "gain"
    assert gain["approximate_weeks"] == 20.0

    maint = estimate_weight_change(current_weight=70.0, target_weight=70.0, weekly_rate_kg=0.5)
    assert maint["direction"] == "maintain"
    assert maint["approximate_weeks"] == 0.0


@pytest.fixture()
def phase5_client(tmp_path: Path):
    db_file = tmp_path / "test_phase5.db"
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
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_calorie_api_profile_integration_preferences_and_history(phase5_client: TestClient):
    # Register & login
    phase5_client.post(
        "/api/auth/register",
        json={
            "full_name": "Arjun Mehta",
            "email": "arjun@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    login = phase5_client.post(
        "/api/auth/login",
        json={"email": "arjun@example.com", "password": "StrongPass1"},
    ).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    # Blocked before profile completion
    assert phase5_client.get("/api/calorie/summary", headers=headers).status_code == 403

    # Create profile
    phase5_client.post(
        "/api/profile",
        json={
            "name": "Arjun Mehta",
            "age": 28,
            "gender": "Male",
            "height": 176.0,
            "current_weight": 78.0,
            "target_weight": 72.0,
            "activity_level": "Moderately Active",
            "fitness_goal": "Lose Weight",
        },
        headers=headers,
    )

    # Summary uses profile automatically
    summary = phase5_client.get("/api/calorie/summary", headers=headers)
    assert summary.status_code == 200
    s_data = summary.json()
    assert s_data["bmr"]["bmr"] == 1745
    assert s_data["tdee"]["tdee"] == round(1745 * 1.55)
    assert s_data["inputs"]["using_overrides"] is False

    # Temporary override calculation does not alter saved profile
    calc = phase5_client.post(
        "/api/calorie/calculate",
        json={"activity_level": "Very Active", "deficit_mode": "percent", "deficit_value": 15},
        headers=headers,
    )
    assert calc.status_code == 200
    c_data = calc.json()
    assert c_data["inputs"]["using_overrides"] is True
    assert c_data["tdee"]["tdee"] == round(1745 * 1.725)

    # Saved profile remains Moderately Active
    prof = phase5_client.get("/api/profile/me", headers=headers).json()
    assert prof["activity_level"] == "Moderately Active"

    # Save preferences
    pref = phase5_client.put(
        "/api/calorie/preferences",
        json={
            "deficit_mode": "kcal",
            "deficit_value": 400,
            "surplus_kcal": 250,
            "weekly_rate_kg": 0.4,
        },
        headers=headers,
    )
    assert pref.status_code == 200
    assert pref.json()["preferences"]["deficit_value"] == 400

    # History recorded calculation
    hist = phase5_client.get("/api/calorie/history", headers=headers)
    assert hist.status_code == 200
    assert hist.json()["count"] == 1
    assert hist.json()["history"][0]["activity_level"] == "Very Active"

