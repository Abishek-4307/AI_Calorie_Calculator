"""AI Food Scanner prediction, supported classes, status, and upload endpoints."""

from pathlib import Path
from typing import Literal
from uuid import uuid4
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_IMAGE_MIME_TYPES,
    MAX_UPLOAD_SIZE_BYTES,
    MAX_UPLOAD_SIZE_MB,
    UPLOAD_DIR,
)
from app.database import get_db
from app.models.food import Food
from app.models.user import User
from app.routes.food import _serialize_food, _user_favorite_ids
from app.schemas.food_schema import (
    FoodCalculateResponse,
    FoodItemResponse,
    PortionEstimateSchema,
    PortionPresetOption,
    RecalculatePortionRequest,
    RecalculatePortionResponse,
    ScannerAnalyzePortionResponse,
    ScannerAnalyzeRequest,
    ScannerAnalyzeResponse,
    ScannerClassesResponse,
    ScannerPortionStatusResponse,
    ScannerPredictResponse,
    ScannerStatusResponse,
    ScannerUploadResponse,
)
from app.services.auth_context import get_current_user
from app.services.food_recognition_service import food_recognition_service
from app.services.image_service import (
    cleanup_temp_file,
    save_temp_image,
    validate_image_size,
    validate_upload_metadata,
)
from app.services.portion_estimation_service import (
    DEFAULT_REFERENCE_CONFIGS,
    estimate_portion_size,
    list_supported_portion_groups,
)

router = APIRouter(prefix="/api/scanner", tags=["Food Scanner"])


@router.post(
    "/upload",
    response_model=ScannerUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a meal image",
    description="Accepts JPG, JPEG, or PNG image uploads for authenticated users, validates file type and size, and temporarily saves them to the uploads directory.",
)
async def upload_food_image(
    file: UploadFile = File(..., description="JPG, JPEG, or PNG meal image"),
    _current_user: User = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No image file was provided.",
        )

    ext = Path(file.filename).suffix.lower()
    content_type = (file.content_type or "").lower()

    if ext not in ALLOWED_IMAGE_EXTENSIONS or (
        content_type and content_type not in ALLOWED_IMAGE_MIME_TYPES
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload a JPG, JPEG, or PNG image.",
        )

    contents = await file.read()
    file_size = len(contents)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if file_size > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {MAX_UPLOAD_SIZE_MB} MB.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_filename = f"meal-{uuid4().hex[:12]}{ext}"
    destination = UPLOAD_DIR / stored_filename
    destination.write_bytes(contents)

    return ScannerUploadResponse(
        message="Image uploaded successfully and stored temporarily.",
        filename=stored_filename,
        original_filename=file.filename,
        content_type=content_type or f"image/{ext.lstrip('.')}",
        file_size_bytes=file_size,
    )


@router.post(
    "/analyze",
    response_model=ScannerAnalyzeResponse,
    status_code=status.HTTP_200_OK,
    summary="Food image analysis placeholder (Phase 8)",
    description="Returns a Phase 2 placeholder explaining that AI food recognition will be implemented in Phase 8.",
)
def analyze_food_image(
    payload: ScannerAnalyzeRequest | None = None,
    _current_user: User = Depends(get_current_user),
):
    return ScannerAnalyzeResponse(
        status="pending_phase_8",
        phase="Phase 8",
        filename=payload.filename if payload else None,
        ai_implemented=False,
        message="AI food recognition will be implemented in Phase 8. Image upload was received, and no AI nutrition prediction was generated in Phase 2.",
    )


@router.get(
    "/status",
    response_model=ScannerStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Get AI food recognition model status",
    description="Returns whether the trained Keras MobileNetV2 food classification model is loaded, its supported class count, and confidence threshold.",
)
def get_scanner_status():
    return ScannerStatusResponse(**food_recognition_service.get_status())


@router.get(
    "/classes",
    response_model=ScannerClassesResponse,
    status_code=status.HTTP_200_OK,
    summary="List supported food classification labels",
    description="Returns the food classes configured for the loaded AI food classification model.",
)
def get_scanner_classes():
    classes = food_recognition_service.get_supported_classes()
    return ScannerClassesResponse(
        count=len(classes),
        classes=classes,
        model_loaded=food_recognition_service.predictor.is_loaded,
    )


@router.post(
    "/predict",
    response_model=ScannerPredictResponse,
    status_code=status.HTTP_200_OK,
    summary="Recognize food from an uploaded image",
    description=(
        "Accepts a JPG, JPEG, PNG, or WEBP food image via multipart/form-data for authenticated users, "
        "validates and preprocesses it via temporary safe storage (cleaned up immediately after inference), "
        "runs MobileNetV2 classification, and matches the predicted food against the PostgreSQL food database."
    ),
)
async def predict_food_from_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext, _content_type = validate_upload_metadata(file)
    contents = await file.read()
    validate_image_size(contents)

    temp_path: Path | None = None
    try:
        temp_path = save_temp_image(contents, ext)
        result = food_recognition_service.predict_food_image(
            image_source=temp_path,
            db=db,
            user_id=current_user.user_id,
        )
        return ScannerPredictResponse(**result)
    finally:
        cleanup_temp_file(temp_path)


