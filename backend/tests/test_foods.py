"""Phase 7 integration tests covering 100+ Indian foods, search, quantity calculator, and private favourites."""

from pathlib import Path
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app
from app.models.food import FavoriteFood, Food


@pytest.fixture()
def phase7_client(tmp_path: Path):
    db_file = tmp_path / "test_phase7.db"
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


def _register_and_login(client: TestClient, name: str, email: str):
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
    return {"Authorization": f"Bearer {login['access_token']}"}


def test_seeded_100_plus_foods_search_categories_and_details(phase7_client):
    client, _ = phase7_client

    # 1. Display paginated food records (>= 100 total seeded automatically)
    list_res = client.get("/api/foods?page=1&page_size=24")
    assert list_res.status_code == 200
    data = list_res.json()
    assert data["total"] >= 100
    assert data["count"] == 24
    assert data["total_pages"] >= 5

    # 2. Search for idli, dosa, rice, egg, chicken
    for query in ["idli", "dosa", "rice", "egg", "chicken"]:
        s_res = client.get(f"/api/foods/search?q={query}")
        assert s_res.status_code == 200
        assert s_res.json()["count"] >= 1, f"Expected results for {query}"

    # Empty search result
    empty_res = client.get("/api/foods/search?q=zzznonexistentfood999")
    assert empty_res.status_code == 200
    assert empty_res.json()["count"] == 0

    # 3. Filter foods by all 8 required categories
    for cat in [
        "South Indian",
        "North Indian",
        "Rice",
        "Protein",
        "Fruits",
        "Vegetables",
        "Snacks",
        "Beverages",
    ]:
        c_res = client.get(f"/api/foods/category/{cat}")
        assert c_res.status_code == 200
        assert c_res.json()["count"] >= 8, f"Expected items in category {cat}"

    # 4. View detailed nutritional info
    idli_id = client.get("/api/foods/search?q=Idli").json()["foods"][0]["food_id"]
    detail = client.get(f"/api/foods/{idli_id}")
    assert detail.status_code == 200
    d_json = detail.json()
    assert d_json["calories_per_100g"] > 0
    assert len(d_json["serving_options"]) >= 3


def test_food_quantity_calculator_100g_200g_servings_and_invalid(phase7_client):
    client, _ = phase7_client

    # Trigger seed and grab White Rice and Boiled Egg
    client.get("/api/foods?page=1&page_size=10")
    rice = next(
        f for f in client.get("/api/foods/search?q=White Rice").json()["foods"] if f["food_name"] == "White Rice"
    )
    egg = next(
        f for f in client.get("/api/foods/search?q=Boiled Egg").json()["foods"] if f["food_name"] == "Boiled Egg"
    )

    # 5. Calculate for 100 g
    c100 = client.post("/api/foods/calculate", json={"food_id": rice["food_id"], "quantity_grams": 100})
    assert c100.status_code == 200
    assert c100.json()["calories"] == rice["calories_per_100g"]

    # 6. Calculate for 200 g (exact 2x scaling)
    c200 = client.post("/api/foods/calculate", json={"food_id": rice["food_id"], "quantity_grams": 200})
    assert c200.status_code == 200
    assert c200.json()["calories"] == round(rice["calories_per_100g"] * 2.0, 1)
    assert c200.json()["carbohydrates"] == round(rice["carbohydrates_per_100g"] * 2.0, 1)

    # 7. Calculate for multiple servings (2 eggs * 50g = 100g)
    c_eggs = client.post(
        "/api/foods/calculate",
        json={"food_id": egg["food_id"], "servings": 2, "serving_grams": 50},
    )
    assert c_eggs.status_code == 200
    assert c_eggs.json()["quantity_grams"] == 100.0
    assert c_eggs.json()["calories"] == egg["calories_per_100g"]

    # Invalid quantities rejected (422)
    for bad_qty in [0, -25, 9999]:
        bad_res = client.post(
            "/api/foods/calculate",
            json={"food_id": rice["food_id"], "quantity_grams": bad_qty},
        )
        assert bad_res.status_code == 422


def test_favorites_auth_isolation_and_persistence(phase7_client):
    client, test_url = phase7_client

    # 10. Unauthenticated favourites blocked (401)
    assert client.get("/api/foods/favorites").status_code == 401
    assert client.post("/api/foods/1/favorite").status_code == 401
    assert client.delete("/api/foods/1/favorite").status_code == 401

    h1 = _register_and_login(client, "Fav User One", "fav1@example.com")
    h2 = _register_and_login(client, "Fav User Two", "fav2@example.com")

    foods = client.get("/api/foods?page=1&page_size=5", headers=h1).json()["foods"]
    target_food = foods[0]
    fid = target_food["food_id"]

    # 8. Add favourite for User 1
    add_res = client.post(f"/api/foods/{fid}/favorite", headers=h1)
    assert add_res.status_code == 201
    assert add_res.json()["is_favorite"] is True

    u1_favs = client.get("/api/foods/favorites", headers=h1).json()
    assert u1_favs["count"] == 1
    assert u1_favs["foods"][0]["food_id"] == fid

    # 11. User 2 cannot see or delete User 1's favourite
    assert client.get("/api/foods/favorites", headers=h2).json()["count"] == 0
    assert client.delete(f"/api/foods/{fid}/favorite", headers=h2).status_code == 404

    # 9. Verify DB persistence in fresh SQLAlchemy engine
    fresh_engine = create_engine(test_url, connect_args={"check_same_thread": False})
    FreshSession = sessionmaker(bind=fresh_engine)
    with FreshSession() as db:
        assert db.query(Food).count() >= 100
        assert db.query(FavoriteFood).count() == 1
    fresh_engine.dispose()

    # Remove favourite for User 1
    del_res = client.delete(f"/api/foods/{fid}/favorite", headers=h1)
    assert del_res.status_code == 200
    assert client.get("/api/foods/favorites", headers=h1).json()["count"] == 0

