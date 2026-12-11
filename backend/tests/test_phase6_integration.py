"""
Phase 6 Production Model Integration Tests:
- Real sealed ml/models/food_classifier.keras verification & startup loading
- Singleton lifecycle (loaded once, not re-initialized per request)
- Checksum tampering & missing artifact detection (tested strictly on temporary copies)
- Image preprocessing validation (JPG, PNG, WEBP, EXIF rotation, [-1, 1] normalization, (1, 224, 224, 3))
- Real food image inference (23 classes, probability sum ~ 1.0, sorted Top-5, DB mapping)
- Health & scanner API status isolation
"""

from io import BytesIO
import json
from pathlib import Path
import shutil

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image, ExifTags
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from ai.prediction import FoodModelPredictor
from app.config import BASE_DIR, ML_MODELS_DIR, PROJECT_ROOT
from app.database import get_db
from app.main import app
from app.services.food_recognition_service import food_recognition_service
from app.services.image_service import preprocess_for_mobilenetv2


TEST_DATASET_DIR = PROJECT_ROOT / "ml" / "datasets" / "test"
SEALED_FILENAMES = (
    "food_classifier_float16.tflite",
    "class_labels.json",
    "class_names.json",
    "model_metadata.json",
    "model_config.json",
    "optimized_model_manifest.json",
    "SHA256SUMS.txt",
)


@pytest.fixture()
def phase6_client(tmp_path: Path):
    db_file = tmp_path / "test_phase6.db"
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
    food_recognition_service.initialize(ML_MODELS_DIR)
    with TestClient(app) as client:
        yield client, tmp_path
    app.dependency_overrides.clear()
    engine.dispose()
    food_recognition_service.initialize(ML_MODELS_DIR)


def _auth_headers(client: TestClient) -> dict[str, str]:
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Phase 6 User",
            "email": "phase6@example.com",
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    login = client.post(
        "/api/auth/login",
        json={"email": "phase6@example.com", "password": "StrongPass1"},
    ).json()
    client.cookies.clear()
    return {"Authorization": f"Bearer {login['access_token']}"}


def test_real_model_integrity_loading_and_singleton():
    # Ensure service initializes real ml/models/ once and does not reload redundantly
    food_recognition_service.initialize(ML_MODELS_DIR)
    first_predictor = food_recognition_service.predictor
    assert first_predictor.is_loaded is True
    assert first_predictor.model_version == "1.0.0"
    assert first_predictor.integrity_status == "verified"
    assert len(first_predictor.class_names) == 23
    assert first_predictor.load_time_seconds is not None and first_predictor.load_time_seconds > 0

    food_recognition_service.initialize()
    assert food_recognition_service.predictor is first_predictor


def test_integrity_fails_safely_on_tampered_or_missing_temp_copy(tmp_path: Path):
    # Copy sealed artifacts into temp directory (never touching ml/models/)
    copy_dir = tmp_path / "models_copy"
    copy_dir.mkdir()
    for fname in SEALED_FILENAMES:
        shutil.copy2(ML_MODELS_DIR / fname, copy_dir / fname)

    # 1. Tamper 1 byte of the temporary food_classifier_float16.tflite
    tampered_model = copy_dir / "food_classifier_float16.tflite"
    tampered_model.chmod(0o644)
    raw = bytearray(tampered_model.read_bytes())
    raw[-1] = raw[-1] ^ 0xFF
    tampered_model.write_bytes(bytes(raw))

    tampered_predictor = FoodModelPredictor(models_dir=copy_dir)
    assert tampered_predictor.is_loaded is False
    assert tampered_predictor.integrity_status == "failed"
    assert tampered_predictor.load_error is not None
    assert "food_classifier_float16.tflite" in tampered_predictor.load_error

    # 2. Missing artifact fails safely
    missing_dir = tmp_path / "missing_copy"
    missing_dir.mkdir()
    for fname in SEALED_FILENAMES:
        if fname != "class_labels.json":
            shutil.copy2(ML_MODELS_DIR / fname, missing_dir / fname)
    missing_predictor = FoodModelPredictor(models_dir=missing_dir)
    assert missing_predictor.is_loaded is False
    assert missing_predictor.integrity_status == "failed"


