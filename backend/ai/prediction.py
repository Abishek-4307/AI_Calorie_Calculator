"""
Inference wrapper for loading the trained Keras MobileNetV2 model once and running Top-K predictions.
"""

import json
from pathlib import Path
import time
import numpy as np


class FoodModelPredictor:
    """Loads food_classifier.keras, class_names.json, and model_config.json once."""

    def __init__(self, models_dir: Path | None = None):
        self.models_dir = models_dir or (Path(__file__).resolve().parent / "models")
        self.model = None
        self.class_names: list[str] = []
        self.config: dict = {}
        self.load_error: str | None = None
        self.load()

    def load(self) -> None:
        config_path = self.models_dir / "model_config.json"
        classes_path = self.models_dir / "class_names.json"

        try:
            if config_path.exists():
                self.config = json.loads(config_path.read_text(encoding="utf-8"))
            else:
                self.config = {
                    "model_name": "NutriPulse-MobileNetV2-FoodClassifier",
                    "input_width": 224,
                    "input_height": 224,
                    "confidence_threshold": 0.60,
                    "top_k": 5,
                    "model_filename": "food_classifier.keras",
                }

            if classes_path.exists():
                self.class_names = json.loads(classes_path.read_text(encoding="utf-8"))

            model_filename = self.config.get("model_filename", "food_classifier.keras")
            model_path = self.models_dir / model_filename
            if not model_path.exists():
                self.model = None
                self.load_error = (
                    f"Trained model file '{model_filename}' not found in backend/ai/models/. "
                    "Train the model using backend/ai/training/train.py (or Google Colab) and copy the .keras file."
                )
                return

            if not self.class_names:
                self.model = None
                self.load_error = "class_names.json is missing or empty."
                return

            import tensorflow as tf

            self.model = tf.keras.models.load_model(model_path, compile=False)
            self.load_error = None
        except Exception as exc:
            self.model = None
            self.load_error = f"Failed to load food classification model: {exc}"

    @property
    def is_loaded(self) -> bool:
        return self.model is not None and len(self.class_names) > 0

    @property
    def confidence_threshold(self) -> float:
        return float(self.config.get("confidence_threshold", 0.60))

    @property
    def top_k(self) -> int:
        return int(self.config.get("top_k", 5))

    def get_status(self) -> dict:
        return {
            "model_loaded": self.is_loaded,
            "model_name": self.config.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier"),
            "architecture": self.config.get("architecture", "MobileNetV2"),
            "supported_class_count": len(self.class_names),
            "confidence_threshold": self.confidence_threshold,
            "status_message": (
                "Model loaded and ready for inference."
                if self.is_loaded
                else (self.load_error or "Model unavailable.")
            ),
        }

    def predict(self, preprocessed_batch: np.ndarray) -> dict:
        if not self.is_loaded:
            raise RuntimeError(self.load_error or "AI food classification model is not loaded.")

        start = time.perf_counter()
        raw_preds = self.model.predict(preprocessed_batch, verbose=0)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        probs = np.asarray(raw_preds[0], dtype=float)
        # Ensure valid probability distribution
        total = float(np.sum(probs))
        if total > 0 and abs(total - 1.0) > 1e-3:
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
            "predicted_food": best["food_name"],
            "confidence": best["confidence"],
            "low_confidence": low_confidence,
            "confidence_threshold": self.confidence_threshold,
            "alternatives": alternatives,
            "latency_ms": latency_ms,
        }

