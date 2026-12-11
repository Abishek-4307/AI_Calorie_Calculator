"""
Phase 8.3 Comprehensive Tests:
  A. Valid local cache (skips download, runs LiteRT inference)
  B. Missing model downloads from private storage mock, verifies SHA-256, loads cleanly
  C. Corrupted download (SHA-256 mismatch) rejected, AI unavailable (503)
  D. Missing credentials degrade safely, non-AI endpoints stay healthy
  E. Interrupted download cleans up .part files, refuses partial artifacts
  F. Startup loads once and reuses same LiteRT interpreter across requests
  G. Real test-set images (Apple, Idli, Dosa, Rice) via real Float16 LiteRT package
  H. End-to-end scanner status, classes, predict, analyze-portion, recalculate-portion & diary
"""

from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
import shutil

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import httpx
from PIL import Image
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.config import BASE_DIR, ML_MODELS_DIR, PROJECT_ROOT
from app.database import get_db
from app.main import app
from app.services.food_recognition_service import FoodRecognitionService, food_recognition_service
from app.services.model_storage_service import ModelStorageService


_LOCAL_PKG_DIR = PROJECT_ROOT / "ml" / "optimization" / "v1.0.0" / "package"
REAL_PACKAGE_DIR = _LOCAL_PKG_DIR if _LOCAL_PKG_DIR.exists() else ML_MODELS_DIR
TEST_DATASET_DIR = PROJECT_ROOT / "ml" / "datasets" / "test"


def _sample_image_bytes(food_name: str = "Idli") -> bytes:
    if TEST_DATASET_DIR.exists():
        sample = next((TEST_DATASET_DIR / food_name).glob("*.jpg"), None)
        if sample is not None:
            return sample.read_bytes()
    buf = BytesIO()
    Image.new("RGB", (240, 240), (235, 225, 210)).save(buf, format="JPEG")
    return buf.getvalue()
PACKAGE_FILENAMES = (
    "food_classifier_float16.tflite",
    "class_labels.json",
    "class_names.json",
    "model_metadata.json",
    "model_config.json",
    "optimized_model_manifest.json",
    "SHA256SUMS.txt",
)


@pytest.fixture()
def isolated_db_client(tmp_path: Path):
    db_file = tmp_path / "test_phase8_3.db"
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
    food_recognition_service.initialize(ML_MODELS_DIR, bootstrap_storage=False)


def _auth_headers(client: TestClient, email: str = "phase83@example.com") -> dict[str, str]:
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Phase83 User",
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


