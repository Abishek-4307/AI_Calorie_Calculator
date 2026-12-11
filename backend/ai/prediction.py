"""
LiteRT (ai_edge_litert) Inference Wrapper for NutriPulse (Phase 8.3).

Verifies the optimized Float16 TFLite inference package against
`optimized_model_manifest.json` and `SHA256SUMS.txt`, loads
`food_classifier_float16.tflite` once into `ai_edge_litert.interpreter.Interpreter`,
validates tensor shapes/dtypes, executes a startup smoke inference test, and runs
thread-safe single-image Top-K predictions with zero TensorFlow runtime dependency.
"""

from __future__ import annotations

import gc
import hashlib
import json
import logging
from pathlib import Path
import threading
import time

from ai_edge_litert.interpreter import Interpreter
import numpy as np


logger = logging.getLogger("nutripulse.ai")


def _compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


class FoodModelPredictor:
    """Loads verified food_classifier_float16.tflite via LiteRT once at startup."""

    EXPECTED_MODEL_VERSION = "1.0.0"
    EXPECTED_NUM_CLASSES = 23
    EXPECTED_RUNTIME = "ai-edge-litert"
    MANIFEST_FILENAME = "optimized_model_manifest.json"
    CHECKSUMS_FILENAME = "SHA256SUMS.txt"

    def __init__(
        self,
        models_dir: Path | None = None,
        storage_error: str | None = None,
    ):
        if models_dir is not None:
            self.models_dir = Path(models_dir).resolve()
        else:
            project_root = Path(__file__).resolve().parent.parent.parent
            self.models_dir = (
                project_root / "ml" / "optimization" / "v1.0.0" / "package"
            ).resolve()

        self._storage_error = storage_error
        self._interpreter: Interpreter | None = None
        self._infer_lock = threading.Lock()
        self._input_index: int | None = None
        self._output_index: int | None = None
        self._input_dtype: np.dtype = np.dtype(np.float32)
        self._output_quantization: tuple[float, int] = (0.0, 0)

        self.class_names: list[str] = []
        self.config: dict = {}
        self.manifest: dict = {}
        self.model_version: str = self.EXPECTED_MODEL_VERSION
        self.integrity_status: str = "unavailable"
        self.smoke_test_passed: bool = False
        self.load_error: str | None = None
        self.load_time_seconds: float | None = None
        self.load()

    def _verify_integrity(self) -> tuple[bool, dict, dict, list[str], str | None]:
        """
        Verify manifest, runtime type, file sizes, SHA-256 checksums, SHA256SUMS.txt,
        and 23-class label agreement before loading the TFLite interpreter.
        Never exposes filesystem paths or secrets in error strings.
        """
        manifest_path = self.models_dir / self.MANIFEST_FILENAME
        sums_path = self.models_dir / self.CHECKSUMS_FILENAME
        config_path = self.models_dir / "model_config.json"
        labels_path = self.models_dir / "class_labels.json"
        names_path = self.models_dir / "class_names.json"
        metadata_path = self.models_dir / "model_metadata.json"

        if not manifest_path.exists():
            return (
                False,
                {},
                {},
                [],
                self._storage_error
                or "Optimized model manifest (optimized_model_manifest.json) is missing.",
            )

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            return False, {}, {}, [], "Optimized model manifest (optimized_model_manifest.json) is invalid JSON."

        version = str(manifest.get("model_version", "")).strip()
        if version != self.EXPECTED_MODEL_VERSION:
            return (
                False,
                manifest,
                {},
                [],
                f"Unsupported model version '{version}'; expected '{self.EXPECTED_MODEL_VERSION}'.",
            )

        runtime_type = str(manifest.get("runtime_type", "")).strip()
        if runtime_type and runtime_type != self.EXPECTED_RUNTIME:
            return (
                False,
                manifest,
                {},
                [],
                f"Unsupported runtime '{runtime_type}'; expected '{self.EXPECTED_RUNTIME}'.",
            )

        artifacts = manifest.get("production_artifacts")
        if not isinstance(artifacts, list) or len(artifacts) < 5:
            return False, manifest, {}, [], "Optimized manifest must list all required artifacts."

        if not sums_path.exists():
            return (
                False,
                manifest,
                {},
                [],
                self._storage_error or "SHA256SUMS.txt checksum file is missing.",
            )

        sha_file_map: dict[str, str] = {}
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) == 2:
                sha_file_map[parts[1].strip()] = parts[0].strip().upper()

        manifest_sha = _compute_sha256(manifest_path)
        if self.MANIFEST_FILENAME in sha_file_map and sha_file_map[self.MANIFEST_FILENAME] != manifest_sha:
            return False, manifest, {}, [], "SHA-256 verification failed for optimized_model_manifest.json."

        for entry in artifacts:
            fname = str(entry.get("filename", "")).strip()
            expected_size = int(entry.get("size_bytes", -1))
            expected_sha = str(entry.get("sha256", "")).strip().upper()
            fpath = self.models_dir / fname

            if not fname or not fpath.exists():
                return (
                    False,
                    manifest,
                    {},
                    [],
                    self._storage_error or f"Required model artifact '{fname}' is missing.",
                )

            actual_size = fpath.stat().st_size
            if actual_size != expected_size:
                return (
                    False,
                    manifest,
                    {},
                    [],
                    f"Size verification failed for '{fname}' (expected {expected_size} bytes, got {actual_size}).",
                )

            actual_sha = _compute_sha256(fpath)
            if actual_sha != expected_sha:
                return (
                    False,
                    manifest,
                    {},
                    [],
                    f"SHA-256 checksum verification failed for '{fname}'.",
                )

            if fname not in sha_file_map or sha_file_map[fname] != actual_sha:
                return (
                    False,
                    manifest,
                    {},
                    [],
                    f"SHA256SUMS.txt entry missing or mismatched for '{fname}'.",
                )

        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
            class_labels = json.loads(labels_path.read_text(encoding="utf-8"))
            class_names = json.loads(names_path.read_text(encoding="utf-8"))
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except Exception:
            return False, manifest, {}, [], "Failed to parse supporting model configuration/label JSON files."

        expected_classes = int(manifest.get("num_classes", -1))
        if expected_classes != self.EXPECTED_NUM_CLASSES:
            return (
                False,
                manifest,
                config,
                [],
                f"Expected {self.EXPECTED_NUM_CLASSES} classes in manifest, found {expected_classes}.",
            )
        if not class_labels or class_labels != class_names:
            return False, manifest, config, [], "class_labels.json and class_names.json do not match."
        if manifest.get("class_ordering") and manifest["class_ordering"] != class_labels:
            return False, manifest, config, [], "optimized_model_manifest.json class_ordering disagrees with class_labels.json."
        if len(class_labels) != expected_classes:
            return (
                False,
                manifest,
                config,
                [],
                f"Expected {expected_classes} classes, found {len(class_labels)} in class labels.",
            )
        if int(config.get("num_classes", -1)) != expected_classes:
            return False, manifest, config, [], "model_config.json num_classes disagrees with manifest."
        if metadata.get("class_names") and metadata.get("class_names") != class_labels:
            return False, manifest, config, [], "model_metadata.json class_names disagrees with class_labels.json."

        return True, manifest, config, class_labels, None

    def _run_interpreter(self, batch: np.ndarray) -> np.ndarray:
        assert self._interpreter is not None
        assert self._input_index is not None
        assert self._output_index is not None

        with self._infer_lock:
            self._interpreter.set_tensor(self._input_index, batch)
            self._interpreter.invoke()
            raw_out = self._interpreter.get_tensor(self._output_index)
            out_copy = np.asarray(raw_out[0], dtype=np.float64).copy()

        scale, zero_point = self._output_quantization
        if scale and scale > 0.0 and raw_out.dtype != np.float32:
            out_copy = (out_copy - float(zero_point)) * float(scale)
        return out_copy

    def load(self) -> None:
        t0 = time.perf_counter()
        self._interpreter = None
        gc.collect()
        self._input_index = None
        self._output_index = None
        self._output_quantization = (0.0, 0)
        self.class_names = []
        self.config = {}
        self.manifest = {}
        self.integrity_status = "unavailable"
        self.smoke_test_passed = False
        self.load_error = None
        self.load_time_seconds = None

        ok, manifest, config, class_names, err = self._verify_integrity()
        self.manifest = manifest
        self.config = config
        self.class_names = class_names
        if manifest.get("model_version"):
            self.model_version = str(manifest["model_version"])

        if not ok:
            self.integrity_status = "failed"
            self.load_error = err or "Model artifact integrity verification failed."
            logger.error("AI model verification failed: %s", self.load_error)
            return

        model_filename = str(
            config.get("model_filename")
            or manifest.get("model_filename")
            or "food_classifier_float16.tflite"
        )
        model_path = self.models_dir / model_filename

        try:
            interpreter = Interpreter(model_path=str(model_path))
            interpreter.allocate_tensors()

            input_details = interpreter.get_input_details()
            output_details = interpreter.get_output_details()
            if not input_details or not output_details:
                raise RuntimeError("LiteRT interpreter returned empty input/output tensor details.")

            in_det = input_details[0]
            out_det = output_details[0]

            actual_in_shape = [int(x) for x in in_det["shape"]]
            actual_in_dtype = np.dtype(in_det["dtype"])
            actual_out_shape = [int(x) for x in out_det["shape"]]
            expected_in_shape = [1, 224, 224, 3]
            expected_classes = int(manifest.get("num_classes", len(class_names)))

            if actual_in_shape != expected_in_shape:
                raise ValueError(
                    f"Unexpected input tensor shape {actual_in_shape}; expected {expected_in_shape}."
                )
            if actual_in_dtype != np.float32:
                raise ValueError(
                    f"Unexpected input tensor dtype {actual_in_dtype}; expected float32."
                )
            if len(actual_out_shape) < 2 or actual_out_shape[-1] != expected_classes:
                raise ValueError(
                    f"Loaded model output dimension ({actual_out_shape}) does not match expected "
                    f"class count ({expected_classes})."
                )

            self._interpreter = interpreter
            self._input_index = int(in_det["index"])
            self._output_index = int(out_det["index"])
            self._input_dtype = actual_in_dtype
            q_tuple = out_det.get("quantization") or (0.0, 0)
            self._output_quantization = (float(q_tuple[0]), int(q_tuple[1]))

            # Startup smoke test: verify inference returns a valid finite probability vector
            smoke_batch = np.zeros((1, 224, 224, 3), dtype=np.float32)
            smoke_probs = self._run_interpreter(smoke_batch)
            if len(smoke_probs) != len(class_names) or not np.all(np.isfinite(smoke_probs)):
                raise RuntimeError("Startup inference smoke test produced invalid output.")
            smoke_sum = float(np.sum(smoke_probs))
            if smoke_sum <= 0.0 or abs(smoke_sum - 1.0) > 1e-2:
                raise RuntimeError(
                    f"Startup inference smoke test probability sum out of bounds: {smoke_sum:.4f}."
                )

            self.smoke_test_passed = True
            self.integrity_status = "verified"
            self.load_error = None
            self.load_time_seconds = round(time.perf_counter() - t0, 4)
            logger.info(
                "Loaded %s v%s via LiteRT (%d classes) in %.4fs [SHA-256 + smoke test verified]",
                self.config.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier"),
                self.model_version,
                len(self.class_names),
                self.load_time_seconds,
            )
        except Exception as exc:
            self._interpreter = None
            self._input_index = None
            self._output_index = None
            self.smoke_test_passed = False
            self.integrity_status = "failed"
            self.load_error = f"Failed to initialize LiteRT model: {type(exc).__name__}"
            logger.exception("AI LiteRT load failure: %s", exc)

    @property
    def is_loaded(self) -> bool:
        return (
            self._interpreter is not None
            and len(self.class_names) > 0
            and self.integrity_status == "verified"
            and self.smoke_test_passed
        )

    @property
    def confidence_threshold(self) -> float:
        return float(self.config.get("confidence_threshold", 0.60))

    @property
    def top_k(self) -> int:
        return int(self.config.get("top_k", 5))

    def get_status(self) -> dict:
        loaded = self.is_loaded
        return {
            "ai_available": loaded,
            "model_loaded": loaded,
            "model_name": str(
                self.config.get(
                    "model_name",
                    self.manifest.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier"),
                )
            ),
            "model_version": self.model_version,
            "architecture": str(
                self.config.get("architecture", self.manifest.get("architecture", "MobileNetV2"))
            ),
            "supported_class_count": len(self.class_names),
            "num_classes": len(self.class_names),
            "integrity_status": self.integrity_status,
            "confidence_threshold": self.confidence_threshold,
            "initialization_error": None if loaded else self.load_error,
            "status_message": (
                f"Verified {self.config.get('architecture', 'MobileNetV2')} v{self.model_version} "
                f"LiteRT Float16 model loaded ({len(self.class_names)} classes)."
                if loaded
                else (self.load_error or "AI model unavailable.")
            ),
        }

    def predict(self, preprocessed_batch: np.ndarray) -> dict:
        if not self.is_loaded:
            raise RuntimeError(self.load_error or "AI food classification model is not loaded.")

        if preprocessed_batch.ndim != 4 or preprocessed_batch.shape[0] != 1:
            raise ValueError(
                f"Expected batch shape (1, H, W, 3), got {preprocessed_batch.shape}."
            )

        batch = np.asarray(preprocessed_batch, dtype=self._input_dtype)
        start = time.perf_counter()
        probs = self._run_interpreter(batch)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        if len(probs) != len(self.class_names) or not np.all(np.isfinite(probs)):
            raise RuntimeError("LiteRT inference produced invalid or non-finite probabilities.")
        probs = np.clip(probs, 0.0, 1.0)
        total = float(np.sum(probs))
        if total <= 0.0:
            raise RuntimeError("LiteRT inference produced an empty probability distribution.")
        if abs(total - 1.0) > 1e-3:
            probs = probs / total

        k = min(self.top_k, len(self.class_names), len(probs))
        top_indices = np.argsort(probs)[::-1][:k]

        top_predictions = [
            {
                "food_name": self.class_names[int(idx)],
                "confidence": round(float(probs[int(idx)]), 4),
            }
            for idx in top_indices
        ]

        best = top_predictions[0]
        alternatives = top_predictions[1:]
        low_confidence = best["confidence"] < self.confidence_threshold

        return {
            "model_name": str(
                self.config.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier")
            ),
            "model_version": self.model_version,
            "predicted_food": best["food_name"],
            "confidence": best["confidence"],
            "low_confidence": low_confidence,
            "confidence_threshold": self.confidence_threshold,
            "top_5_predictions": top_predictions,
            "alternatives": alternatives,
            "latency_ms": latency_ms,
        }
