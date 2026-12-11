"""
Reproducible Supabase Storage Download + LiteRT 512 MB Verification Script.

Usage:
  1. Test real private Supabase Storage download + LiteRT + portion + repeated requests:
       python backend/scripts/verify_supabase_and_linux.py --require-supabase
  2. Run inside a 512 MB Linux container (with or without Supabase secrets):
       python backend/scripts/verify_supabase_and_linux.py --repeats 25

Never logs or prints SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, or DATABASE_URL.
"""

from __future__ import annotations

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tempfile
import time


SCRIPT_PATH = Path(__file__).resolve()
BACKEND_DIR = SCRIPT_PATH.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
SAMPLE_IMAGE = PROJECT_ROOT / "ml" / "datasets" / "test" / "Idli" / "idli_0000.jpg"
DEFAULT_PKG_DIR = PROJECT_ROOT / "ml" / "optimization" / "v1.0.0" / "package"

PACKAGE_FILES = (
    "food_classifier_float16.tflite",
    "class_labels.json",
    "class_names.json",
    "model_metadata.json",
    "model_config.json",
    "optimized_model_manifest.json",
    "SHA256SUMS.txt",
)


def _get_rss_mb() -> tuple[float, float]:
    """Return (current_rss_mb, peak_rss_mb) using /proc on Linux or Win32 PSAPI."""
    proc_status = Path("/proc/self/status")
    if proc_status.exists():
        vm_rss = 0.0
        vm_hwm = 0.0
        for line in proc_status.read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                vm_rss = float(line.split()[1]) / 1024.0
            elif line.startswith("VmHWM:"):
                vm_hwm = float(line.split()[1]) / 1024.0
        return round(vm_rss, 2), round(vm_hwm, 2)

    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class _PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t),
            ]

        psapi = ctypes.WinDLL("psapi")
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_PMC),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        c = _PMC()
        c.cb = ctypes.sizeof(c)
        if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            mb = 1024.0 * 1024.0
            return round(c.WorkingSetSize / mb, 2), round(c.PeakWorkingSetSize / mb, 2)
    return 0.0, 0.0