def test_a_valid_local_cache_skips_download(tmp_path: Path):
    cache_dir = tmp_path / "cached_pkg"
    cache_dir.mkdir()
    for fname in PACKAGE_FILENAMES:
        shutil.copy2(REAL_PACKAGE_DIR / fname, cache_dir / fname)

    def fail_if_called(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("HTTP download should not be called when local cache is valid")

    storage = ModelStorageService(
        supabase_url="https://example.supabase.co",
        service_role_key="super-secret-key",
    )
    with httpx.Client(transport=httpx.MockTransport(fail_if_called)) as mock_client:
        res = storage.ensure_model_artifacts(target_dir=cache_dir, http_client=mock_client)

    assert res["ready"] is True
    assert res["cache_hit"] is True
    assert res["downloaded"] is False
    assert res["source"] == "local_cache"


def test_b_missing_model_downloads_verifies_and_loads(tmp_path: Path):
    target_dir = tmp_path / "downloaded_pkg"
    file_bytes = {fname: (REAL_PACKAGE_DIR / fname).read_bytes() for fname in PACKAGE_FILENAMES}
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("Authorization") == "Bearer secret-role-token"
        assert request.headers.get("apikey") == "secret-role-token"
        seen_urls.append(str(request.url))
        fname = request.url.path.rsplit("/", 1)[-1]
        if fname in file_bytes:
            return httpx.Response(200, content=file_bytes[fname])
        return httpx.Response(404)

    storage = ModelStorageService(
        supabase_url="https://mockproj.supabase.co",
        service_role_key="secret-role-token",
        bucket="ml-models",
        prefix="v1.0.0",
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as mock_client:
        res = storage.ensure_model_artifacts(target_dir=target_dir, http_client=mock_client)

    assert res["ready"] is True
    assert res["downloaded"] is True
    assert res["source"] == "supabase_storage"
    assert len(res["files_downloaded"]) == len(PACKAGE_FILENAMES)
    assert all("/storage/v1/object/authenticated/ml-models/v1.0.0/" in u for u in seen_urls)
    assert list(target_dir.glob("*.part")) == []

    svc = FoodRecognitionService(models_dir=target_dir)
    svc.initialize(target_dir, bootstrap_storage=False)
    assert svc.predictor.is_loaded is True
    assert svc.predictor.smoke_test_passed is True
    assert svc.predictor.integrity_status == "verified"


def test_c_corrupted_download_rejected_and_marks_ai_unavailable(isolated_db_client):
    client, tmp_path = isolated_db_client
    headers = _auth_headers(client, "corrupt@example.com")
    target_dir = tmp_path / "corrupt_dl"
    file_bytes = {fname: (REAL_PACKAGE_DIR / fname).read_bytes() for fname in PACKAGE_FILENAMES}

    bad_tflite = bytearray(file_bytes["food_classifier_float16.tflite"])
    bad_tflite[len(bad_tflite) // 2] ^= 0xFF
    file_bytes["food_classifier_float16.tflite"] = bytes(bad_tflite)

    def handler(request: httpx.Request) -> httpx.Response:
        fname = request.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, content=file_bytes[fname])

    storage = ModelStorageService(
        supabase_url="https://mockproj.supabase.co",
        service_role_key="secret-role-token",
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as mock_client:
        res = storage.ensure_model_artifacts(target_dir=target_dir, http_client=mock_client)

    assert res["ready"] is False
    assert res["downloaded"] is False
    assert "SHA-256" in (res["error"] or "")
    assert not (target_dir / "food_classifier_float16.tflite").exists()
    assert list(target_dir.glob(".*")) == []

    # Wire failed state into service and verify 503 + zero secret leak
    food_recognition_service.initialize(target_dir, bootstrap_storage=False)
    st = client.get("/api/scanner/status").json()
    assert st["ai_available"] is False
    assert st["integrity_status"] == "failed"
    assert "secret-role-token" not in json.dumps(st)

    img = _sample_image_bytes("Idli")
    pred = client.post(
        "/api/scanner/predict",
        files={"file": ("idli.jpg", BytesIO(img), "image/jpeg")},
        headers=headers,
    )
    assert pred.status_code == 503


def test_d_missing_credentials_graceful_fallback(isolated_db_client):
    client, tmp_path = isolated_db_client
    headers = _auth_headers(client, "nocreds@example.com")
    empty_dir = tmp_path / "empty_cache"
    empty_dir.mkdir()

    storage = ModelStorageService(supabase_url="", service_role_key="")
    res = storage.ensure_model_artifacts(target_dir=empty_dir)
    assert res["ready"] is False
    assert res["source"] == "credentials_missing"

    food_recognition_service.initialize(empty_dir, bootstrap_storage=False)
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["ai_model_loaded"] is False

    # Non-AI endpoints remain fully operational
    foods = client.get("/api/foods", headers=headers)
    assert foods.status_code == 200
    assert foods.json()["total"] >= 100
    assert len(foods.json()["foods"]) >= 1

    # AI prediction cleanly returns 503
    sample_img = _sample_image_bytes("Idli")
    pred = client.post(
        "/api/scanner/predict",
        files={"file": ("idli.jpg", BytesIO(sample_img), "image/jpeg")},
        headers=headers,
    )
    assert pred.status_code == 503


def test_e_interrupted_download_cleans_part_files(tmp_path: Path):
    target_dir = tmp_path / "interrupted_dl"
    file_bytes = {fname: (REAL_PACKAGE_DIR / fname).read_bytes() for fname in PACKAGE_FILENAMES}

    class InterruptedStream(httpx.SyncByteStream):
        def __init__(self, partial: bytes):
            self._partial = partial

        def __iter__(self):
            yield self._partial[:1024]
            raise httpx.ReadTimeout("Simulated mid-stream network drop")

    def handler(request: httpx.Request) -> httpx.Response:
        fname = request.url.path.rsplit("/", 1)[-1]
        if fname == "food_classifier_float16.tflite":
            return httpx.Response(200, stream=InterruptedStream(file_bytes[fname]))
        return httpx.Response(200, content=file_bytes[fname])

    storage = ModelStorageService(
        supabase_url="https://mockproj.supabase.co",
        service_role_key="secret-role-token",
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as mock_client:
        res = storage.ensure_model_artifacts(target_dir=target_dir, http_client=mock_client)

    assert res["ready"] is False
    assert not (target_dir / "food_classifier_float16.tflite").exists()
    assert list(target_dir.glob("*.part")) == []
    assert [p for p in target_dir.iterdir() if p.name.endswith(".part")] == []


def test_f_g_h_startup_singleton_real_images_and_scanner_pipeline(
    isolated_db_client,
    monkeypatch,
):
    client, _tmp = isolated_db_client
    headers = _auth_headers(client, "e2e83@example.com")

    food_recognition_service.initialize(REAL_PACKAGE_DIR)
    pred_instance = food_recognition_service.predictor
    interp_instance = pred_instance._interpreter
    assert pred_instance.is_loaded is True
    assert pred_instance.smoke_test_passed is True

    # Calling initialize() again without args reuses singleton
    food_recognition_service.initialize()
    assert food_recognition_service.predictor is pred_instance
    assert food_recognition_service.predictor._interpreter is interp_instance

    # Storage bootstrap must never execute during prediction requests
    def forbid_storage(*_args, **_kwargs):
        raise AssertionError("ModelStorageService must never run during predict requests")

    monkeypatch.setattr(
        "app.services.model_storage_service.ModelStorageService.ensure_model_artifacts",
        forbid_storage,
    )

    # H1. Status & classes
    status_data = client.get("/api/scanner/status").json()
    assert status_data["ai_available"] is True
    assert status_data["model_loaded"] is True
    assert status_data["model_version"] == "1.0.0"
    assert status_data["num_classes"] == 23
    assert status_data["integrity_status"] == "verified"

    classes_data = client.get("/api/scanner/classes").json()
    assert classes_data["count"] == 23

    # G. Real test-set images: Apple, Idli, Dosa, Rice (or valid synthetic plated image if dataset absent in CI)
    if TEST_DATASET_DIR.exists():
        test_targets = [
            ("Apple", TEST_DATASET_DIR / "Apple"),
            ("Idli", TEST_DATASET_DIR / "Idli"),
            ("Dosa", TEST_DATASET_DIR / "Dosa"),
            ("Rice", TEST_DATASET_DIR / "Rice"),
        ]
        real_preds = {}
        for expected_cls, folder in test_targets:
            sample = next(folder.glob("*.jpg"))
            res = client.post(
                "/api/scanner/predict",
                files={"file": (sample.name, BytesIO(sample.read_bytes()), "image/jpeg")},
                headers=headers,
            )
            assert res.status_code == 200
            body = res.json()
            assert len(body["top_5_predictions"]) == 5
            top5 = [x["food_name"] for x in body["top_5_predictions"]]
            assert expected_cls in top5, f"Expected {expected_cls} in Top-5, got {top5}"
            real_preds[expected_cls] = body

        assert real_preds["Idli"]["predicted_food"] == "Idli"
        assert real_preds["Apple"]["predicted_food"] == "Apple"
    else:
        res = client.post(
            "/api/scanner/predict",
            files={"file": ("meal.jpg", BytesIO(_sample_image_bytes("Idli")), "image/jpeg")},
            headers=headers,
        )
        assert res.status_code == 200
        assert len(res.json()["top_5_predictions"]) == 5

    assert food_recognition_service.predictor._interpreter is interp_instance

    # H2. Portion estimation, recalculation, and Food Diary logging
    idli_bytes = _sample_image_bytes("Idli")
    portion_res = client.post(
        "/api/scanner/analyze-portion",
        files={"file": ("idli.jpg", BytesIO(idli_bytes), "image/jpeg")},
        headers=headers,
    )
    assert portion_res.status_code == 200
    pdata = portion_res.json()
    if pdata.get("matched_food"):
        target_food_id = pdata["matched_food"]["food_id"]
    elif pdata.get("suggested_foods"):
        target_food_id = pdata["suggested_foods"][0]["food_id"]
    else:
        foods_lookup = client.get("/api/foods?q=Idli", headers=headers).json()["foods"]
        target_food_id = foods_lookup[0]["food_id"]

    recalc = client.post(
        "/api/scanner/recalculate-portion",
        json={
            "food_id": target_food_id,
            "quantity_grams": 150.0,
            "quantity_source": "user_confirmed",
        },
        headers=headers,
    )
    assert recalc.status_code == 200
    assert recalc.json()["quantity_grams"] == 150.0

    diary_res = client.post(
        "/api/diary",
        json={
            "food_id": target_food_id,
            "meal_type": "Breakfast",
            "quantity_grams": 150.0,
            "source": "ai_food_scanner",
        },
        headers=headers,
    )
    assert diary_res.status_code in (200, 201)
    assert diary_res.json()["source"] == "ai_food_scanner"
