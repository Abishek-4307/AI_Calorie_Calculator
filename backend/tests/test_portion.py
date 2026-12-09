"""
Phase 9 tests covering:
- OpenCV food region segmentation (rice, idli, dosa, multiple items, uniform unsegmentable guard)
- Reference object calibration (none vs standard_plate vs reference_card) and optional depth
- Mass = Volume x Density estimation & uncertainty reporting (no fake confidence scores)
- Supported vs unsupported food types (Pizza -> manual fallback)
- Phase 7 PostgreSQL nutrition scaling & user portion correction (/api/scanner/recalculate-portion)
- Known synthetic weight test dataset MAE evaluation
- /api/scanner/portion-status, authentication, and temporary file cleanup
"""

from io import BytesIO
import json
from pathlib import Path
import shutil

from alembic import command
from alembic.config import Config
import cv2
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
import tensorflow as tf

from app.config import BASE_DIR, UPLOAD_DIR
from app.database import get_db
from app.main import app
from app.services.food_recognition_service import food_recognition_service
from app.services.portion_estimation_service import (
    detect_food_region,
    estimate_portion_size,
)


DEFAULT_MODELS_DIR = BASE_DIR / "ai" / "models"


def _encode_png(rgb_arr: np.ndarray) -> bytes:
    buf = BytesIO()
    Image.fromarray(rgb_arr.astype(np.uint8), mode="RGB").save(buf, format="PNG")
    return buf.getvalue()


