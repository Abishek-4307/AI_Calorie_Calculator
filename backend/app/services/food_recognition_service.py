"""
Singleton Food Recognition Service bridging the verified Keras MobileNetV2 predictor
(backend/ai/prediction.py) with PostgreSQL Food nutrition lookups.
"""

from pathlib import Path
import sys

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import BASE_DIR, ML_MODELS_DIR, SCANNER_CONFIDENCE_THRESHOLD
from app.models.food import FavoriteFood, Food
from app.routes.food import _ensure_foods_seeded, _serialize_food
from app.schemas.food_schema import FoodItemResponse

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ai.prediction import FoodModelPredictor  # noqa: E402
from app.services.image_service import preprocess_for_mobilenetv2  # noqa: E402
from app.services.model_storage_service import model_storage_service  # noqa: E402


# Preferred ordering when an ambiguous model label matches multiple database items
AMBIGUOUS_CLASS_PRIORITIES: dict[str, tuple[str, ...]] = {
    "rice": ("White Rice", "Brown Rice", "Jeera Rice", "Ghee Rice", "Curd Rice"),
    "egg": ("Boiled Egg", "Egg Whites", "Egg Bhurji", "Egg Fried Rice"),
    "chicken": ("Grilled Chicken", "Chicken Breast", "Tandoori Chicken", "Chicken Biryani"),
}


class FoodRecognitionService:
    """Manages one shared FoodModelPredictor instance across the FastAPI lifecycle."""

    def __init__(self, models_dir: Path | None = None):
        self.models_dir = Path(models_dir).resolve() if models_dir else ML_MODELS_DIR
        self._predictor: FoodModelPredictor | None = None
        self.storage_status: dict | None = None

    def initialize(
        self,
        models_dir: Path | None = None,
        bootstrap_storage: bool | None = None,
    ) -> None:
        """
        Ensure optimized LiteRT model artifacts are verified locally (downloading from
        private Supabase Storage on default startup cache miss if configured), then load once.
        Skips redundant reloads if already initialized unless an explicit `models_dir` is supplied.
        When an explicit override `models_dir` is provided and `bootstrap_storage` is omitted,
        remote storage download is skipped so callers/tests inspect that directory as-is.
        """
        if models_dir is None and self._predictor is not None:
            return
        if models_dir is not None:
            self.models_dir = Path(models_dir).resolve()

        should_bootstrap = (models_dir is None) if bootstrap_storage is None else bootstrap_storage
        storage_error: str | None = None
        if should_bootstrap:
            storage_info = model_storage_service.ensure_model_artifacts(target_dir=self.models_dir)
            self.storage_status = storage_info
            if not storage_info.get("ready"):
                storage_error = storage_info.get("error")

        self._predictor = FoodModelPredictor(
            models_dir=self.models_dir,
            storage_error=storage_error,
        )

    @property
    def predictor(self) -> FoodModelPredictor:
        if self._predictor is None:
            self.initialize()
        assert self._predictor is not None
        return self._predictor

    def get_status(self) -> dict:
        info = self.predictor.get_status()
        threshold = float(info.get("confidence_threshold", SCANNER_CONFIDENCE_THRESHOLD))
        loaded = bool(info.get("model_loaded"))
        init_error = info.get("initialization_error")
        if not loaded:
            # Never expose raw local filesystem paths in API status responses
            status_message = (
                init_error
                or "AI food classification model is unavailable on the server."
            )
        else:
            status_message = str(info.get("status_message", "Verified AI model loaded."))

        return {
            "ai_available": loaded,
            "model_loaded": loaded,
            "model_name": str(info.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier")),
            "model_version": str(info.get("model_version", "1.0.0")),
            "architecture": str(info.get("architecture", "MobileNetV2")),
            "supported_class_count": int(info.get("supported_class_count", 0)),
            "num_classes": int(info.get("num_classes", 0)),
            "integrity_status": str(info.get("integrity_status", "unavailable")),
            "confidence_threshold": threshold,
            "initialization_error": init_error,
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
        inventing nutritional data or arbitrarily picking one record for ambiguous labels.
        Returns (exact_match, suggested_matches).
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

        partials = db.scalars(
            select(Food)
            .where(Food.food_name.ilike(f"%{clean_name}%"))
            .order_by(Food.food_name.asc())
            .limit(50)
        ).all()

        priorities = AMBIGUOUS_CLASS_PRIORITIES.get(clean_name.lower())
        if priorities:
            rank_map = {name.lower(): i for i, name in enumerate(priorities)}
            partials = sorted(
                partials,
                key=lambda item: (rank_map.get(item.food_name.lower(), 999), item.food_name.lower()),
            )

        if exact_food is not None:
            variants = [
                _serialize_food(item, fav_ids)
                for item in partials
                if item.food_id != exact_food.food_id
            ][:5]
            return _serialize_food(exact_food, fav_ids), variants

        return None, [_serialize_food(item, fav_ids) for item in partials[:5]]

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
                    "AI food recognition model is currently unavailable because the model "
                    "could not be verified or loaded. Please select a food manually from the food database."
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

        confidence_warning: str | None = None
        if low_confidence:
            confidence_warning = (
                f"Low prediction confidence ({round(confidence * 100)}%, below the "
                f"{round(threshold * 100)}% threshold). Please verify or select the correct food manually."
            )

        matched_food, suggested_foods = self.match_food_in_database(
            db=db,
            predicted_food_name=predicted_food,
            user_id=user_id,
        )

        guidance_parts: list[str] = []
        if confidence_warning:
            guidance_parts.append(confidence_warning)
        if matched_food is None and suggested_foods:
            guidance_parts.append(
                f"Multiple database preparations match '{predicted_food}'. "
                "Please confirm the specific food item below before calculating nutrition."
            )
        elif matched_food is None:
            guidance_parts.append(
                f"'{predicted_food}' does not have a matching entry in the nutrition database. "
                "Please choose a matching food manually to retrieve nutritional values."
            )
        elif not low_confidence:
            guidance_parts.append(
                "Prediction confidence and database match are informational estimates; "
                "please review or adjust the food and serving quantity before logging."
            )

        return {
            "success": True,
            "model_name": str(raw_result.get("model_name", "NutriPulse-MobileNetV2-FoodClassifier")),
            "model_version": str(raw_result.get("model_version", self.predictor.model_version)),
            "predicted_food": predicted_food,
            "confidence": confidence,
            "confidence_threshold": threshold,
            "low_confidence": low_confidence,
            "confidence_warning": confidence_warning,
            "top_5_predictions": raw_result.get("top_5_predictions", []),
            "alternatives": raw_result.get("alternatives", []),
            "database_match": matched_food is not None,
            "matched_food": matched_food,
            "suggested_foods": suggested_foods,
            "latency_ms": float(raw_result.get("latency_ms", 0.0)),
            "message": " ".join(guidance_parts),
        }


food_recognition_service = FoodRecognitionService()
