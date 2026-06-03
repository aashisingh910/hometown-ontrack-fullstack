import os
import uuid
from fastapi import UploadFile, HTTPException

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_upload(file: UploadFile) -> int:
    """Validate MIME type and file size. Returns size in bytes."""
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="File must be PDF, JPG, PNG, or WEBP.",
        )
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="File extension not allowed.",
        )
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)
    if size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail="File size must be less than 5 MB.",
        )
    return size


def generate_storage_key(user_id: str, folder: str, original_filename: str) -> str:
    """Generate a unique S3/storage key."""
    ext = os.path.splitext(original_filename or "file")[1].lower() or ".bin"
    unique = uuid.uuid4().hex
    return f"{folder}/{user_id}/{unique}{ext}"