def _compute_nutrition_from_food(food: FoodItemResponse, quantity_grams: float) -> FoodCalculateResponse:
    grams = float(quantity_grams)
    factor = grams / 100.0
    return FoodCalculateResponse(
        food_id=food.food_id,
        food_name=food.food_name,
        category=food.category,
        quantity_grams=round(grams, 1),
        calories=round(food.calories_per_100g * factor, 1),
        protein=round(food.protein_per_100g * factor, 1),
        carbohydrates=round(food.carbohydrates_per_100g * factor, 1),
        fat=round(food.fat_per_100g * factor, 1),
        fiber=round(food.fiber_per_100g * factor, 1),
        default_serving_size=food.default_serving_size,
        default_serving_unit=food.default_serving_unit,
        is_vegetarian=food.is_vegetarian,
        preparation_method=food.preparation_method,
        is_estimate=True,
        note=(
            "Estimated nutritional values calculated from PostgreSQL per-100g reference composition "
            "and AI-estimated portion weight; adjust grams manually to refine."
        ),
    )


def _build_portion_presets(food: FoodItemResponse | None) -> list[PortionPresetOption]:
    base = float(food.default_serving_size) if food and food.default_serving_size > 0 else 150.0
    small_g = max(25.0, round((base * 0.75) / 5.0) * 5.0)
    med_g = max(35.0, round(base / 5.0) * 5.0)
    large_g = max(med_g + 25.0, round((base * 1.5) / 5.0) * 5.0)
    return [
        PortionPresetOption(label="Small", grams=small_g),
        PortionPresetOption(label="Medium", grams=med_g),
        PortionPresetOption(label="Large", grams=large_g),
    ]


@router.get(
    "/portion-status",
    response_model=ScannerPortionStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Phase 9 portion estimation capabilities and status",
    description="Returns supported food categories, segmentation methods, optional reference calibration modes, depth support, and accuracy limitations.",
)
def get_portion_estimation_status():
    refs = [
        {
            "id": "none",
            "label": "No Reference Object (Rough 2D Frame Estimate)",
            "default_dimension_cm": None,
        }
    ]
    for key, cfg in DEFAULT_REFERENCE_CONFIGS.items():
        refs.append(
            {
                "id": key,
                "label": cfg["label"],
                "default_dimension_cm": cfg["default_dimension_cm"],
            }
        )

    return ScannerPortionStatusResponse(
        available=True,
        segmentation_backend="OpenCV Multi-Cue Border & Contour Segmentation",
        supported_methods=[
            "opencv_foreground_segmentation",
            "optional_reference_object_calibration",
            "optional_depth_input",
            "food_density_volume_conversion",
        ],
        supported_food_types=list_supported_portion_groups(),
        reference_objects=refs,
        depth_supported=True,
        classifier_loaded=food_recognition_service.predictor.is_loaded,
        limitations_note=(
            "A single 2D RGB photograph cannot directly measure food depth, internal density, "
            "or hidden ingredients. All estimated grams and nutritional figures are approximations "
            "that should be reviewed or adjusted by the user."
        ),
    )


