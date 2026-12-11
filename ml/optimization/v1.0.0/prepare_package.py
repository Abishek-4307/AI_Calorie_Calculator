"""
Phase 8.3 Step 3: Build & Verify Dedicated Optimized Inference Package.

Creates `ml/optimization/v1.0.0/package/` containing strictly the 7 deployment files:
  - food_classifier_float16.tflite
  - class_labels.json
  - class_names.json
  - model_metadata.json
  - model_config.json
  - optimized_model_manifest.json
  - SHA256SUMS.txt

Never modifies or unlocks any sealed artifact under `ml/models/`.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil


OPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = OPT_DIR.parents[2]
SEALED_MODELS_DIR = PROJECT_ROOT / "ml" / "models"
TFLITE_SOURCE = OPT_DIR / "models" / "food_classifier_float16.tflite"
PACKAGE_DIR = OPT_DIR / "package"


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def build_package() -> Path:
    if not TFLITE_SOURCE.exists():
        raise FileNotFoundError(f"Missing TFLite source: {TFLITE_SOURCE}")

    if PACKAGE_DIR.exists():
        shutil.rmtree(PACKAGE_DIR)
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy Float16 TFLite model and immutable labels/metadata files
    shutil.copy2(TFLITE_SOURCE, PACKAGE_DIR / "food_classifier_float16.tflite")
    for fname in ("class_labels.json", "class_names.json", "model_metadata.json"):
        shutil.copy2(SEALED_MODELS_DIR / fname, PACKAGE_DIR / fname)

    # 2. Create package-specific model_config.json pointing to Float16 TFLite + LiteRT
    orig_cfg = json.loads((SEALED_MODELS_DIR / "model_config.json").read_text(encoding="utf-8"))
    opt_cfg = {
        **orig_cfg,
        "runtime_type": "ai-edge-litert",
        "quantization": "float16",
        "model_filename": "food_classifier_float16.tflite",
    }
    (PACKAGE_DIR / "model_config.json").write_text(
        json.dumps(opt_cfg, indent=2) + "\n", encoding="utf-8"
    )

    class_labels = json.loads((PACKAGE_DIR / "class_labels.json").read_text(encoding="utf-8"))
    tflite_path = PACKAGE_DIR / "food_classifier_float16.tflite"
    tflite_size = tflite_path.stat().st_size
    tflite_sha = compute_sha256(tflite_path)

    artifact_files = [
        ("food_classifier_float16.tflite", "Optimized Float16 TFLite MobileNetV2 model"),
        ("class_labels.json", "Canonical ordered 23-class index-to-label list"),
        ("class_names.json", "Compatible ordered 23-class label list"),
        ("model_metadata.json", "Training metadata and dataset split counts"),
        ("model_config.json", "LiteRT inference configuration"),
    ]

    production_artifacts = []
    for fname, role in artifact_files:
        fpath = PACKAGE_DIR / fname
        production_artifacts.append(
            {
                "filename": fname,
                "role": role,
                "size_bytes": fpath.stat().st_size,
                "sha256": compute_sha256(fpath),
                "status": "production",
            }
        )

    sealed_manifest = json.loads(
        (SEALED_MODELS_DIR / "model_manifest.json").read_text(encoding="utf-8")
    )

    manifest = {
        "manifest_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_name": orig_cfg.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier"),
        "model_version": str(sealed_manifest.get("model_version", "1.0.0")),
        "architecture": "MobileNetV2",
        "runtime_type": "ai-edge-litert",
        "quantization": "float16",
        "model_filename": "food_classifier_float16.tflite",
        "model_size_bytes": tflite_size,
        "model_sha256": tflite_sha,
        "input_shape": [1, 224, 224, 3],
        "input_dtype": "float32",
        "output_shape": [1, 23],
        "output_dtype": "float32",
        "num_classes": len(class_labels),
        "class_ordering": class_labels,
        "preprocessing": {
            "normalization": "mobilenet_v2",
            "formula": "(x / 127.5) - 1.0",
            "range": [-1.0, 1.0],
        },
        "confidence_threshold": float(orig_cfg.get("confidence_threshold", 0.6)),
        "top_k": int(orig_cfg.get("top_k", 5)),
        "source_keras_reference": {
            "filename": "food_classifier.keras",
            "sha256": sealed_manifest["production_artifacts"][0]["sha256"],
        },
        "production_artifacts": production_artifacts,
    }
    manifest_path = PACKAGE_DIR / "optimized_model_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # 3. Build SHA256SUMS.txt covering all 6 payload + manifest files
    all_hashed_files = [f for f, _ in artifact_files] + ["optimized_model_manifest.json"]
    sums_lines = [f"{compute_sha256(PACKAGE_DIR / f)}  {f}" for f in all_hashed_files]
    (PACKAGE_DIR / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    print(f"Built optimized inference package in: {PACKAGE_DIR}")
    for p in sorted(PACKAGE_DIR.iterdir()):
        print(f"  - {p.name:32s} {p.stat().st_size:>10,d} bytes  SHA256={compute_sha256(p)}")
    return PACKAGE_DIR


if __name__ == "__main__":
    build_package()
