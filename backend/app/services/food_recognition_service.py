"""
Singleton Food Recognition Service bridging the Keras MobileNetV2 predictor
(backend/ai/prediction.py) with PostgreSQL Food nutrition lookups.
"""

from pathlib import Path
import sys

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import BASE_DIR, SCANNER_CONFIDENCE_THRESHOLD
from app.models.food import FavoriteFood, Food
from app.routes.food import _ensure_foods_seeded, _serialize_food
from app.schemas.food_schema import FoodItemResponse

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ai.prediction import FoodModelPredictor  # noqa: E402
from app.services.image_service import preprocess_for_mobilenetv2  # noqa: E402


class FoodRecognitionService:
    """Manages one shared FoodModelPredictor instance across the FastAPI lifecycle."""

    def __init__(self, models_dir: Path | None = None):
        self.models_dir = models_dir or (BASE_DIR / "ai" / "models")
        self._predictor: FoodModelPredictor | None = None

    def initialize(self, models_dir: Path | None = None) -> None:
        """Load the trained Keras model once on startup (or reload explicitly in tests)."""
        if models_dir is not None:
            self.models_dir = models_dir
        self._predictor = FoodModelPredictor(models_dir=self.models_dir)

    @property
    def predictor(self) -> FoodModelPredictor:
        if self._predictor is None:
            self.initialize()
        assert self._predictor is not None
        return self._predictor

    def get_status(self) -> dict:
        info = self.predictor.get_status()
        threshold = float(info.get("confidence_threshold", SCANNER_CONFIDENCE_THRESHOLD))
        if not info.get("model_loaded"):
            # Do not expose internal filesystem paths to API clients
            status_message = (
                "AI food classification model is not yet loaded on the server. "
                "Train the MobileNetV2 classifier and place food_classifier.keras in the server model directory."
            )
        else:
            status_message = info["status_message"]

        return {
            "model_loaded": bool(info.get("model_loaded")),
            "model_name": str(info.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier")),
            "architecture": str(info.get("architecture", "MobileNetV2")),
            "supported_class_count": int(info.get("supported_class_count", 0)),
            "confidence_threshold": threshold,
            "status_message": status_message,
        }

    def get_supported_classes(self) -> list[str]:
        return list(self.predictor.class_names)

    def match_food_in_database(
        self,
        db: Session,
        predicted_food_name: str,
        user_id: int | None = None,
    ) -> tuple[FoodItemResponse | None, list[FoodItemResponse]]:
        """
        Look up the predicted food class in PostgreSQL's `foods` table without
        inventing nutritional data. Returns (exact_match, suggested_matches).
        """
        _ensure_foods_seeded(db)
        fav_ids: set[int] = set()
        if user_id is not None:
            fav_ids = set(
                db.scalars(
                    select(FavoriteFood.food_id).where(FavoriteFood.user_id == user_id)
                ).all()
            )

        clean_name = (predicted_food_name or "").strip()
        if not clean_name:
            return None, []

        exact_food = db.scalar(
            select(Food).where(func.lower(Food.food_name) == clean_name.lower())
        )
        if exact_food is not None:
            return _serialize_food(exact_food, fav_ids), []

        # If exact class name (e.g. "Chicken") isn't a standalone DB row, offer matching DB candidates
        # so the user can pick the specific preparation manually (e.g. Grilled Chicken / Chicken Breast).
        suggestions = db.scalars(
            select(Food)
            .where(Food.food_name.ilike(f"%{clean_name}%"))
            .order_by(Food.food_name.asc())
            .limit(5)
        ).all()
        return None, [_serialize_food(item, fav_ids) for item in suggestions]

    def predict_food_image(
        self,
        image_source: bytes | Path,
        db: Session,
        user_id: int | None = None,
    ) -> dict:
        """Preprocess uploaded image, run MobileNetV2 inference, and match PostgreSQL Food data."""
        if not self.predictor.is_loaded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "AI food recognition model is currently unavailable because no trained model "
                    "file has been loaded on the server. Train the model or select a food manually "
                    "from the food database."
                ),
            )

        target_w = int(self.predictor.config.get("input_width", 224))
        target_h = int(self.predictor.config.get("input_height", 224))
        batch = preprocess_for_mobilenetv2(
            image_source=image_source,
            target_width=target_w,
            target_height=target_h,
        )

        try:
            raw_result = self.predictor.predict(batch)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred while running food image inference.",
            ) from exc

        predicted_food = raw_result["predicted_food"]
        confidence = float(raw_result["confidence"])
        threshold = float(raw_result.get("confidence_threshold", SCANNER_CONFIDENCE_THRESHOLD))
        low_confidence = confidence < threshold

        matched_food, suggested_foods = self.match_food_in_database(
            db=db,
            predicted_food_name=predicted_food,
            user_id=user_id,
        )

        # Build helpful user-facing guidance when confidence is low or DB match is missing
        guidance_parts: list[str] = []
        if low_confidence:
            guidance_parts.append(
                f"Low prediction confidence ({round(confidence * 100)}%, below the "
                f"{round(threshold * 100)}% threshold). Please verify or select the correct food manually."
            )
        if matched_food is None:
            guidance_parts.append(
                f"'{predicted_food}' does not have an exact match in the nutrition database. "
                "Please choose a matching food manually to retrieve nutritional values."
            )
        elif not low_confidence:
            guidance_parts.append(
                "Prediction confidence and database match are informational estimates; "
                "you may adjust the food or serving quantity before logging."
            )

        return {
            "success": True,
            "predicted_food": predicted_food,
            "confidence": confidence,
            "confidence_threshold": threshold,
            "low_confidence": low_confidence,
            "alternatives": raw_result.get("alternatives", []),
            "database_match": matched_food is not None,
            "matched_food": matched_food,
            "suggested_foods": suggested_foods,
            "latency_ms": float(raw_result.get("latency_ms", 0.0)),
            "message": " ".join(guidance_parts),
        }


food_recognition_service = FoodRecognitionService()

