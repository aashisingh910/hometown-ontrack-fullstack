"""
Resolves JWT Bearer tokens (and legacy local-token-{user_id} for dev fallback)
to JSON storage users.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any
import json

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.json_store import read_json as _read_json
from app.core.security import decode_token

BASE_DIR = Path(__file__).resolve().parent.parent.parent
USERS_FILE = BASE_DIR / "storage" / "users.json"

UserDict = dict[str, Any]


# ── Low-level JSON helpers (kept for compatibility with modules/auth/router.py) ──

def read_json_users() -> list[dict]:
    if not USERS_FILE.exists():
        return []
    try:
        return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def get_json_user_by_id(user_id: str) -> SimpleNamespace | None:
    users = read_json_users()
    raw = next((u for u in users if u.get("id") == user_id), None)
    if not raw:
        return None
    return _to_namespace(raw)


def get_json_user_by_email(email: str) -> dict | None:
    users = read_json_users()
    return next(
        (u for u in users if u.get("email", "").lower() == email.lower()),
        None,
    )


def _to_namespace(raw: dict) -> SimpleNamespace:
    ns = SimpleNamespace()
    ns.id = raw["id"]
    ns.full_name = raw.get("full_name", "")
    ns.email = raw.get("email")
    ns.mobile = raw.get("mobile", "")
    ns.role = raw.get("role", "STAFF")
    ns.store_code = raw.get("store_code")
    ns.store_id = raw.get("store_id") or (f"store-{raw['store_code']}" if raw.get("store_code") else None)
    ns.store_name = raw.get("store_name")
    ns.city = raw.get("city")
    ns.state = raw.get("state")
    ns.region = raw.get("region")
    ns.department = raw.get("department")
    ns.designation = raw.get("designation")
    ns.employee_code = raw.get("employee_code", "")
    ns.status = raw.get("status", "active")
    ns.region_id = None
    ns.profile_photo_url = None
    ns.date_of_joining = raw.get("joining_date")
    ns.reporting_manager_id = raw.get("reporting_manager_id")
    ns.reporting_manager = raw.get("reporting_manager")
    ns.reporting_manager_email = raw.get("reporting_manager_email")
    ns.must_change_password = raw.get("must_change_password", False)
    ns.team_size = raw.get("team_size", 0)
    ns.attendance_percentage = raw.get("attendance_percentage", 0)
    ns.target_percentage = raw.get("target_percentage", 0)
    ns.courses_completed = raw.get("courses_completed", 0)
    ns.courses_total = raw.get("courses_total", 0)
    ns.assignments_pending = raw.get("assignments_pending", 0)
    ns.certificates_count = raw.get("certificates_count", 0)
    ns._raw = raw
    return ns


# ── New dict-based helpers ────────────────────────────────────────────────────

def sanitize_user(user: UserDict) -> UserDict:
    """Strip sensitive fields before returning user to frontend."""
    safe = dict(user)
    safe.pop("password", None)
    safe.pop("password_hash", None)
    return safe


def _sanitize_db_user(user: object) -> UserDict:
    raw = {
        "id": user.id,
        "employee_code": user.employee_code,
        "full_name": user.full_name,
        "mobile": user.mobile,
        "email": user.email,
        "role": user.role,
        "designation": user.designation,
        "department": user.department,
        "store_id": user.store_id,
        "region_id": user.region_id,
        "profile_photo_url": user.profile_photo_url,
        "date_of_joining": user.date_of_joining,
        "status": user.status,
        "created_at": getattr(user, "created_at", None),
    }
    return raw


def find_user_by_id(user_id: str) -> UserDict | None:
    users = _read_json("users.json")
    for user in users:
        if str(user.get("id")) == str(user_id):
            return user
    return None


def find_user_by_email(email: str) -> UserDict | None:
    users = _read_json("users.json")
    clean = email.strip().lower()
    for user in users:
        if str(user.get("email", "")).strip().lower() == clean:
            return user
    return None


def create_local_access_token(user_id: str) -> str:
    return f"local-token-{user_id}"


def create_local_refresh_token(user_id: str) -> str:
    return f"local-refresh-{user_id}"


def get_user_id_from_local_token(token: str) -> str | None:
    if not token.startswith("local-token-"):
        return None
    return token.replace("local-token-", "", 1)


# ── FastAPI dependency helpers ────────────────────────────────────────────────

async def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> UserDict:
    """
    Accepts JWT Bearer tokens.
    Falls back to legacy local-token-<user_id> for dev convenience.
    """
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")
    try:
        scheme, token = authorization.split(" ", 1)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization format")
    if scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization scheme")

    # ── JWT path ──────────────────────────────────────────────────────────────
    if not token.startswith("local-token-"):
        try:
            payload = decode_token(token)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")

        user = find_user_by_id(str(user_id))
        if user:
            if user.get("is_active") is False or user.get("status") == "inactive":
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
            return sanitize_user(user)

        from ..modules.users.models import User
        db_user = db.query(User).filter(User.id == str(user_id), User.status == "active").first()
        if not db_user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return _sanitize_db_user(db_user)

    # ── Legacy local-token path (dev fallback) ────────────────────────────────
    user_id = get_user_id_from_local_token(token)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = find_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if user.get("is_active") is False or user.get("status") == "inactive":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    return sanitize_user(user)


async def get_current_staff(
    user: UserDict = Depends(get_current_user),
) -> UserDict:
    if str(user.get("role", "")).upper() != "STAFF":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only staff can access this resource")
    return user


async def get_current_manager(
    user: UserDict = Depends(get_current_user),
) -> UserDict:
    if str(user.get("role", "")).upper() != "MANAGER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only managers can access this resource")
    return user


async def get_current_admin(
    user: UserDict = Depends(get_current_user),
) -> UserDict:
    if str(user.get("role", "")).upper() != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user
