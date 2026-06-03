from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
import shutil, uuid
from pathlib import Path

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException
from ...core.config import UPLOAD_PATH
from .models import User
from .schemas import UserOut, UserCreate, UserUpdate, ProfileOut, ProfileUpdateRequest

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
def get_me(current_user=Depends(get_current_active_user)):
    return ApiResponse.ok(UserOut.model_validate(current_user))


@router.get("/profile/me")
def get_profile(current_user=Depends(get_current_active_user)):
    return ApiResponse.ok(ProfileOut.model_validate(current_user))


@router.put("/profile/me")
def update_profile(
    body: ProfileUpdateRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return ApiResponse.ok(ProfileOut.model_validate(current_user), "Profile updated")


@router.post("/profile/photo")
def upload_profile_photo(
    file: UploadFile = File(...),
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    ext = Path(file.filename).suffix.lower() if file.filename else ".jpg"
    filename = f"profile_{current_user.id}_{uuid.uuid4().hex[:8]}{ext}"
    dest = UPLOAD_PATH / "profiles" / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    current_user.profile_photo_url = f"/uploads/profiles/{filename}"
    db.commit()
    return ApiResponse.ok({"profile_photo_url": current_user.profile_photo_url}, "Photo uploaded")


@router.get("")
def list_users(
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "REGIONAL_MANAGER", "STORE_MANAGER")),
):
    users = db.query(User).filter(User.status == "active").all()
    return ApiResponse.ok([UserOut.model_validate(u) for u in users])


@router.get("/{user_id}")
def get_user(
    user_id: str,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "REGIONAL_MANAGER", "STORE_MANAGER")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundException("User")
    return ApiResponse.ok(UserOut.model_validate(user))


@router.post("")
def create_user(
    body: UserCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN")),
):
    user = User(**body.model_dump())
    db.add(user)
    db.commit()
    db.refresh(user)
    return ApiResponse.ok(UserOut.model_validate(user), "User created")


@router.put("/{user_id}")
def update_user(
    user_id: str,
    body: UserUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN")),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundException("User")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return ApiResponse.ok(UserOut.model_validate(user), "User updated")
