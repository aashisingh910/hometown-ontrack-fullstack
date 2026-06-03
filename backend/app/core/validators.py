import re
from datetime import date
from fastapi import HTTPException, UploadFile

ALLOWED_FILE_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_indian_mobile(value: str | None, field_name: str = "mobile"):
    if not value:
        return
    if not re.match(r"^[6-9]\d{9}$", value):
        raise HTTPException(
            status_code=422,
            detail={field_name: "Please enter a valid 10-digit Indian mobile number."},
        )


def validate_not_future_date(value: date | None, field_name: str):
    if not value:
        return
    if value > date.today():
        raise HTTPException(
            status_code=422,
            detail={field_name: "Date cannot be in the future."},
        )


def validate_date_string(value: str | None, field_name: str = "date"):
    if not value:
        return
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
        raise HTTPException(
            status_code=422,
            detail={field_name: "Date must be in YYYY-MM-DD format."},
        )


def validate_file_type(file: UploadFile):
    if file.content_type not in ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Upload file must be PDF, JPG, PNG, or WEBP.",
        )


def validate_file_size(file: UploadFile) -> int:
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)
    if size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must be less than 5 MB.",
        )
    return size


def validate_text_length(value: str, field_name: str, min_len: int = 0, max_len: int = 10000):
    v = value.strip()
    if min_len and len(v) < min_len:
        raise HTTPException(
            status_code=422,
            detail={field_name: f"Minimum {min_len} characters required."},
        )
    if len(v) > max_len:
        raise HTTPException(
            status_code=422,
            detail={field_name: f"Maximum {max_len} characters allowed."},
        )
