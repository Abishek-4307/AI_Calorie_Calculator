"""
Phase 8 AI Food Image Recognition tests covering:
- /api/scanner/status and /api/scanner/classes
- Unloaded model 503 safety behavior (no fake AI predictions, no path leakage)
- Real Keras .keras model serialization, startup loading, and reload persistence
- JPG, PNG, and WEBP image validation, preprocessing, and temp file cleanup
- Corrupted, undersized, invalid MIME/extension, and oversized (>5 MB) rejection
- Top-5 predictions, low-confidence handling, unsupported DB class manual fallback
- Phase 7 PostgreSQL food matching & nutrition retrieval
- Dataset leakage check & test-set evaluation metrics pipeline
"""

from io import BytesIO
import json
from pathlib import Path
import shutil

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
import tensorflow as tf

from ai.prediction import FoodModelPredictor
from ai.training.dataset_loader import verify_no_data_leakage
from ai.training.evaluate import evaluate_model
from app.config import BASE_DIR, UPLOAD_DIR
from app.database import get_db
from app.main import app
from app.services.food_recognition_service import food_recognition_service


DEFAULT_MODELS_DIR = BASE_DIR / "ai" / "models"


def _make_solid_image_bytes(
    rgb: tuple[int, int, int],
    fmt: str = "PNG",
    size: tuple[int, int] = (240, 240),
) -> bytes:
    buf = BytesIO()
    Image.new("RGB", size, color=rgb).save(buf, format=fmt)
    return buf.getvalue()


def _build_real_keras_test_model_dir(target_dir: Path) -> Path:
    """
    Create a lightweight real Keras .keras classifier (matching the 20 classes)
    in `target_dir` so tests exercise real TensorFlow model loading and inference.
    """
    target_dir.mkdir(parents=True, exist_ok=True)
    class_names = json.loads((DEFAULT_MODELS_DIR / "class_names.json").read_text(encoding="utf-8"))
    config = json.loads((DEFAULT_MODELS_DIR / "model_config.json").read_text(encoding="utf-8"))

    inputs = tf.keras.Input(shape=(224, 224, 3))
    pooled = tf.keras.layers.GlobalAveragePooling2D()(inputs)
    dense = tf.keras.layers.Dense(len(class_names), activation="softmax", name="food_head")
    outputs = dense(pooled)
    model = tf.keras.Model(inputs, outputs, name="Test_Food_Classifier")

    weights = np.zeros((3, len(class_names)), dtype=np.float32)
    biases = np.full((len(class_names),), -10.0, dtype=np.float32)

    prototypes = {
        class_names.index("Idli"): np.array([1.0, 0.0, 0.0], dtype=np.float32),
        class_names.index("Dosa"): np.array([0.0, 1.0, 0.0], dtype=np.float32),
        class_names.index("White Rice"): np.array([0.0, 0.0, 1.0], dtype=np.float32),
        class_names.index("Chicken"): np.array([0.0, -1.0, 0.0], dtype=np.float32),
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
def phase8_client(tmp_path: Path):
    db_file = tmp_path / "test_phase8.db"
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


def _auth_headers(client: TestClient, email: str = "scanner@example.com") -> dict[str, str]:
    reg_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Scanner User",
            "email": email,
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
        },
    )
    assert reg_res.status_code in (200, 201), reg_res.text
    login_res = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPass1"},
    )
    assert login_res.status_code == 200, login_res.text
    login = login_res.json()
    client.cookies.clear()
    return {"Authorization": f"Bearer {login['access_token']}"}


def test_scanner_unloaded_model_returns_503_without_fake_predictions(phase8_client):
    client, tmp_path = phase8_client
    headers = _auth_headers(client)

    empty_models = tmp_path / "empty_models"
    empty_models.mkdir()
    shutil.copy(DEFAULT_MODELS_DIR / "class_names.json", empty_models / "class_names.json")
    shutil.copy(DEFAULT_MODELS_DIR / "model_config.json", empty_models / "model_config.json")
    food_recognition_service.initialize(empty_models)

    status_res = client.get("/api/scanner/status")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["model_loaded"] is False
    assert status_data["supported_class_count"] == 20
    # Ensure internal filesystem paths are never exposed
    assert str(tmp_path) not in json.dumps(status_data)

    classes_res = client.get("/api/scanner/classes")
    assert classes_res.status_code == 200
    assert classes_res.json()["count"] == 20
    assert classes_res.json()["model_loaded"] is False

    # Unauthenticated predict blocked (401)
    img_bytes = _make_solid_image_bytes((255, 128, 128), "PNG")
    assert (
        client.post(
            "/api/scanner/predict",
            files={"file": ("idli.png", BytesIO(img_bytes), "image/png")},
        ).status_code
        == 401
    )

    # Authenticated predict cleanly rejects with 503 instead of returning fake predictions
    pred_res = client.post(
        "/api/scanner/predict",
        files={"file": ("idli.png", BytesIO(img_bytes), "image/png")},
        headers=headers,
    )
    assert pred_res.status_code == 503
    assert list(UPLOAD_DIR.glob("scan_*")) == []


