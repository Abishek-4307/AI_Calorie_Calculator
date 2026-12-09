"""AI Food Scanner upload and Phase 8 placeholder analysis endpoints."""

from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from app.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_IMAGE_MIME_TYPES,
    MAX_UPLOAD_SIZE_BYTES,
    MAX_UPLOAD_SIZE_MB,
    UPLOAD_DIR,
)
from app.models.user import User
from app.schemas.food_schema import (
    ScannerAnalyzeRequest,
    ScannerAnalyzeResponse,
    ScannerUploadResponse,
)
from app.services.auth_context import get_current_user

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

