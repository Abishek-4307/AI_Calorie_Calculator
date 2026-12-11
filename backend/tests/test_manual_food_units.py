"""Integration tests for unit-based manual food quantities, expanded Indian food DB, and diary snapshots."""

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
from app.services.food_dataset import FOOD_DATASET_100_PLUS


@pytest.fixture()
def manual_units_client(tmp_path: Path):
    db_file = tmp_path / "test_manual_units.db"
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


def _auth_headers(client: TestClient, email: str = "units_user@example.com") -> dict[str, str]:
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Manual Units Tester",
            "email": email,
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass1"},
    ).json()
    client.cookies.clear()
    return {"Authorization": f"Bearer {login['access_token']}"}


def test_expanded_food_database_units_categories_and_no_duplicates(manual_units_client):
    client, test_url, _ = manual_units_client

    # Verify dataset has zero duplicate food_name values (case-insensitive)
    names_lower = [item["food_name"].strip().lower() for item in FOOD_DATASET_100_PLUS]
    assert len(names_lower) == len(set(names_lower))

    all_foods = client.get("/api/foods?page=1&page_size=200").json()
    assert all_foods["total"] == len(FOOD_DATASET_100_PLUS)
    by_name = {f["food_name"]: f for f in all_foods["foods"]}

    # Verify unit assignments for count, weight, and volume foods
    assert by_name["Idli"]["serving_unit"] == "pieces"
    assert by_name["Idli"]["unit_type"] == "count"
    assert by_name["Idli"]["grams_per_unit"] == 60.0

    assert by_name["Dosa"]["serving_unit"] == "pieces"
    assert by_name["Chapati"]["serving_unit"] == "pieces"
    assert by_name["Poori"]["serving_unit"] == "pieces"
    assert by_name["Boiled Egg"]["serving_unit"] == "pieces"
    assert by_name["Banana"]["serving_unit"] == "pieces"
    assert by_name["Apple"]["serving_unit"] == "pieces"
    assert by_name["Vada"]["serving_unit"] == "pieces"
    assert by_name["Samosa"]["serving_unit"] == "pieces"
    assert by_name["Bread"]["serving_unit"] == "slices"
    assert by_name["Bread"]["unit_type"] == "count"

    assert by_name["White Rice"]["serving_unit"] == "grams"
    assert by_name["Grilled Chicken"]["serving_unit"] == "grams"
    assert by_name["Fish"]["serving_unit"] == "grams"
    assert by_name["Paneer"]["serving_unit"] == "grams"
    assert by_name["Almonds"]["serving_unit"] == "grams"
    assert by_name["Cashews"]["serving_unit"] == "grams"

    assert by_name["Milk"]["serving_unit"] == "ml"
    assert by_name["Milk"]["unit_type"] == "volume"
    assert by_name["Buttermilk"]["serving_unit"] == "ml"
    assert by_name["Cooking Oil"]["serving_unit"] == "ml"
    assert by_name["Cooking Oil"]["unit_type"] == "volume"

    # Verify newly added Task 2 foods are searchable
    for expected_food in [
        "Coconut Rice",
        "Dal",
        "Chana Masala",
        "Vegetable Kurma",
        "Pakoda",
        "Chicken Curry",
        "Fish Curry",
        "Bread",
        "Peanut Butter",
        "Oats",
        "Almonds",
        "Cashews",
        "Cooking Oil",
    ]:
        assert expected_food in by_name
        search_res = client.get(f"/api/foods/search?q={expected_food}")
        assert search_res.status_code == 200
        assert any(f["food_name"] == expected_food for f in search_res.json()["foods"])

    # Verify Dairy and Non-Vegetarian filters
    dairy_res = client.get("/api/foods?category=Dairy&page_size=50")
    assert dairy_res.status_code == 200
    dairy_names = {f["food_name"] for f in dairy_res.json()["foods"]}
    assert {"Milk", "Curd", "Buttermilk", "Paneer"}.issubset(dairy_names)

    nonveg_res = client.get("/api/foods?category=Non-Vegetarian&page_size=50")
    assert nonveg_res.status_code == 200
    nonveg_foods = nonveg_res.json()["foods"]
    assert len(nonveg_foods) >= 8
    assert all(f["is_vegetarian"] is False for f in nonveg_foods)


