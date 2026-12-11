"""
Phase 8.2 Step 5: Isolated-Process Memory (RSS) & Inference Latency Benchmark.

Launches each runtime + model candidate in a fresh isolated OS subprocess to measure
accurate cold-start memory without allocator carryover:
  1. Before runtime init (base Python)
  2. After backend dependencies imported (FastAPI, Uvicorn, SQLAlchemy, Pydantic, NumPy, OpenCV, Pillow)
  3. After ML runtime imported (TensorFlow vs standalone ai-edge-litert)
  4. After model load & tensor allocation
  5. Peak RSS & working set across preprocessing + inference + OpenCV segmentation check

Outputs:
  - reports/memory_benchmark.json
  - reports/inference_benchmark.json
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time


OPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = OPT_DIR.parents[2]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
OPT_MODELS_DIR = OPT_DIR / "models"
REPORTS_DIR = OPT_DIR / "reports"
SAMPLE_IMAGE = PROJECT_ROOT / "ml" / "datasets" / "test" / "Idli" / "idli_0000.jpg"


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


def get_process_memory_mb() -> tuple[float, float, float]:
    """Return (working_set_mb, peak_working_set_mb, private_bytes_mb)."""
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
        h_proc = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(counters), counters.cb):
            mb = 1024.0 * 1024.0
            return (
                round(counters.WorkingSetSize / mb, 2),
                round(counters.PeakWorkingSetSize / mb, 2),
                round(counters.PrivateUsage / mb, 2),
            )
    # Linux / POSIX fallback via /proc/self/status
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


def _run_worker(mode: str, model_path_str: str, runs: int) -> None:
    t_proc0 = time.perf_counter()
    rss0, _, _ = get_process_memory_mb()

    # Import representative FastAPI backend dependencies cleanly
    import cv2  # noqa: F401
    import fastapi  # noqa: F401
    import numpy as np
    from PIL import Image, ImageOps
    import pydantic  # noqa: F401
    import sqlalchemy  # noqa: F401
    import uvicorn  # noqa: F401

    rss_after_deps, _, _ = get_process_memory_mb()
    model_path = Path(model_path_str)

    if mode == "keras_tf":
        import tensorflow as tf

        rss_after_runtime, _, _ = get_process_memory_mb()
        t_load0 = time.perf_counter()
        model = tf.keras.models.load_model(model_path, compile=False)
        model_load_sec = round(time.perf_counter() - t_load0, 4)
        rss_after_load, _, _ = get_process_memory_mb()

        def infer_fn(batch: np.ndarray) -> np.ndarray:
            t_b = tf.convert_to_tensor(batch, dtype=tf.float32)
            out = model(t_b, training=False)
            return np.asarray(out[0], dtype=np.float64)

    elif mode in ("tflite_tf", "tflite_litert"):
        if mode == "tflite_litert":
            from ai_edge_litert.interpreter import Interpreter
        else:
            import tensorflow as tf

            Interpreter = tf.lite.Interpreter

        rss_after_runtime, _, _ = get_process_memory_mb()
        t_load0 = time.perf_counter()
        interpreter = Interpreter(model_path=str(model_path))
        interpreter.allocate_tensors()
        in_det = interpreter.get_input_details()[0]
        out_det = interpreter.get_output_details()[0]
        in_idx = in_det["index"]
        out_idx = out_det["index"]
        model_load_sec = round(time.perf_counter() - t_load0, 4)
        rss_after_load, _, _ = get_process_memory_mb()

        def infer_fn(batch: np.ndarray) -> np.ndarray:
            interpreter.set_tensor(in_idx, batch)
            interpreter.invoke()
            return np.asarray(interpreter.get_tensor(out_idx)[0], dtype=np.float64)

    else:
        raise ValueError(f"Unknown benchmark worker mode: {mode}")

    # Preprocess realistic test food image + run OpenCV morphology work akin to Portion Estimator
    with Image.open(SAMPLE_IMAGE) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")
        rgb = np.asarray(img, dtype=np.uint8)
    resized = cv2.resize(rgb, (224, 224), interpolation=cv2.INTER_AREA)
    # Also simulate OpenCV grayscale mask + contour pass from portion estimation
    gray = cv2.cvtColor(resized, cv2.COLOR_RGB2GRAY)
    _ = cv2.GaussianBlur(gray, (5, 5), 0)
    batch = np.expand_dims((resized.astype(np.float32) / 127.5) - 1.0, axis=0)

    # First warmup inference + cold startup completion
    t_warm0 = time.perf_counter()
    first_probs = infer_fn(batch)
    first_infer_ms = round((time.perf_counter() - t_warm0) * 1000.0, 2)
    cold_startup_sec = round(time.perf_counter() - t_proc0, 4)

    warm_latencies_ms: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter()
        probs = infer_fn(batch)
        warm_latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    rss_after_infer, peak_rss_mb, private_mb = get_process_memory_mb()

    payload = {
        "mode": mode,
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "model_filename": model_path.name,
        "model_size_bytes": model_path.stat().st_size,
        "model_size_mb": round(model_path.stat().st_size / (1024 ** 2), 3),
        "rss_before_runtime_mb": rss0,
        "rss_after_backend_deps_mb": rss_after_deps,
        "rss_after_runtime_init_mb": rss_after_runtime,
        "rss_after_model_load_mb": rss_after_load,
        "rss_after_inference_mb": rss_after_infer,
        "peak_rss_during_inference_mb": peak_rss_mb,
        "private_bytes_mb": private_mb,
        "cold_startup_seconds": cold_startup_sec,
        "model_load_seconds": model_load_sec,
        "warmup_first_inference_ms": first_infer_ms,
        "avg_warm_inference_ms": round(float(np.mean(warm_latencies_ms)), 3),
        "p95_warm_inference_ms": round(float(np.percentile(warm_latencies_ms, 95)), 3),
        "min_warm_inference_ms": round(float(np.min(warm_latencies_ms)), 3),
        "max_warm_inference_ms": round(float(np.max(warm_latencies_ms)), 3),
        "output_classes": int(len(first_probs)),
        "prob_sum": round(float(np.sum(probs)), 6),
        "under_512mb_limit": peak_rss_mb < 512.0,
        "under_450mb_safety_target": peak_rss_mb <= 450.0,
    }
    print("__BENCH_JSON__" + json.dumps(payload))


def _invoke_subprocess(py_exe: str, mode: str, model_path: Path, runs: int, extra_env: dict | None = None) -> dict:
    env = os.environ.copy()
    env.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(
        [py_exe, str(Path(__file__).resolve()), "--worker", "--mode", mode, "--model", str(model_path), "--runs", str(runs)],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("__BENCH_JSON__"):
            return json.loads(line[len("__BENCH_JSON__"):])
    raise RuntimeError(f"Worker output missing __BENCH_JSON__ for {mode} / {model_path.name}\n{proc.stdout}\n{proc.stderr}")


def run_suite(tf_python: str, litert_python: str | None, runs: int) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    keras_model = MODELS_DIR / "food_classifier.keras"
    f32_model = OPT_MODELS_DIR / "food_classifier_float32.tflite"
    f16_model = OPT_MODELS_DIR / "food_classifier_float16.tflite"
    dyn_model = OPT_MODELS_DIR / "food_classifier_dynamic_range.tflite"

    jobs: list[tuple[str, str, str, Path, dict | None]] = [
        ("keras_tf_default", tf_python, "keras_tf", keras_model, None),
        (
            "keras_tf_single_thread",
            tf_python,
            "keras_tf",
            keras_model,
            {"TF_NUM_INTEROP_THREADS": "1", "TF_NUM_INTRAOP_THREADS": "1", "OMP_NUM_THREADS": "1"},
        ),
        ("tflite_float32_via_tf", tf_python, "tflite_tf", f32_model, None),
        ("tflite_float16_via_tf", tf_python, "tflite_tf", f16_model, None),
        ("tflite_dynamic_via_tf", tf_python, "tflite_tf", dyn_model, None),
    ]

    if litert_python and Path(litert_python).exists():
        jobs.extend(
            [
                ("tflite_float32_via_litert", litert_python, "tflite_litert", f32_model, None),
                ("tflite_float16_via_litert", litert_python, "tflite_litert", f16_model, None),
                ("tflite_dynamic_via_litert", litert_python, "tflite_litert", dyn_model, None),
            ]
        )

    mem_rows = []
    infer_rows = []
    for label, exe, mode, mpath, extra_env in jobs:
        print(f"Benchmarking {label} ({mpath.name}) in isolated process...")
        res = _invoke_subprocess(exe, mode, mpath, runs=runs, extra_env=extra_env)
        res["benchmark_id"] = label
        print(
            f"  Peak RSS={res['peak_rss_during_inference_mb']} MB | "
            f"After Load={res['rss_after_model_load_mb']} MB | "
            f"Cold Startup={res['cold_startup_seconds']}s | "
            f"Warm Avg={res['avg_warm_inference_ms']}ms | "
            f"<=450MB={res['under_450mb_safety_target']}"
        )
        mem_rows.append(
            {
                "benchmark_id": label,
                "mode": res["mode"],
                "model_filename": res["model_filename"],
                "model_size_bytes": res["model_size_bytes"],
                "model_size_mb": res["model_size_mb"],
                "rss_before_runtime_mb": res["rss_before_runtime_mb"],
                "rss_after_backend_deps_mb": res["rss_after_backend_deps_mb"],
                "rss_after_runtime_init_mb": res["rss_after_runtime_init_mb"],
                "rss_after_model_load_mb": res["rss_after_model_load_mb"],
                "rss_after_inference_mb": res["rss_after_inference_mb"],
                "peak_rss_during_inference_mb": res["peak_rss_during_inference_mb"],
                "private_bytes_mb": res["private_bytes_mb"],
                "under_512mb_limit": res["under_512mb_limit"],
                "under_450mb_safety_target": res["under_450mb_safety_target"],
            }
        )
        infer_rows.append(
            {
                "benchmark_id": label,
                "mode": res["mode"],
                "model_filename": res["model_filename"],
                "cold_startup_seconds": res["cold_startup_seconds"],
                "model_load_seconds": res["model_load_seconds"],
                "warmup_first_inference_ms": res["warmup_first_inference_ms"],
                "avg_warm_inference_ms": res["avg_warm_inference_ms"],
                "p95_warm_inference_ms": res["p95_warm_inference_ms"],
                "min_warm_inference_ms": res["min_warm_inference_ms"],
                "max_warm_inference_ms": res["max_warm_inference_ms"],
                "output_classes": res["output_classes"],
                "prob_sum": res["prob_sum"],
            }
        )

    meta = {
        "benchmarked_at_utc": datetime.now(timezone.utc).isoformat(),
        "platform": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "runs_per_candidate": runs,
        "sample_image": str(SAMPLE_IMAGE.name),
        "target_render_limit_mb": 512.0,
        "recommended_safety_target_mb": 450.0,
        "note": (
            "Measured in fresh isolated OS processes on Windows 11 with representative backend imports "
            "(FastAPI, Uvicorn, SQLAlchemy, Pydantic, NumPy, OpenCV, Pillow). "
            "Linux Render container RSS may differ slightly due to glibc vs Windows heap characteristics."
        ),
    }
    (REPORTS_DIR / "memory_benchmark.json").write_text(
        json.dumps({**meta, "results": mem_rows}, indent=2), encoding="utf-8"
    )
    (REPORTS_DIR / "inference_benchmark.json").write_text(
        json.dumps({**meta, "results": infer_rows}, indent=2), encoding="utf-8"
    )
    print("\nSaved memory_benchmark.json and inference_benchmark.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--mode", type=str, default="tflite_tf")
    parser.add_argument("--model", type=str, default="")
    parser.add_argument("--runs", type=int, default=20)
    parser.add_argument("--tf-python", type=str, default=sys.executable)
    parser.add_argument("--litert-python", type=str, default="")
    args = parser.parse_args()

    if args.worker:
        _run_worker(args.mode, args.model, args.runs)
    else:
        run_suite(args.tf_python, args.litert_python or None, runs=args.runs)