def test_scanner_real_model_predictions_formats_errors_and_db_matching(phase8_client):
    client, tmp_path = phase8_client
    headers = _auth_headers(client)

    models_dir = _build_real_keras_test_model_dir(tmp_path / "trained_models")
    food_recognition_service.initialize(models_dir)

    # Verify status reports loaded model
    status_data = client.get("/api/scanner/status").json()
    assert status_data["model_loaded"] is True
    assert status_data["supported_class_count"] == 20

    # 1. Idli JPG prediction -> matches PostgreSQL Idli
    idli_jpg = _make_solid_image_bytes((255, 128, 128), "JPEG")
    res_idli = client.post(
        "/api/scanner/predict",
        files={"file": ("idli.jpg", BytesIO(idli_jpg), "image/jpeg")},
        headers=headers,
    )
    assert res_idli.status_code == 200
    d_idli = res_idli.json()
    assert d_idli["predicted_food"] == "Idli"
    assert d_idli["confidence"] >= 0.90
    assert d_idli["low_confidence"] is False
    assert len(d_idli["alternatives"]) == 4  # Top-5 total (1 + 4)
    assert d_idli["database_match"] is True
    assert d_idli["matched_food"]["food_name"] == "Idli"
    assert d_idli["matched_food"]["calories"] > 0

    # 2. Dosa PNG prediction -> matches PostgreSQL Dosa
    dosa_png = _make_solid_image_bytes((128, 255, 128), "PNG")
    res_dosa = client.post(
        "/api/scanner/predict",
        files={"file": ("dosa.png", BytesIO(dosa_png), "image/png")},
        headers=headers,
    )
    assert res_dosa.status_code == 200
    assert res_dosa.json()["predicted_food"] == "Dosa"
    assert res_dosa.json()["matched_food"]["food_name"] == "Dosa"

    # 3. White Rice WEBP prediction -> verifies WEBP support & DB match
    rice_webp = _make_solid_image_bytes((128, 128, 255), "WEBP")
    res_rice = client.post(
        "/api/scanner/predict",
        files={"file": ("white_rice.webp", BytesIO(rice_webp), "image/webp")},
        headers=headers,
    )
    assert res_rice.status_code == 200
    assert res_rice.json()["predicted_food"] == "White Rice"
    assert res_rice.json()["matched_food"]["food_name"] == "White Rice"

    # 4. Partial DB class ("Chicken") -> returns candidate suggestions without inventing values
    chicken_png = _make_solid_image_bytes((128, 0, 128), "PNG")
    res_chicken = client.post(
        "/api/scanner/predict",
        files={"file": ("chicken.png", BytesIO(chicken_png), "image/png")},
        headers=headers,
    )
    assert res_chicken.status_code == 200
    d_chk = res_chicken.json()
    assert d_chk["predicted_food"] == "Chicken"
    assert d_chk["database_match"] is False
    assert d_chk["matched_food"] is None
    assert len(d_chk["suggested_foods"]) >= 1

    # 5. Unsupported DB class ("Pizza") -> database_match=False, manual fallback prompt
    pizza_png = _make_solid_image_bytes((0, 128, 128), "PNG")
    res_pizza = client.post(
        "/api/scanner/predict",
        files={"file": ("pizza.png", BytesIO(pizza_png), "image/png")},
        headers=headers,
    )
    assert res_pizza.status_code == 200
    d_piz = res_pizza.json()
    assert d_piz["predicted_food"] == "Pizza"
    assert d_piz["database_match"] is False
    assert d_piz["matched_food"] is None
    assert "manually" in d_piz["message"].lower()

    # 6. Low-confidence ambiguous gray image -> low_confidence=True
    gray_png = _make_solid_image_bytes((128, 128, 128), "PNG")
    res_low = client.post(
        "/api/scanner/predict",
        files={"file": ("ambiguous.png", BytesIO(gray_png), "image/png")},
        headers=headers,
    )
    assert res_low.status_code == 200
    assert res_low.json()["low_confidence"] is True
    assert res_low.json()["confidence"] < 0.60

    # 7. Corrupted image -> 400
    res_corrupt = client.post(
        "/api/scanner/predict",
        files={"file": ("broken.jpg", BytesIO(b"not-a-valid-jpeg-stream"), "image/jpeg")},
        headers=headers,
    )
    assert res_corrupt.status_code == 400

    # 8. Invalid file type -> 400
    res_invalid = client.post(
        "/api/scanner/predict",
        files={"file": ("notes.txt", BytesIO(b"hello world"), "text/plain")},
        headers=headers,
    )
    assert res_invalid.status_code == 400

    # 9. Tiny dimensions (<32x32) -> 400
    tiny_png = _make_solid_image_bytes((255, 128, 128), "PNG", size=(16, 16))
    res_tiny = client.post(
        "/api/scanner/predict",
        files={"file": ("tiny.png", BytesIO(tiny_png), "image/png")},
        headers=headers,
    )
    assert res_tiny.status_code == 400

    # 10. Oversized (> 5 MB) -> 413
    oversized = BytesIO(b"0" * (5 * 1024 * 1024 + 1024))
    res_big = client.post(
        "/api/scanner/predict",
        files={"file": ("huge.jpg", oversized, "image/jpeg")},
        headers=headers,
    )
    assert res_big.status_code == 413

    # 11. Temp uploaded images must always be cleaned up after inference/errors
    assert list(UPLOAD_DIR.glob("scan_*")) == []

    # 12. Simulate backend restart: fresh FoodModelPredictor loads persisted .keras model cleanly
    reloaded = FoodModelPredictor(models_dir=models_dir)
    assert reloaded.is_loaded is True
    assert len(reloaded.class_names) == 20


