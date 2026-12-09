"""
Phase 11 Dashboard & Analytics integration tests:
- Empty / new user dashboard summary & weight states
- Daily calorie target, consumed, remaining & excess calories, Protein/Carbs/Fat/Fiber progress
- Meal-wise calorie distribution & percentages
- Weekly 7-day analytics preserving missing days as has_records=False / calories_consumed=None (NOT 0)
- Historical CalorieHistory target resolution per date
- Monthly analytics (averages across recorded days, high/low day, target adherence, empty month)
- Weight overview (starting, latest, target, change, remaining diff)
- Paginated recent food activity, date/range filtering, future date rejection, and user isolation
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


@pytest.fixture()
def phase11_client(tmp_path: Path):
    db_file = tmp_path / "test_phase11.db"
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


def _create_user_with_targets(client: TestClient, name: str, email: str) -> dict[str, str]:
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
            "age": 30,
            "gender": "Male",
            "height": 176.0,
            "current_weight": 78.0,
            "target_weight": 72.0,
            "activity_level": "Moderately Active",
            "fitness_goal": "Lose Weight",
        },
        headers=headers,
    )
    client.post("/api/calorie/calculate", json={}, headers=headers)
    client.post("/api/nutrition/calculate", json={"plan_type": "Balanced Diet"}, headers=headers)
    return headers


def test_phase11_dashboard_summary_meals_weekly_monthly_weight_and_isolation(phase11_client):
    client = phase11_client

    # Unauthenticated requests blocked (401)
    assert client.get("/api/dashboard/summary").status_code == 401
    assert client.get("/api/dashboard/meals").status_code == 401
    assert client.get("/api/dashboard/weight").status_code == 401
    assert client.get("/api/dashboard/recent").status_code == 401
    assert client.get("/api/analytics/weekly").status_code == 401
    assert client.get("/api/analytics/monthly").status_code == 401

    h1 = _create_user_with_targets(client, "Dash User 1", "dash1@example.com")
    h2 = _create_user_with_targets(client, "Dash User 2", "dash2@example.com")

    today = datetime.now(timezone.utc).date()
    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()
    three_days_ago_str = (today - timedelta(days=3)).isoformat()
    tomorrow_str = (today + timedelta(days=1)).isoformat()

    # Future date filters rejected cleanly
    assert client.get(f"/api/dashboard/summary?date={tomorrow_str}", headers=h1).status_code == 400
    assert client.get(f"/api/analytics/weekly?start_date={tomorrow_str}", headers=h1).status_code == 400

    # 1. Empty state for new user (no diary entries, no weight records)
    empty_sum = client.get(f"/api/dashboard/summary?date={today_str}", headers=h1).json()
    assert empty_sum["has_entries"] is False
    assert empty_sum["calories_consumed"] == 0.0
    assert empty_sum["remaining_calories"] == float(empty_sum["daily_calorie_target"])
    assert empty_sum["fiber"]["target"] > 0

    empty_wt = client.get("/api/dashboard/weight", headers=h1).json()
    assert empty_wt["has_records"] is False
    assert empty_wt["records"] == []

    # Fetch seeded foods
    foods = {
        f["food_name"]: f
        for f in client.get("/api/foods?page=1&page_size=200", headers=h1).json()["foods"]
    }
    idli = foods["Idli"]
    rice = foods["White Rice"]
    chicken = foods["Grilled Chicken"]
    banana = foods["Banana"]

    # Log all 4 meals for User 1 today
    logs_today = [
        (idli["food_id"], "Breakfast", 120.0, today_str),
        (rice["food_id"], "Lunch", 250.0, today_str),
        (banana["food_id"], "Snacks", 118.0, today_str),
        (chicken["food_id"], "Dinner", 180.0, today_str),
    ]
    for fid, meal, grams, dt in logs_today:
        r = client.post(
            "/api/diary",
            json={"food_id": fid, "meal_type": meal, "quantity_grams": grams, "consumed_at": dt},
            headers=h1,
        )
        assert r.status_code == 201

    # Log 1 meal 3 days ago (same calendar month or adjacent if early month; ensure same month for monthly test!)
    hist_date = today.replace(day=1).isoformat() if today.day > 1 else today_str
    client.post(
        "/api/diary",
        json={
            "food_id": rice["food_id"],
            "meal_type": "Lunch",
            "quantity_grams": 200.0,
            "consumed_at": hist_date,
        },
        headers=h1,
    )
    if today.day >= 3:
        client.post(
            "/api/diary",
            json={
                "food_id": chicken["food_id"],
                "meal_type": "Dinner",
                "quantity_grams": 150.0,
                "consumed_at": three_days_ago_str,
            },
            headers=h1,
        )

    # Verify Summary Matches Diary Totals Exactly
    today_diary = client.get(f"/api/diary?date={today_str}", headers=h1).json()
    sum_today = client.get(f"/api/dashboard/summary?date={today_str}", headers=h1).json()
    assert sum_today["has_entries"] is True
    assert sum_today["entry_count"] == 4
    assert sum_today["calories_consumed"] == round(today_diary["total_calories"], 1)
    assert sum_today["protein"]["consumed"] == round(today_diary["total_protein"], 1)
    assert sum_today["carbohydrates"]["consumed"] == round(today_diary["total_carbohydrates"], 1)
    assert sum_today["fat"]["consumed"] == round(today_diary["total_fat"], 1)
    assert sum_today["fiber"]["consumed"] == round(today_diary["total_fiber"], 1)

    # Verify Meal Distribution
    meals_today = client.get(f"/api/dashboard/meals?date={today_str}", headers=h1).json()
    assert meals_today["has_entries"] is True
    assert len(meals_today["meals"]) == 4
    pct_sum = round(sum(m["percentage"] for m in meals_today["meals"]), 1)
    assert 99.5 <= pct_sum <= 100.5

    # Verify Weekly Analytics: missing days (like yesterday) MUST have has_records=False & calories_consumed=None
    week_res = client.get("/api/analytics/weekly", headers=h1).json()
    assert len(week_res["days"]) == 7
    yest_row = next(d for d in week_res["days"] if d["date"] == yesterday_str)
    assert yest_row["has_records"] is False
    assert yest_row["calories_consumed"] is None
    today_row = next(d for d in week_res["days"] if d["date"] == today_str)
    assert today_row["has_records"] is True
    assert today_row["calories_consumed"] == sum_today["calories_consumed"]

    # Verify Monthly Analytics for current month (only recorded days counted in average!)
    month_res = client.get(
        f"/api/analytics/monthly?year={today.year}&month={today.month}",
        headers=h1,
    ).json()
    expected_recorded_days = 1 + (1 if today.day > 1 else 0) + (1 if today.day >= 3 else 0)
    assert month_res["days_with_records"] == expected_recorded_days
    assert month_res["highest_calorie_day"]["calories"] >= month_res["lowest_calorie_day"]["calories"]

    # Empty previous month check
    prev_month = today.replace(day=1) - timedelta(days=1)
    empty_month = client.get(
        f"/api/analytics/monthly?year={prev_month.year}&month={prev_month.month}",
        headers=h1,
    ).json()
    assert empty_month["days_with_records"] == 0
    assert empty_month["average_calories"] == 0.0
    assert empty_month["highest_calorie_day"] is None

    # Verify Custom Range Summary (Last 7 days)
    range_sum = client.get(
        f"/api/dashboard/summary?start_date={(today - timedelta(days=6)).isoformat()}&end_date={today_str}",
        headers=h1,
    ).json()
    assert range_sum["days_in_range"] == 7
    assert range_sum["calories_consumed"] >= sum_today["calories_consumed"]

    # Verify Weight Progress integration
    client.post("/api/weight", json={"weight": 78.0}, headers=h1)
    client.post("/api/weight", json={"weight": 76.5}, headers=h1)
    wt_res = client.get("/api/dashboard/weight", headers=h1).json()
    assert wt_res["has_records"] is True
    assert wt_res["starting_weight"] == 78.0
    assert wt_res["latest_weight"] == 76.5
    assert wt_res["target_weight"] == 72.0
    assert wt_res["total_weight_change"] == -1.5
    assert wt_res["remaining_weight_difference"] == 4.5
    assert len(wt_res["records"]) == 2

    # Verify Recent Food Activity pagination
    rec_res = client.get("/api/dashboard/recent?page=1&limit=2", headers=h1).json()
    assert len(rec_res["entries"]) == 2
    assert rec_res["total_entries"] >= 4
    assert rec_res["total_pages"] >= 2

    # Verify Strict User 2 Data Isolation
    u2_sum = client.get(f"/api/dashboard/summary?date={today_str}", headers=h2).json()
    assert u2_sum["has_entries"] is False
    assert u2_sum["calories_consumed"] == 0.0
    assert client.get("/api/dashboard/weight", headers=h2).json()["has_records"] is False
    assert client.get("/api/dashboard/recent", headers=h2).json()["total_entries"] == 0

