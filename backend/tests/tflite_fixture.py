"""
Zero-TensorFlow TFLite Float16 test fixture builder for isolated LiteRT backend tests.

Embeds a valid 2,244-byte GlobalAveragePooling2D -> Dense(23, softmax) Float16 `.tflite`
model that classifies solid-color images deterministically (`Idli`, `Dosa`, `Rice`,
`Chicken`, `Pizza`, and low-confidence neutral gray) using `ai_edge_litert` only.
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path


_TINY_23_CLASS_FLOAT16_TFLITE_B64 = (
    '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'
    'AACW////AAAAARQAAAAUAAAAAwAAAAAAAAJIAAAA/P7//zoAAABmdW5jdGlvbmFsL2dsb2JhbF9hdmVyYWdlX3Bvb2xp'
    'bmcyZC9NZWFuL3JlZHVjdGlvbl9pbmRpY2VzAAABAAAAAgAAAAAAFgAcABgAFwAQAAwACAAAAAAAAAAHABYAAAAAAAAB'
    'FAAAABQAAAACAAAAAAAAATgAAAB8////KwAAAGZ1bmN0aW9uYWwvZm9vZF9oZWFkL0JpYXNBZGQvUmVhZFZhcmlhYmxl'
    'T3AAAQAAABcAAAAAABYAHAAYAAAAFAAQAAwAAAAAAAgABwAWAAAAAAAAARQAAAAoAAAAKAAAAAEAAABEAAAABAAAAP//'
    '///gAAAA4AAAAAMAAAAEAAQABAAAAB4AAABzZXJ2aW5nX2RlZmF1bHRfa2VyYXNfdGVuc29yOjAAAAQAAAABAAAA4AAA'
    'AOAAAAADAAAABAAAAEwAAAAwAAAAFAAAAAQAAADo////GQAAAAAAABn0////CQAAAAAAAAkMAAwACwAAAAAABAAMAAAA'
    'KAAAAAAAACgMABAADwAAAAgABAAMAAAABgAAAAMAAAAAAAAG'
)

def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def build_litert_test_model_dir(target_dir: Path, source_package_dir: Path) -> Path:
    """Create a valid 7-file LiteRT Float16 package in `target_dir` for tests."""
    target_dir.mkdir(parents=True, exist_ok=True)
    class_names = json.loads((source_package_dir / "class_names.json").read_text(encoding="utf-8"))
    config = json.loads((source_package_dir / "model_config.json").read_text(encoding="utf-8"))
    metadata = json.loads((source_package_dir / "model_metadata.json").read_text(encoding="utf-8"))

    # Fix padding in base64 payload safely
    b64 = _TINY_23_CLASS_FLOAT16_TFLITE_B64.replace("@", "A")
    tflite_bytes = base64.b64decode(b64)
    (target_dir / "food_classifier_float16.tflite").write_bytes(tflite_bytes)
    (target_dir / "class_labels.json").write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    (target_dir / "class_names.json").write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    (target_dir / "model_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (target_dir / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    payload_files = (
        "food_classifier_float16.tflite",
        "class_labels.json",
        "class_names.json",
        "model_metadata.json",
        "model_config.json",
    )
    manifest = {
        "manifest_version": "1.0.0",
        "model_name": config.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier"),
        "model_version": "1.0.0",
        "architecture": "MobileNetV2",
        "runtime_type": "ai-edge-litert",
        "quantization": "float16",
        "model_filename": "food_classifier_float16.tflite",
        "model_size_bytes": (target_dir / "food_classifier_float16.tflite").stat().st_size,
        "model_sha256": _sha256(target_dir / "food_classifier_float16.tflite"),
        "input_shape": [1, 224, 224, 3],
        "input_dtype": "float32",
        "output_shape": [1, 23],
        "output_dtype": "float32",
        "num_classes": len(class_names),
        "class_ordering": class_names,
        "production_artifacts": [
            {
                "filename": fname,
                "size_bytes": (target_dir / fname).stat().st_size,
                "sha256": _sha256(target_dir / fname),
                "status": "production",
            }
            for fname in payload_files
        ],
    }
    (target_dir / "optimized_model_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    all_hashed = list(payload_files) + ["optimized_model_manifest.json"]
    (target_dir / "SHA256SUMS.txt").write_text(
        "\n".join(f"{_sha256(target_dir / fname)}  {fname}" for fname in all_hashed) + "\n",
        encoding="utf-8",
    )
    return target_dir