@router.post(
    "/analyze-portion",
    response_model=ScannerAnalyzePortionResponse,
    status_code=status.HTTP_200_OK,
    summary="Identify food, segment food region, estimate portion grams, and compute nutrition",
    description=(
        "Extends Phase 8 recognition with Phase 9 OpenCV food segmentation, optional reference object scale "
        "calibration, optional depth integration, volume-to-mass conversion (Mass = Volume x Density), "
        "and PostgreSQL per-100g nutrition scaling."
    ),
)
async def analyze_food_portion(
    file: UploadFile = File(...),
    reference_object: Literal["none", "standard_plate", "standard_spoon", "reference_card"] = Form(default="none"),
    reference_known_cm: float | None = Form(default=None, gt=0, le=100),
    estimated_depth_cm: float | None = Form(default=None, gt=0, le=30),
    confirmed_food_id: int | None = Form(default=None, ge=1),
    confirmed_food_name: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext, _content_type = validate_upload_metadata(file)
    contents = await file.read()
    validate_image_size(contents)

    temp_path: Path | None = None
    try:
        temp_path = save_temp_image(contents, ext)

        matched_food: FoodItemResponse | None = None
        suggested_foods: list[FoodItemResponse] = []
        alternatives = []
        recognition_confidence: float | None = None
        low_recognition_confidence = False
        latency_ms = 0.0

        if confirmed_food_id is not None:
            db_food = db.scalar(select(Food).where(Food.food_id == confirmed_food_id))
            if not db_food:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Selected food item ({confirmed_food_id}) was not found in database.",
                )
            fav_ids = _user_favorite_ids(db, current_user)
            matched_food = _serialize_food(db_food, fav_ids)
            predicted_food = matched_food.food_name
            recognition_source = "user_confirmed_food"
        elif confirmed_food_name and confirmed_food_name.strip():
            predicted_food = confirmed_food_name.strip()
            recognition_source = "user_confirmed_food"
            matched_food, suggested_foods = food_recognition_service.match_food_in_database(
                db=db,
                predicted_food_name=predicted_food,
                user_id=current_user.user_id,
            )
        else:
            rec = food_recognition_service.predict_food_image(
                image_source=temp_path,
                db=db,
                user_id=current_user.user_id,
            )
            predicted_food = rec["predicted_food"]
            recognition_confidence = rec["confidence"]
            low_recognition_confidence = rec["low_confidence"]
            alternatives = rec["alternatives"]
            matched_food = rec["matched_food"]
            suggested_foods = rec["suggested_foods"]
            latency_ms = rec["latency_ms"]
            recognition_source = "ai_classifier"

        portion_data = estimate_portion_size(
            image_source=temp_path,
            food_name=predicted_food,
            food_category=matched_food.category if matched_food else None,
            reference_object=reference_object,
            reference_known_cm=reference_known_cm,
            estimated_depth_cm=estimated_depth_cm,
            classification_confidence=recognition_confidence,
        )

        estimated_nutrition: FoodCalculateResponse | None = None
        if matched_food is not None and portion_data["estimated_grams"] is not None:
            estimated_nutrition = _compute_nutrition_from_food(
                food=matched_food,
                quantity_grams=portion_data["estimated_grams"],
            )

        manual_required = bool(
            portion_data["manual_confirmation_required"]
            or matched_food is None
            or low_recognition_confidence
        )

        msg_parts: list[str] = []
        if not portion_data["supported_food_type"]:
            msg_parts.append(
                f"Automatic portion estimation is not supported for '{predicted_food}'. Please select a portion size or enter grams manually."
            )
        elif not portion_data["segmentation_detected"]:
            msg_parts.append(
                "Could not isolate a distinct food region in the photo. Please enter or choose your portion size manually."
            )
        else:
            msg_parts.append(
                f"Estimated approximately {portion_data['estimated_grams']} g of {predicted_food} "
                f"(range {portion_data['min_grams']}–{portion_data['max_grams']} g). Confirm or edit before saving."
            )

        if matched_food is None:
            msg_parts.append(
                f"'{predicted_food}' could not be matched to a single food database row; select a matching food manually to compute nutrition."
            )

        return ScannerAnalyzePortionResponse(
            success=True,
            predicted_food=predicted_food,
            recognition_confidence=recognition_confidence,
            recognition_source=recognition_source,
            low_recognition_confidence=low_recognition_confidence,
            alternatives=alternatives,
            database_match=matched_food is not None,
            matched_food=matched_food,
            suggested_foods=suggested_foods,
            portion=PortionEstimateSchema(**portion_data),
            portion_presets=_build_portion_presets(matched_food),
            estimated_nutrition=estimated_nutrition,
            manual_confirmation_required=manual_required,
            latency_ms=latency_ms,
            message=" ".join(msg_parts),
        )
    finally:
        cleanup_temp_file(temp_path)


@router.post(
    "/recalculate-portion",
    response_model=RecalculatePortionResponse,
    status_code=status.HTTP_200_OK,
    summary="Recalculate nutrition after user portion correction",
    description="Applies user-confirmed gram quantities or Small/Medium/Large portion presets against PostgreSQL per-100g food records.",
)
def recalculate_portion_nutrition(
    payload: RecalculatePortionRequest,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.scalar(select(Food).where(Food.food_id == payload.food_id))
    if not food:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Food item with id {payload.food_id} was not found.",
        )

    grams = float(payload.quantity_grams)
    factor = grams / 100.0

    return RecalculatePortionResponse(
        food_id=food.food_id,
        food_name=food.food_name,
        category=food.category,
        quantity_grams=round(grams, 1),
        quantity_source=payload.quantity_source,
        user_confirmed=True,
        is_estimate=True,
        calories=round(food.calories_per_100g * factor, 1),
        protein=round(food.protein_per_100g * factor, 1),
        carbohydrates=round(food.carbohydrates_per_100g * factor, 1),
        fat=round(food.fat_per_100g * factor, 1),
        fiber=round(food.fiber_per_100g * factor, 1),
        default_serving_size=food.default_serving_size,
        default_serving_unit=food.default_serving_unit,
        note=(
            "User-confirmed portion weight applied to approximate per-100g PostgreSQL food composition values."
        ),
    )