def test_unit_based_nutrition_calculation_and_diary_entries(manual_units_client):
    client, test_url, _ = manual_units_client
    headers = _auth_headers(client)

    foods = client.get("/api/foods?page=1&page_size=200", headers=headers).json()["foods"]
    by_name = {f["food_name"]: f for f in foods}

    idli = by_name["Idli"]
    dosa = by_name["Dosa"]
    egg = by_name["Boiled Egg"]
    chicken = by_name["Grilled Chicken"]
    rice = by_name["White Rice"]
    milk = by_name["Milk"]
    oil = by_name["Cooking Oil"]

    # 1. Calculate 1 idli vs 3 idlis vs 1.5 idlis (decimal)
    c1 = client.post("/api/foods/calculate", json={"food_id": idli["food_id"], "unit_quantity": 1}).json()
    c3 = client.post("/api/foods/calculate", json={"food_id": idli["food_id"], "unit_quantity": 3}).json()
    c15 = client.post("/api/foods/calculate", json={"food_id": idli["food_id"], "unit_quantity": 1.5}).json()

    assert c1["quantity_grams"] == 60.0
    assert c3["quantity_grams"] == 180.0
    assert c15["quantity_grams"] == 90.0
    assert c3["calories"] == round(c1["calories"] * 3.0, 1)
    assert c15["calories"] == round(c1["calories"] * 1.5, 1)

    # Calculate 15 ml oil using density (0.92 g/ml => 13.8 g)
    c_oil = client.post("/api/foods/calculate", json={"food_id": oil["food_id"], "unit_quantity": 15}).json()
    assert c_oil["serving_unit"] == "ml"
    assert c_oil["quantity_grams"] == 13.8
    assert c_oil["calories"] == round(oil["calories_per_100g"] * 0.138, 1)

    # 2. Log all Task 5 manual diary entries using natural units
    logged_specs = [
        (idli, "Breakfast", 1, "pieces", 60.0, "1 piece (60 g)"),
        (idli, "Breakfast", 3, "pieces", 180.0, "3 pieces (180 g)"),
        (dosa, "Breakfast", 2, "pieces", 200.0, "2 pieces (200 g)"),
        (egg, "Breakfast", 2, "pieces", 100.0, "2 pieces (100 g)"),
        (chicken, "Lunch", 150, "grams", 150.0, "150 g"),
        (rice, "Lunch", 200, "grams", 200.0, "200 g"),
        (milk, "Dinner", 250, "ml", 250.0, "250 ml"),
    ]

    created_ids = []
    for food, meal, qty, unit_name, expected_g, expected_snap in logged_specs:
        res = client.post(
            "/api/diary",
            json={
                "food_id": food["food_id"],
                "meal_type": meal,
                "unit_quantity": qty,
                "unit_name": unit_name,
                "source": "manual_search",
            },
            headers=headers,
        )
        assert res.status_code == 201
        body = res.json()
        assert body["quantity_grams"] == expected_g
        assert body["unit_quantity"] == float(qty)
        assert body["unit_name"] == unit_name
        assert body["serving_size_snapshot"] == expected_snap
        assert body["total_calories"] == round(food["calories_per_100g"] * (expected_g / 100.0), 2)
        created_ids.append(body["entry_id"])

    # 3. Verify GET /api/diary reflects unit snapshots & total calories accurately
    diary = client.get("/api/diary", headers=headers).json()
    assert diary["count"] == len(logged_specs)
    breakfast_snaps = [e["serving_size_snapshot"] for e in diary["meals"]["Breakfast"]["entries"]]
    assert "1 piece (60 g)" in breakfast_snaps
    assert "3 pieces (180 g)" in breakfast_snaps
    assert "2 pieces (200 g)" in breakfast_snaps
    assert "2 pieces (100 g)" in breakfast_snaps

    # 4. Update 1 idli -> 2.5 idlis using unit_quantity
    upd = client.put(
        f"/api/diary/{created_ids[0]}",
        json={"unit_quantity": 2.5, "unit_name": "pieces"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["unit_quantity"] == 2.5
    assert upd.json()["quantity_grams"] == 150.0
    assert upd.json()["serving_size_snapshot"] == "2.5 pieces (150 g)"
    assert upd.json()["total_calories"] == round(idli["calories_per_100g"] * 1.5, 2)

    # 5. Verify fresh DB session persistence
    fresh_engine = create_engine(test_url, connect_args={"check_same_thread": False})
    FreshSession = sessionmaker(bind=fresh_engine)
    with FreshSession() as db:
        assert db.query(Food).count() == len(FOOD_DATASET_100_PLUS)
        assert db.query(FoodDiary).count() == len(logged_specs)
    fresh_engine.dispose()