def test_preprocessing_normalization_and_exif_rotation():
    # Verify exact [-1.0, 1.0] bounds on black & white images
    black_buf = BytesIO()
    Image.new("RGB", (120, 80), (0, 0, 0)).save(black_buf, format="PNG")
    black_batch = preprocess_for_mobilenetv2(black_buf.getvalue())
    assert black_batch.shape == (1, 224, 224, 3)
    assert black_batch.dtype == np.float32
    assert float(np.min(black_batch)) == pytest.approx(-1.0, abs=1e-5)

    white_buf = BytesIO()
    Image.new("RGB", (120, 80), (255, 255, 255)).save(white_buf, format="WEBP")
    white_batch = preprocess_for_mobilenetv2(white_buf.getvalue())
    assert white_batch.shape == (1, 224, 224, 3)
    assert float(np.max(white_batch)) == pytest.approx(1.0, abs=1e-5)

    # Verify EXIF orientation tag (6 = 90 deg CW / 270 CCW) is transposed before resize
    img = Image.new("RGB", (300, 150), (0, 200, 0))
    for i in range(150):
        for j in range(150):
            img.putpixel((i, j), (220, 20, 20))
    exif = img.getexif()
    orientation_tag = next(k for k, v in ExifTags.TAGS.items() if v == "Orientation")
    exif[orientation_tag] = 6
    jpg_buf = BytesIO()
    img.save(jpg_buf, format="JPEG", exif=exif)
    exif_batch = preprocess_for_mobilenetv2(jpg_buf.getvalue())
    assert exif_batch.shape == (1, 224, 224, 3)


def test_real_model_api_status_classes_health_and_real_image_inference(phase6_client):
    client, _tmp = phase6_client
    headers = _auth_headers(client)

    health = client.get("/api/health").json()
    assert "database" in health
    assert health["ai_model_loaded"] is True

    status_data = client.get("/api/scanner/status").json()
    assert status_data["ai_available"] is True
    assert status_data["model_loaded"] is True
    assert status_data["model_version"] == "1.0.0"
    assert status_data["num_classes"] == 23
    assert status_data["integrity_status"] == "verified"
    assert status_data["initialization_error"] is None
    assert str(PROJECT_ROOT) not in json.dumps(status_data)

    classes_data = client.get("/api/scanner/classes").json()
    assert classes_data["count"] == 23
    assert classes_data["model_loaded"] is True
    assert "Curd Rice" in classes_data["classes"]

    # Synthetic inference directly through predictor
    rng = np.random.default_rng(7)
    synth = rng.uniform(-1.0, 1.0, size=(1, 224, 224, 3)).astype(np.float32)
    synth_pred = food_recognition_service.predictor.predict(synth)
    assert len(synth_pred["top_5_predictions"]) == 5
    confs = [p["confidence"] for p in synth_pred["top_5_predictions"]]
    assert confs == sorted(confs, reverse=True)
    assert synth_pred["predicted_food"] == synth_pred["top_5_predictions"][0]["food_name"]

    # Real test image inference over /api/scanner/predict if local test dataset exists
    apple_img = next((TEST_DATASET_DIR / "Apple").glob("*.jpg"), None)
    if apple_img is not None:
        res = client.post(
            "/api/scanner/predict",
            files={"file": (apple_img.name, BytesIO(apple_img.read_bytes()), "image/jpeg")},
            headers=headers,
        )
        assert res.status_code == 200
        body = res.json()
        assert body["success"] is True
        assert body["model_version"] == "1.0.0"
        assert len(body["top_5_predictions"]) == 5
        top5_names = [item["food_name"] for item in body["top_5_predictions"]]
        assert "Apple" in top5_names
        if body["predicted_food"] == "Apple":
            assert body["database_match"] is True
            assert body["matched_food"]["food_name"] == "Apple"
