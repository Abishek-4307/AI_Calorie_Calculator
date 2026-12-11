"""
Image validation, safe temporary storage/cleanup, decoding, and preprocessing service
for Phase 8 AI Food Image Recognition.
"""

from io import BytesIO
from pathlib import Path
import uuid

import cv2
from fastapi import HTTPException, UploadFile, status
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_IMAGE_MIME_TYPES,
    MAX_IMAGE_DIMENSION,
    MAX_UPLOAD_SIZE_BYTES,
    MAX_UPLOAD_SIZE_MB,
    MIN_IMAGE_DIMENSION,
    UPLOAD_DIR,
)


def validate_upload_metadata(file: UploadFile) -> tuple[str, str]:
    """Validate uploaded filename extension and MIME content type."""
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide an image file to analyze.",
        )

    extension = Path(file.filename).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Allowed formats: JPG, JPEG, PNG, and WEBP.",
        )

    content_type = (file.content_type or "").lower().strip()
    if content_type and content_type not in ALLOWED_IMAGE_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image content type. Allowed types: image/jpeg, image/png, image/webp.",
        )

    return extension, content_type or "application/octet-stream"


def validate_image_size(contents: bytes) -> int:
    """Ensure uploaded image is non-empty and within the maximum upload limit."""
    size_bytes = len(contents)
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )

    if size_bytes > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image file exceeds maximum allowed size of {MAX_UPLOAD_SIZE_MB} MB.",
        )
    return size_bytes


def save_temp_image(contents: bytes, extension: str) -> Path:
    """Write validated image bytes to a randomized temporary file inside UPLOAD_DIR."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_ext = extension if extension in ALLOWED_IMAGE_EXTENSIONS else ".jpg"
    temp_path = UPLOAD_DIR / f"scan_{uuid.uuid4().hex}{safe_ext}"
    temp_path.write_bytes(contents)
    return temp_path


def cleanup_temp_file(path: Path | None) -> None:
    """Safely delete a temporary uploaded image after inference completes or fails."""
    if not path:
        return
    try:
        if path.exists() and path.is_file():
            path.unlink()
    except OSError:
        # Never mask an API response because temporary cleanup hit an OS lock
        pass


def decode_and_validate_image(contents: bytes) -> Image.Image:
    """
    Verify and decode raw bytes into an RGB PIL Image, validating pixel dimensions
    and rejecting truncated, corrupted, or non-image payloads.
    """
    validate_image_size(contents)

    try:
        with Image.open(BytesIO(contents)) as probe:
            probe.verify()

        with Image.open(BytesIO(contents)) as decoded:
            decoded = ImageOps.exif_transpose(decoded)
            decoded.load()
            width, height = decoded.size
            rgb_image = decoded.convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file. Please upload a valid JPG, PNG, or WEBP image.",
        ) from exc

    if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Image dimensions ({width}x{height}) are too small. "
                f"Minimum required size is {MIN_IMAGE_DIMENSION}x{MIN_IMAGE_DIMENSION} pixels."
            ),
        )

    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Image dimensions ({width}x{height}) exceed the maximum allowed "
                f"{MAX_IMAGE_DIMENSION}x{MAX_IMAGE_DIMENSION} pixels."
            ),
        )

    return rgb_image


def preprocess_for_mobilenetv2(
    image_source: bytes | Path | Image.Image,
    target_width: int = 224,
    target_height: int = 224,
) -> np.ndarray:
    """
    Convert an image (bytes, temp Path, or PIL Image) into a MobileNetV2-ready
    float32 tensor of shape (1, target_height, target_width, 3) normalized to [-1, 1].
    """
    if isinstance(image_source, Path):
        if not image_source.exists():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Temporary image file could not be read.",
            )
        rgb_image = decode_and_validate_image(image_source.read_bytes())
    elif isinstance(image_source, (bytes, bytearray)):
        rgb_image = decode_and_validate_image(bytes(image_source))
    elif isinstance(image_source, Image.Image):
        rgb_image = image_source.convert("RGB")
    else:
        raise ValueError("Unsupported image_source type for preprocessing.")

    rgb_array = np.asarray(rgb_image, dtype=np.uint8)
    interpolation = (
        cv2.INTER_AREA
        if rgb_array.shape[0] >= target_height and rgb_array.shape[1] >= target_width
        else cv2.INTER_LINEAR
    )
    resized = cv2.resize(rgb_array, (target_width, target_height), interpolation=interpolation)

    # MobileNetV2 preprocess_input scales [0, 255] -> [-1.0, 1.0]
    normalized = (resized.astype(np.float32) / 127.5) - 1.0
    batch = np.expand_dims(normalized, axis=0)
    expected_shape = (1, target_height, target_width, 3)
    if batch.shape != expected_shape or batch.dtype != np.float32:
        raise ValueError(f"Invalid preprocessed tensor shape/dtype: {batch.shape}, {batch.dtype}")
    if not np.all(np.isfinite(batch)):
        raise ValueError("Preprocessed image tensor contains non-finite values.")
    return batch