def test_dataset_leakage_guard_and_evaluation_pipeline(tmp_path: Path):
    models_dir = _build_real_keras_test_model_dir(tmp_path / "models")
    class_names = json.loads((models_dir / "class_names.json").read_text(encoding="utf-8"))

    # Create clean train / validation / test splits for all 20 classes (unique pixel signatures per split)
    dataset_dir = tmp_path / "dataset"
    for split_idx, split in enumerate(("train", "validation", "test")):
        for cls_idx, cls_name in enumerate(class_names):
            cls_dir = dataset_dir / split / cls_name
            cls_dir.mkdir(parents=True, exist_ok=True)
            if cls_name == "Idli":
                color = (255, 128 + split_idx, 128)
            elif cls_name == "Dosa":
                color = (128, 255 - split_idx, 128)
            elif cls_name == "White Rice":
                color = (128, 128, 255 - split_idx)
            else:
                color = ((cls_idx * 11 + split_idx) % 250, 128, 128)
            (cls_dir / f"sample_{split_idx}_{cls_idx}.png").write_bytes(
                _make_solid_image_bytes(color, "PNG", size=(64, 64))
            )

    counts = verify_no_data_leakage(dataset_dir)
    assert counts["train"] == 20
    assert counts["validation"] == 20
    assert counts["test"] == 20

    report = evaluate_model(
        model_path=models_dir / "food_classifier.keras",
        test_dataset_dir=dataset_dir / "test",
        class_names_path=models_dir / "class_names.json",
        output_report_path=models_dir / "evaluation_report.json",
        batch_size=10,
    )
    assert report["test_samples"] == 20
    assert 0.0 <= report["test_accuracy"] <= 1.0
    assert len(report["confusion_matrix"]) == 20
    assert report["avg_prediction_latency_ms"] >= 0.0
    assert (models_dir / "evaluation_report.json").exists()

    # Copy exact train image into test split and verify leakage detector catches it
    leaked_src = next((dataset_dir / "train" / "Idli").glob("*.png"))
    shutil.copy(leaked_src, dataset_dir / "test" / "Idli" / "leaked.png")
    with pytest.raises(ValueError, match="Data leakage detected"):
        verify_no_data_leakage(dataset_dir)

