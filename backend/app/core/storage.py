import shutil
import uuid
from pathlib import Path

from .config import settings

UPLOAD_ROOT = Path(settings.UPLOAD_DIR)


def save_upload(file_bytes: bytes, filename: str, subfolder: str) -> tuple[str, str]:
    """Save uploaded file. Returns (file_path, public_url)."""
    ext = Path(filename).suffix
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest_dir = UPLOAD_ROOT / subfolder
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / unique_name
    dest.write_bytes(file_bytes)
    file_path = str(dest)
    public_url = f"{settings.BASE_URL}/uploads/{subfolder}/{unique_name}"
    return file_path, public_url


def delete_file(file_path: str) -> None:
    p = Path(file_path)
    if p.exists():
        p.unlink()


def get_file_bytes(file_path: str) -> bytes | None:
    p = Path(file_path)
    if p.exists():
        return p.read_bytes()
    return None