def _make_plated_food_canvas(
    bg_rgb: tuple[int, int, int],
    food_rgb: tuple[int, int, int],
    blobs: list[tuple[int, int, int]],
    plate_rim_radius: int | None = None,
    size: int = 320,
) -> np.ndarray:
    """Create a synthetic plate canvas with distinct border background and textured food blob(s)."""
    canvas = np.full((size, size, 3), bg_rgb, dtype=np.uint8)
    if plate_rim_radius:
        center = (size // 2, size // 2)
        cv2.circle(canvas, center, plate_rim_radius, (180, 180, 180), 4)
        cv2.circle(canvas, center, plate_rim_radius - 6, (235, 235, 235), 2)

    for cx, cy, radius in blobs:
        cv2.circle(canvas, (cx, cy), radius, food_rgb, -1)
        # Add subtle internal texture so edge/color segmentation detects natural gradients cleanly
        cv2.circle(
            canvas,
            (cx - max(2, radius // 4), cy - max(2, radius // 4)),
            max(2, radius // 2),
            tuple(max(0, min(255, int(c * 0.92))) for c in food_rgb),
            2,
        )
    return canvas


def _build_phase9_test_classifier(target_dir: Path) -> Path:
    """Real serialized Keras classifier keyed on dominant mean RGB signature for integration tests."""
    target_dir.mkdir(parents=True, exist_ok=True)
    class_names = json.loads((DEFAULT_MODELS_DIR / "class_names.json").read_text(encoding="utf-8"))
    config = json.loads((DEFAULT_MODELS_DIR / "model_config.json").read_text(encoding="utf-8"))

    inputs = tf.keras.Input(shape=(224, 224, 3))
    pooled = tf.keras.layers.GlobalAveragePooling2D()(inputs)
    dense = tf.keras.layers.Dense(len(class_names), activation="softmax")
    outputs = dense(pooled)
    model = tf.keras.Model(inputs, outputs, name="Test_Phase9_Classifier")

    weights = np.zeros((3, len(class_names)), dtype=np.float32)
    biases = np.full((len(class_names),), -10.0, dtype=np.float32)

    # Note: canvas center blob shifts mean slightly from background, so steer direction strongly by R/G/B excess
    prototypes = {
        class_names.index("Idli"): np.array([1.0, 0.0, 0.0], dtype=np.float32),
        class_names.index("Dosa"): np.array([0.0, 1.0, 0.0], dtype=np.float32),
        class_names.index("White Rice"): np.array([0.0, 0.0, 1.0], dtype=np.float32),
        class_names.index("Pizza"): np.array([-1.0, 0.0, 0.0], dtype=np.float32),
    }
    for idx, vec in prototypes.items():
        weights[:, idx] = 10.0 * vec
        biases[idx] = 0.0

    dense.set_weights([weights, biases])
    model.save(target_dir / "food_classifier.keras")
    (target_dir / "class_names.json").write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    (target_dir / "model_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    return target_dir


@pytest.fixture()
def phase9_client(tmp_path: Path):
    db_file = tmp_path / "test_phase9.db"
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
        yield client, tmp_path
    app.dependency_overrides.clear()
    engine.dispose()
    food_recognition_service.initialize(DEFAULT_MODELS_DIR)


def _auth_headers(client: TestClient, email: str = "portion@example.com") -> dict[str, str]:
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Portion User",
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


def test_portion_status_and_segmentation_multi_item_and_uniform_guard(phase9_client):
    client, _ = phase9_client

    status_res = client.get("/api/scanner/portion-status")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["available"] is True
    assert len(status_data["supported_food_types"]) >= 14

    # 1. Multiple discrete food blobs (3 idlis on dark slate background) -> region_count >= 2
    multi_blob = _make_plated_food_canvas(
        bg_rgb=(35, 35, 40),
        food_rgb=(245, 240, 225),
        blobs=[(100, 110, 32), (210, 115, 32), (155, 215, 32)],
    )
    seg_multi = detect_food_region(multi_blob)
    assert seg_multi["segmentation_detected"] is True
    assert seg_multi["region_count"] >= 2
    assert seg_multi["overlay_image_base64"].startswith("data:image/png;base64,")

    # 2. Uniform solid image -> NO fake mask, segmentation_detected=False
    uniform = np.full((240, 240, 3), (200, 200, 200), dtype=np.uint8)
    seg_uniform = detect_food_region(uniform)
    assert seg_uniform["segmentation_detected"] is False
    assert seg_uniform["overlay_image_base64"] is None


def test_analyze_portion_rice_idli_dosa_reference_unsupported_and_recalculate(phase9_client):
    client, tmp_path = phase9_client
    headers = _auth_headers(client)

    models_dir = _build_phase9_test_classifier(tmp_path / "p9_models")
    food_recognition_service.initialize(models_dir)

    # Ensure unauthenticated analyze-portion & recalculate are rejected (401)
    sample_png = _encode_png(_make_plated_food_canvas((25, 25, 25), (255, 128, 128), [(160, 160, 65)]))
    assert (
        client.post(
            "/api/scanner/analyze-portion",
            files={"file": ("rice.png", BytesIO(sample_png), "image/png")},
        ).status_code
        == 401
    )
    assert (
        client.post("/api/scanner/recalculate-portion", json={"food_id": 1, "quantity_grams": 200}).status_code
        == 401
    )

    # 1. White Rice image WITHOUT reference object (overall blue bias -> White Rice)
    rice_canvas = _make_plated_food_canvas(
        bg_rgb=(100, 100, 220),
        food_rgb=(235, 238, 250),
        blobs=[(160, 160, 70)],
    )
    res_rice = client.post(
        "/api/scanner/analyze-portion",
        files={"file": ("white_rice.png", BytesIO(_encode_png(rice_canvas)), "image/png")},
        data={"reference_object": "none"},
        headers=headers,
    )
    assert res_rice.status_code == 200
    d_rice = res_rice.json()
    assert d_rice["predicted_food"] == "White Rice"
    assert d_rice["database_match"] is True
    assert d_rice["portion"]["supported_food_type"] is True
    assert d_rice["portion"]["segmentation_detected"] is True
    assert d_rice["portion"]["reference_calibrated"] is False
    # Do not invent a confidence score when no depth/calibration exists
    assert d_rice["portion"]["portion_confidence"] is None
    assert d_rice["manual_confirmation_required"] is True
    assert d_rice["portion"]["estimated_grams"] >= 60.0
    assert d_rice["estimated_nutrition"]["calories"] > 0
    assert len(d_rice["portion_presets"]) == 3

    # 2. Idli image WITH standard_plate reference rim + optional depth
    idli_canvas = _make_plated_food_canvas(
        bg_rgb=(220, 100, 100),
        food_rgb=(250, 240, 235),
        blobs=[(125, 160, 32), (195, 160, 32)],
        plate_rim_radius=125,
    )
    res_idli = client.post(
        "/api/scanner/analyze-portion",
        files={"file": ("idli.png", BytesIO(_encode_png(idli_canvas)), "image/png")},
        data={
            "reference_object": "standard_plate",
            "reference_known_cm": "26.0",
            "estimated_depth_cm": "2.4",
        },
        headers=headers,
    )
    assert res_idli.status_code == 200
    d_idli = res_idli.json()
    assert d_idli["predicted_food"] == "Idli"
    assert d_idli["portion"]["reference_calibrated"] is True
    assert d_idli["portion"]["depth_provided"] is True
    assert d_idli["portion"]["portion_confidence"] is not None
    assert d_idli["portion"]["estimated_grams"] > 0

    # 3. Dosa image -> Dosa DB match + portion estimate
    dosa_canvas = _make_plated_food_canvas(
        bg_rgb=(100, 220, 100),
        food_rgb=(210, 180, 90),
        blobs=[(160, 160, 75)],
    )
    res_dosa = client.post(
        "/api/scanner/analyze-portion",
        files={"file": ("dosa.png", BytesIO(_encode_png(dosa_canvas)), "image/png")},
        headers=headers,
    )
    assert res_dosa.status_code == 200
    assert res_dosa.json()["predicted_food"] == "Dosa"
    assert res_dosa.json()["matched_food"]["food_name"] == "Dosa"
    assert res_dosa.json()["portion"]["estimated_grams"] >= 50.0

    # 4. Unsupported food type (Pizza) -> manual fallback, NO fake portion grams
    pizza_canvas = _make_plated_food_canvas(
        bg_rgb=(20, 128, 128),
        food_rgb=(220, 90, 60),
        blobs=[(160, 160, 70)],
    )
    res_pizza = client.post(
        "/api/scanner/analyze-portion",
        files={"file": ("pizza.png", BytesIO(_encode_png(pizza_canvas)), "image/png")},
        headers=headers,
    )
    assert res_pizza.status_code == 200
    d_piz = res_pizza.json()
    assert d_piz["predicted_food"] == "Pizza"
    assert d_piz["portion"]["supported_food_type"] is False
    assert d_piz["portion"]["estimated_grams"] is None
    assert d_piz["manual_confirmation_required"] is True

    # 5. Low-confidence neutral / uniform image -> segmentation unavailable, no fake mask
    uniform_bytes = _encode_png(np.full((240, 240, 3), (128, 128, 128), dtype=np.uint8))
    res_low = client.post(
        "/api/scanner/analyze-portion",
        files={"file": ("uniform.png", BytesIO(uniform_bytes), "image/png")},
        headers=headers,
    )
    assert res_low.status_code == 200
    d_low = res_low.json()
    assert d_low["low_recognition_confidence"] is True
    assert d_low["portion"]["segmentation_detected"] is False
    assert d_low["portion"]["overlay_image_base64"] is None
    assert d_low["manual_confirmation_required"] is True

    # 6. User portion correction (recalculate 250 g of White Rice)
    rice_food = d_rice["matched_food"]
    recalc_res = client.post(
        "/api/scanner/recalculate-portion",
        json={
            "food_id": rice_food["food_id"],
            "quantity_grams": 250.0,
            "quantity_source": "user_confirmed",
        },
        headers=headers,
    )
    assert recalc_res.status_code == 200
    d_recalc = recalc_res.json()
    assert d_recalc["quantity_grams"] == 250.0
    assert d_recalc["user_confirmed"] is True
    assert d_recalc["quantity_source"] == "user_confirmed"
    assert d_recalc["calories"] == round(rice_food["calories_per_100g"] * 2.5, 1)
    assert d_recalc["carbohydrates"] == round(rice_food["carbohydrates_per_100g"] * 2.5, 1)

    # 7. Temp uploaded images always cleaned up
    assert list(UPLOAD_DIR.glob("scan_*")) == []


def test_calibrated_synthetic_portion_weight_mae_evaluation():
    """
    Compare calibrated portion estimates against known synthetic ground-truth geometric masses
    across supported food items (White Rice, Idli, Dosa, Sambar, Boiled Egg) and compute MAE in grams.
    """
    # Known 26 cm circular plate (r=130 px -> 1 cm = 10 px -> 1 px^2 = 0.01 cm^2)
    plate_radius_px = 130
    cm_per_px = 26.0 / (plate_radius_px * 2.0)  # 0.1 cm/px

    test_cases = [
        ("White Rice", (245, 245, 235), 75, 2.2, 0.85, 0.62),
        ("Idli", (240, 235, 220), 42, 2.4, 0.72, 0.68),
        ("Dosa", (200, 155, 70), 85, 0.45, 0.68, 0.75),
        ("Sambar", (190, 95, 35), 62, 2.5, 1.03, 0.82),
        ("Boiled Egg", (248, 248, 240), 34, 2.6, 1.03, 0.66),
    ]

    abs_errors: list[float] = []
    for food_name, color, blob_r_px, depth_cm, density, fill in test_cases:
        canvas = _make_plated_food_canvas(
            bg_rgb=(45, 45, 50),
            food_rgb=color,
            blobs=[(160, 160, blob_r_px)],
            plate_rim_radius=plate_radius_px,
            size=320,
        )
        true_area_cm2 = np.pi * ((blob_r_px * cm_per_px) ** 2)
        true_grams = true_area_cm2 * depth_cm * fill * density

        res = estimate_portion_size(
            image_source=_encode_png(canvas),
            food_name=food_name,
            reference_object="standard_plate",
            reference_known_cm=26.0,
            estimated_depth_cm=depth_cm,
            classification_confidence=0.95,
        )
        assert res["estimated_grams"] is not None
        abs_errors.append(abs(res["estimated_grams"] - true_grams))

    mae_grams = float(np.mean(abs_errors))
    # On clean calibrated synthetic circles with known depth & matching geometry, MAE is tight
    assert mae_grams < 25.0, f"Unexpected calibrated synthetic MAE: {mae_grams:.2f} g"

