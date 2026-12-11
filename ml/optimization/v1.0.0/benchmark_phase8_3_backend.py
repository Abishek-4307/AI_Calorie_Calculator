"""
Phase 8.3 Step 10: Full FastAPI + LiteRT Production Backend Memory & Latency Benchmark.

Runs the complete NutriPulse FastAPI `app.main:app` (all routers, SQLAlchemy, Pydantic,
Argon2/Passlib, PyJWT, OpenCV, Pillow, NumPy, HTTPX, ModelStorageService, LiteRT) in a
fresh isolated TensorFlow-free OS process against an isolated SQLite DB, measuring:
  - Baseline process RSS
  - FastAPI + backend dependencies import RSS
  - LiteRT Float16 model loading RSS
  - Peak inference RSS across /api/scanner/predict + /api/scanner/analyze-portion
  - Cold startup duration and warm single-image prediction latency
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time


OPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = OPT_DIR.parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
SAMPLE_IMAGE = PROJECT_ROOT / "ml" / "datasets" / "test" / "Idli" / "idli_0000.jpg"
REPORT_OUT = OPT_DIR / "reports" / "phase8_3_backend_benchmark.json"


class _PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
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


def get_rss_mb() -> tuple[float, float, float]:
    if sys.platform == "win32":
        psapi = ctypes.WinDLL("psapi")
        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS_EX),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        counters = _PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = ctypes.sizeof(counters)
        if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            mb = 1024.0 * 1024.0
            return (
                round(counters.WorkingSetSize / mb, 2),
                round(counters.PeakWorkingSetSize / mb, 2),
                round(counters.PrivateUsage / mb, 2),
            )
    proc_status = Path("/proc/self/status")
    if proc_status.exists():
        vm_rss = 0.0
        vm_hwm = 0.0
        for line in proc_status.read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                vm_rss = float(line.split()[1]) / 1024.0
            elif line.startswith("VmHWM:"):
                vm_hwm = float(line.split()[1]) / 1024.0
        return round(vm_rss, 2), round(vm_hwm, 2), round(vm_rss, 2)
    return 0.0, 0.0, 0.0


def _worker(runs: int) -> None:
    t_proc0 = time.perf_counter()
    rss_baseline, _, _ = get_rss_mb()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        db_path = Path(td) / "bench_phase8_3.db"
        test_url = f"sqlite:///{db_path.as_posix()}"
        os.environ["DATABASE_URL"] = test_url
        os.environ["JWT_SECRET_KEY"] = "benchmark-secret-key-at-least-32-chars"
        os.environ["ENVIRONMENT"] = "development"

        sys.path.insert(0, str(BACKEND_DIR))
        os.chdir(BACKEND_DIR)

        from alembic import command
        from alembic.config import Config
        from fastapi.testclient import TestClient
        import numpy as np

        alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", test_url)
        command.upgrade(alembic_cfg, "head")

        from app.main import app  # noqa: E402
        from app.services.food_recognition_service import food_recognition_service  # noqa: E402

        rss_after_runtime_app_import, _, _ = get_rss_mb()

        with TestClient(app) as client:
            rss_after_model_load, _, _ = get_rss_mb()
            cold_startup_sec = round(time.perf_counter() - t_proc0, 4)

            assert "tensorflow" not in sys.modules, "TensorFlow must NOT be loaded in production runtime"
            assert "sklearn" not in sys.modules, "scikit-learn must NOT be loaded in production runtime"
            assert food_recognition_service.predictor.is_loaded is True

            client.post(
                "/api/auth/register",
                json={
                    "full_name": "Bench User",
                    "email": "bench@example.com",
                    "password": "StrongPass1",
                    "confirm_password": "StrongPass1",
                },
            )
            token = client.post(
                "/api/auth/login",
                json={"email": "bench@example.com", "password": "StrongPass1"},
            ).json()["access_token"]
            client.cookies.clear()
            headers = {"Authorization": f"Bearer {token}"}

            img_bytes = SAMPLE_IMAGE.read_bytes()
            # Warmup inference + portion request
            w_res = client.post(
                "/api/scanner/predict",
                files={"file": ("idli.jpg", BytesIO(img_bytes), "image/jpeg")},
                headers=headers,
            )
            assert w_res.status_code == 200
            p_res = client.post(
                "/api/scanner/analyze-portion",
                files={"file": ("idli.jpg", BytesIO(img_bytes), "image/jpeg")},
                headers=headers,
            )
            assert p_res.status_code == 200

            e2e_latencies_ms: list[float] = []
            model_latencies_ms: list[float] = []
            for _ in range(runs):
                t0 = time.perf_counter()
                r = client.post(
                    "/api/scanner/predict",
                    files={"file": ("idli.jpg", BytesIO(img_bytes), "image/jpeg")},
                    headers=headers,
                )
                e2e_latencies_ms.append((time.perf_counter() - t0) * 1000.0)
                assert r.status_code == 200
                model_latencies_ms.append(float(r.json()["latency_ms"]))

            rss_after_infer, peak_rss_mb, private_mb = get_rss_mb()

            payload = {
                "benchmarked_at_utc": datetime.now(timezone.utc).isoformat(),
                "platform": f"{platform.system()} {platform.release()}",
                "python_executable": sys.executable,
                "tensorflow_loaded": "tensorflow" in sys.modules,
                "sklearn_loaded": "sklearn" in sys.modules,
                "model_load_time_seconds": food_recognition_service.predictor.load_time_seconds,
                "cold_startup_seconds": cold_startup_sec,
                "rss_baseline_mb": rss_baseline,
                "rss_after_runtime_and_fastapi_import_mb": rss_after_runtime_app_import,
                "rss_after_model_load_mb": rss_after_model_load,
                "rss_after_inference_mb": rss_after_infer,
                "peak_inference_rss_mb": peak_rss_mb,
                "private_bytes_mb": private_mb,
                "warm_model_latency_ms": round(float(np.mean(model_latencies_ms)), 2),
                "warm_e2e_http_predict_latency_ms": round(float(np.mean(e2e_latencies_ms)), 2),
                "p95_e2e_http_predict_latency_ms": round(float(np.percentile(e2e_latencies_ms, 95)), 2),
                "under_512mb_limit": peak_rss_mb < 512.0,
                "under_450mb_safety_target": peak_rss_mb <= 450.0,
                "render_linux_caveat": (
                    "Measured locally on Windows 11 inside a TensorFlow-free FastAPI + LiteRT process; "
                    "Linux Render container RSS must be verified after Phase 8.4 deployment."
                ),
            }
            print("__BACKEND_BENCH__" + json.dumps(payload))


def main(py_exe: str, runs: int) -> None:
    proc = subprocess.run(
        [py_exe, str(Path(__file__).resolve()), "--worker", "--runs", str(runs)],
        capture_output=True,
        text=True,
        check=True,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("__BACKEND_BENCH__"):
            data = json.loads(line[len("__BACKEND_BENCH__"):])
            REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
            REPORT_OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
            print(json.dumps(data, indent=2))
            return
    raise RuntimeError(f"Benchmark output missing:\n{proc.stdout}\n{proc.stderr}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--py", type=str, default=sys.executable)
    parser.add_argument("--runs", type=int, default=15)
    args = parser.parse_args()
    if args.worker:
        _worker(args.runs)
    else:
        main(args.py, args.runs)
