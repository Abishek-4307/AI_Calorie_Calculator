"""
Phase 8.2 Step 3: Experimental TFLite Conversion Script (Read-Only Source Reference).

Converts the sealed `ml/models/food_classifier.keras` model into three experimental
TFLite variants under `ml/optimization/v1.0.0/models/`:
  A. float32 (no quantization)
  B. float16 (weight float16 quantization)
  C. dynamic_range (Optimize.DEFAULT dynamic-range int8 weight quantization)

Never modifies, unlocks, or retrains any file in `ml/models/` or `ml/datasets/`.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import time

import numpy as np
import tensorflow as tf


OPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = OPT_DIR.parents[2]
MODELS_DIR = PROJECT_ROOT / "ml" / "models"
OUT_MODELS_DIR = OPT_DIR / "models"
OUT_REPORTS_DIR = OPT_DIR / "reports"

SOURCE_MODEL_PATH = MODELS_DIR / "food_classifier.keras"
MANIFEST_PATH = MODELS_DIR / "model_manifest.json"


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def verify_sealed_sources() -> dict:
    """Verify all 6 sealed production artifacts before reading the source model."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    for entry in manifest["production_artifacts"]:
        fpath = MODELS_DIR / entry["filename"]
        if not fpath.exists():
            raise FileNotFoundError(f"Missing sealed artifact: {fpath}")
        actual_size = fpath.stat().st_size
        actual_sha = compute_sha256(fpath)
        if actual_size != int(entry["size_bytes"]):
            raise RuntimeError(f"Size mismatch for {entry['filename']}: {actual_size}")
        if actual_sha != entry["sha256"].upper():
            raise RuntimeError(f"SHA-256 mismatch for {entry['filename']}: {actual_sha}")
    return manifest


def _validate_tflite_artifact(tflite_path: Path, expected_classes: int) -> dict:
    interpreter = tf.lite.Interpreter(model_path=str(tflite_path))
    interpreter.allocate_tensors()
    in_details = interpreter.get_input_details()[0]
    out_details = interpreter.get_output_details()[0]

    shape = tuple(int(x) for x in in_details["shape"])
    dummy = np.zeros(shape, dtype=in_details["dtype"])
    interpreter.set_tensor(in_details["index"], dummy)
    interpreter.invoke()
    out = interpreter.get_tensor(out_details["index"])

    if out.shape[-1] != expected_classes:
        raise RuntimeError(
            f"Unexpected output classes for {tflite_path.name}: {out.shape}"
        )

    probs = np.asarray(out[0], dtype=np.float64)
    return {
        "input_shape": list(shape),
        "input_dtype": str(np.dtype(in_details["dtype"])),
        "output_shape": [int(x) for x in out.shape],
        "output_dtype": str(np.dtype(out_details["dtype"])),
        "smoke_prob_sum": round(float(np.sum(probs)), 6),
    }


def convert_all() -> dict:
    manifest = verify_sealed_sources()
    expected_classes = int(manifest["num_classes"])

    OUT_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loading sealed source model (compile=False): {SOURCE_MODEL_PATH}")
    model = tf.keras.models.load_model(SOURCE_MODEL_PATH, compile=False)

    specs = [
        {
            "key": "float32",
            "label": "TFLite Float32",
            "filename": "food_classifier_float32.tflite",
            "optimizations": [],
            "supported_types": [],
        },
        {
            "key": "float16",
            "label": "TFLite Float16 Quantization",
            "filename": "food_classifier_float16.tflite",
            "optimizations": [tf.lite.Optimize.DEFAULT],
            "supported_types": [tf.float16],
        },
        {
            "key": "dynamic_range",
            "label": "TFLite Dynamic-Range Quantization",
            "filename": "food_classifier_dynamic_range.tflite",
            "optimizations": [tf.lite.Optimize.DEFAULT],
            "supported_types": [],
        },
    ]

    results = []
    for spec in specs:
        out_path = OUT_MODELS_DIR / spec["filename"]
        t0 = time.perf_counter()
        try:
            converter = tf.lite.TFLiteConverter.from_keras_model(model)
            if spec["optimizations"]:
                converter.optimizations = spec["optimizations"]
            if spec["supported_types"]:
                converter.target_spec.supported_types = spec["supported_types"]

            tflite_bytes = converter.convert()
            out_path.write_bytes(tflite_bytes)
            elapsed = round(time.perf_counter() - t0, 3)

            smoke = _validate_tflite_artifact(out_path, expected_classes)
            size_bytes = out_path.stat().st_size
            entry = {
                "key": spec["key"],
                "label": spec["label"],
                "filename": spec["filename"],
                "path": str(out_path),
                "status": "success",
                "conversion_time_seconds": elapsed,
                "size_bytes": size_bytes,
                "size_mb": round(size_bytes / (1024 ** 2), 4),
                "sha256": compute_sha256(out_path),
                **smoke,
            }
            print(
                f"[OK] {spec['key']}: {size_bytes:,} bytes ({entry['size_mb']:.2f} MiB) "
                f"in {elapsed}s | prob_sum={smoke['smoke_prob_sum']}"
            )
        except Exception as exc:
            entry = {
                "key": spec["key"],
                "label": spec["label"],
                "filename": spec["filename"],
                "status": "failed",
                "error": f"{type(exc).__name__}: {exc}",
            }
            print(f"[FAIL] {spec['key']}: {entry['error']}")
        results.append(entry)

    # Confirm original sealed artifacts remain untouched
    verify_sealed_sources()

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "tensorflow_version": tf.__version__,
        "source_model": {
            "filename": SOURCE_MODEL_PATH.name,
            "size_bytes": SOURCE_MODEL_PATH.stat().st_size,
            "sha256": compute_sha256(SOURCE_MODEL_PATH),
        },
        "candidates": results,
    }
    (OUT_REPORTS_DIR / "conversion_report.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    convert_all()