def _get_cgroup_memory_mb() -> dict[str, float | None]:
    """Read Linux container cgroup v2/v1 memory limit and peak usage if available."""
    out: dict[str, float | None] = {"cgroup_limit_mb": None, "cgroup_peak_mb": None}
    mb = 1024.0 * 1024.0
    for limit_p, peak_p in (
        (Path("/sys/fs/cgroup/memory.max"), Path("/sys/fs/cgroup/memory.peak")),
        (
            Path("/sys/fs/cgroup/memory/memory.limit_in_bytes"),
            Path("/sys/fs/cgroup/memory/memory.max_usage_in_bytes"),
        ),
    ):
        if limit_p.exists():
            raw_l = limit_p.read_text(encoding="utf-8").strip()
            if raw_l.isdigit() and int(raw_l) < (1 << 50):
                out["cgroup_limit_mb"] = round(int(raw_l) / mb, 2)
        if peak_p.exists():
            raw_pk = peak_p.read_text(encoding="utf-8").strip()
            if raw_pk.isdigit():
                out["cgroup_peak_mb"] = round(int(raw_pk) / mb, 2)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-supabase", action="store_true")
    parser.add_argument("--require-linux-512mb-cgroup", action="store_true")
    parser.add_argument("--repeats", type=int, default=25)
    args = parser.parse_args()

    t_proc0 = time.perf_counter()
    rss_baseline, _ = _get_rss_mb()

    has_supabase_env = bool(os.getenv("SUPABASE_URL", "").strip()) and bool(
        os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    )
    if args.require_supabase and not has_supabase_env:
        print(
            "MISSING_CREDENTIALS: Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in your shell "
            "environment before running --require-supabase.",
            file=sys.stderr,
        )
        return 2

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_str:
        tmp_dir = Path(tmp_str)
        cache_dir = tmp_dir / "model_cache"
        db_file = tmp_dir / "verify_backend.db"

        os.environ["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
        os.environ["JWT_SECRET_KEY"] = "linux-ci-verification-secret-key-at-least-32-chars"
        os.environ["ENVIRONMENT"] = "development"
        os.environ["ML_MODELS_DIR"] = str(cache_dir)

        sys.path.insert(0, str(BACKEND_DIR))
        os.chdir(BACKEND_DIR)

        from alembic import command
        from alembic.config import Config
        from fastapi.testclient import TestClient
        import numpy as np
        from PIL import Image

        alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])
        command.upgrade(alembic_cfg, "head")

        from app.services.model_storage_service import (  # noqa: E402
            ModelStorageService,
            verify_local_package,
        )

        # Resolve model source: live Supabase Storage when credentials are present,
        # local package if present on disk, or lightweight 23-class TFLite fixture in clean CI checkout
        if has_supabase_env:
            storage = ModelStorageService()
            dl_res = storage.ensure_model_artifacts(target_dir=cache_dir)
            if not dl_res["ready"]:
                print(f"SUPABASE_DOWNLOAD_FAILED: {dl_res['error']}", file=sys.stderr)
                return 1
            for fname in PACKAGE_FILES:
                fpath = cache_dir / fname
                if not fpath.exists():
                    print(f"MISSING_DOWNLOADED_FILE: {fname}", file=sys.stderr)
                    return 1
            pkg_ok, pkg_err = verify_local_package(cache_dir)
            if not pkg_ok:
                print(f"PACKAGE_VERIFY_FAILED: {pkg_err}", file=sys.stderr)
                return 1
            manifest = json.loads((cache_dir / "optimized_model_manifest.json").read_text(encoding="utf-8"))
            print(
                json.dumps(
                    {
                        "supabase_download_verified": True,
                        "files_downloaded": dl_res["files_downloaded"],
                        "manifest_version": manifest["model_version"],
                        "model_filename": manifest["model_filename"],
                        "model_size_bytes": manifest["model_size_bytes"],
                        "model_sha256": manifest["model_sha256"],
                    },
                    indent=2,
                )
            )
            sample_source = "real_test_dataset" if SAMPLE_IMAGE.exists() else "synthetic_food_canvas"
        elif DEFAULT_PKG_DIR.exists():
            cache_dir.mkdir(parents=True, exist_ok=True)
            for fname in PACKAGE_FILES:
                (cache_dir / fname).write_bytes((DEFAULT_PKG_DIR / fname).read_bytes())
            sample_source = "real_test_dataset" if SAMPLE_IMAGE.exists() else "synthetic_food_canvas"
        else:
            from tests.tflite_fixture import build_litert_test_model_dir

            fixture_meta = PROJECT_ROOT / "ml" / "models"
            build_litert_test_model_dir(cache_dir, fixture_meta)
            sample_source = "synthetic_food_canvas"

        from app.main import app  # noqa: E402
        from app.services.food_recognition_service import food_recognition_service  # noqa: E402

        rss_deps, _ = _get_rss_mb()

        with TestClient(app) as client:
            rss_loaded, _ = _get_rss_mb()
            startup_sec = round(time.perf_counter() - t_proc0, 4)

            assert "tensorflow" not in sys.modules
            assert "sklearn" not in sys.modules
            assert food_recognition_service.predictor.is_loaded is True

            client.post(
                "/api/auth/register",
                json={
                    "full_name": "Linux Verifier",
                    "email": "verifier@example.com",
                    "password": "StrongPassword1!",
                    "confirm_password": "StrongPassword1!",
                },
            )
            tok = client.post(
                "/api/auth/login",
                json={"email": "verifier@example.com", "password": "StrongPassword1!"},
            ).json()["access_token"]
            client.cookies.clear()
            hdrs = {"Authorization": f"Bearer {tok}"}

            if SAMPLE_IMAGE.exists() and (has_supabase_env or DEFAULT_PKG_DIR.exists()):
                img_bytes = SAMPLE_IMAGE.read_bytes()
            else:
                # Realistic plated meal RGB image when gitignored ml/datasets/ is absent in CI
                arr = np.full((320, 320, 3), (45, 50, 55), dtype=np.uint8)
                arr[70:250, 70:250] = (238, 232, 218)
                buf = BytesIO()
                Image.fromarray(arr, mode="RGB").save(buf, format="JPEG")
                img_bytes = buf.getvalue()

            pred = client.post(
                "/api/scanner/predict",
                files={"file": ("meal.jpg", BytesIO(img_bytes), "image/jpeg")},
                headers=hdrs,
            )
            assert pred.status_code == 200, pred.text
            pdata = pred.json()
            assert len(pdata["top_5_predictions"]) == 5
            rss_after_predict, _ = _get_rss_mb()

            portion = client.post(
                "/api/scanner/analyze-portion",
                files={"file": ("meal.jpg", BytesIO(img_bytes), "image/jpeg")},
                headers=hdrs,
            )
            assert portion.status_code == 200, portion.text
            portion_data = portion.json()

            # Verify portion recalculation endpoint as well (use matched_food or fallback to Idli DB ID=1)
            recalc_food_id = (
                portion_data["matched_food"]["food_id"]
                if portion_data.get("matched_food")
                else (
                    portion_data["suggested_foods"][0]["food_id"]
                    if portion_data.get("suggested_foods")
                    else 1
                )
            )
            recalc = client.post(
                "/api/scanner/recalculate-portion",
                json={
                    "food_id": recalc_food_id,
                    "quantity_grams": 180.0,
                    "quantity_source": "user_confirmed",
                },
                headers=hdrs,
            )
            assert recalc.status_code == 200, recalc.text
            rss_after_portion, _ = _get_rss_mb()

            latencies: list[float] = []
            for _ in range(args.repeats):
                r = client.post(
                    "/api/scanner/predict",
                    files={"file": ("meal.jpg", BytesIO(img_bytes), "image/jpeg")},
                    headers=hdrs,
                )
                assert r.status_code == 200
                latencies.append(float(r.json()["latency_ms"]))

            rss_after_repeats, peak_rss = _get_rss_mb()
            cg = _get_cgroup_memory_mb()

            summary = {
                "platform": sys.platform,
                "verification_mode": (
                    "real_supabase_download" if has_supabase_env else "local_cache_or_fixture_only"
                ),
                "tensorflow_loaded": "tensorflow" in sys.modules,
                "sklearn_loaded": "sklearn" in sys.modules,
                "supabase_live_download": has_supabase_env,
                "sample_source": sample_source,
                "predicted_food": pdata["predicted_food"],
                "confidence": pdata["confidence"],
                "top5": [x["food_name"] for x in pdata["top_5_predictions"]],
                "portion_estimated_grams": portion_data["portion"]["estimated_grams"],
                "recalculated_180g_calories": recalc.json()["calories"],
                "startup_seconds": startup_sec,
                "rss_baseline_mb": rss_baseline,
                "rss_after_deps_mb": rss_deps,
                "rss_after_model_load_mb": rss_loaded,
                "rss_after_predict_mb": rss_after_predict,
                "rss_after_portion_mb": rss_after_portion,
                "rss_after_repeats_mb": rss_after_repeats,
                "peak_rss_mb": peak_rss,
                "avg_inference_latency_ms": round(sum(latencies) / len(latencies), 2),
                **cg,
            }
            print(json.dumps(summary, indent=2))

            if args.require_linux_512mb_cgroup:
                if not sys.platform.startswith("linux"):
                    print("CGROUP_CHECK_FAILED: --require-linux-512mb-cgroup requires Linux.", file=sys.stderr)
                    return 1
                if cg["cgroup_limit_mb"] is None or cg["cgroup_limit_mb"] > 512.0:
                    print(
                        f"CGROUP_LIMIT_NOT_ENFORCED: cgroup_limit_mb={cg['cgroup_limit_mb']} (expected <= 512 MB).",
                        file=sys.stderr,
                    )
                    return 1
                if cg["cgroup_peak_mb"] is None or cg["cgroup_peak_mb"] >= 512.0:
                    print(
                        f"MEMORY_LIMIT_EXCEEDED: cgroup_peak_mb={cg['cgroup_peak_mb']} (must be < 512 MB).",
                        file=sys.stderr,
                    )
                    return 1

            if cg["cgroup_peak_mb"] is not None and cg["cgroup_peak_mb"] >= 512.0:
                print("MEMORY_LIMIT_EXCEEDED: cgroup peak >= 512 MB", file=sys.stderr)
                return 1
            if peak_rss >= 512.0:
                print("MEMORY_LIMIT_EXCEEDED: process Peak RSS >= 512 MB", file=sys.stderr)
                return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
