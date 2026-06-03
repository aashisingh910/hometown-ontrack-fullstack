from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.core.json_store import read_json, write_json, upsert_item, update_item
from app.core.security import hash_password
from app.services.store_service import get_store_by_id, get_store_by_code


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return re.sub(r"-+", "-", value).strip("-")


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def sanitize_user(user: dict) -> dict:
    return {k: v for k, v in user.items() if k not in {"password", "password_hash"}}


def _all_users() -> list[dict]:
    return read_json("users")


def _save_users(users: list[dict]) -> None:
    write_json("users", users)


def get_all_managers() -> list[dict]:
    users = _all_users()
    managers = [sanitize_user(u) for u in users if u.get("role") == "MANAGER"]
    managers.sort(key=lambda m: m.get("store_name") or m.get("full_name") or "")
    return managers


def get_manager_by_id(manager_id: str) -> dict | None:
    users = _all_users()
    m = next((u for u in users if u.get("id") == manager_id and u.get("role") == "MANAGER"), None)
    return sanitize_user(m) if m else None


def get_raw_manager_by_id(manager_id: str) -> dict | None:
    users = _all_users()
    return next((u for u in users if u.get("id") == manager_id and u.get("role") == "MANAGER"), None)


def find_user_by_email(email: str) -> dict | None:
    normalized = _normalize_email(email)
    return next((u for u in _all_users() if _normalize_email(str(u.get("email", ""))) == normalized), None)


def _build_manager_id(store_code: str | None, full_name: str) -> str:
    base = store_code or full_name
    return f"manager-{_slugify(base)}"


def _build_employee_code(store_code: str | None) -> str:
    if not store_code:
        return f"MGR-{int(datetime.now(timezone.utc).timestamp())}"
    clean = re.sub(r"[^A-Z0-9]+", "-", store_code.upper()).strip("-")
    return f"MGR-{clean}"


def create_manager(payload: dict) -> dict:
    email = _normalize_email(payload["email"])
    if find_user_by_email(email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")

    store = None
    if payload.get("store_id"):
        try:
            store = get_store_by_id(payload["store_id"])
        except HTTPException:
            pass
    if not store and payload.get("store_code"):
        try:
            store = get_store_by_code(payload["store_code"])
        except HTTPException:
            pass

    store_code = (store or {}).get("store_code") or payload.get("store_code")
    store_id = (store or {}).get("id") or payload.get("store_id")
    store_name = (store or {}).get("store_name") or payload.get("store_name")

    manager_id = payload.get("id") or _build_manager_id(store_code, payload["full_name"])
    now = _now()

    record = {
        "id": manager_id,
        "employee_code": payload.get("employee_code") or _build_employee_code(store_code),
        "full_name": payload["full_name"],
        "email": email,
        "mobile": payload.get("mobile"),
        "password_hash": hash_password(payload.get("password") or "manager@123"),
        "role": "MANAGER",
        "status": payload.get("status") or "active",
        "department": payload.get("department") or "STORE OPERATIONS",
        "designation": payload.get("designation") or "Store Manager",
        "store_id": store_id,
        "store_code": store_code,
        "site_code": payload.get("site_code") or store_code,
        "store_name": store_name,
        "city": (store or {}).get("city") or payload.get("city"),
        "state": (store or {}).get("state") or payload.get("state"),
        "zone": payload.get("zone"),
        "created_at": now,
        "updated_at": now,
    }

    saved = upsert_item("users", "id", manager_id, record)
    if store:
        upsert_manager_store_mapping(saved, store)
    return sanitize_user(saved)


def update_manager(manager_id: str, updates: dict) -> dict:
    users = _all_users()
    idx = next((i for i, u in enumerate(users) if u.get("id") == manager_id and u.get("role") == "MANAGER"), None)
    if idx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manager not found")

    if "email" in updates:
        new_email = _normalize_email(updates["email"])
        dup = next((u for u in users if u.get("id") != manager_id
                    and _normalize_email(str(u.get("email", ""))) == new_email), None)
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")
        updates["email"] = new_email

    updated = {**users[idx], **{k: v for k, v in updates.items() if v is not None},
               "role": "MANAGER", "updated_at": _now()}
    users[idx] = updated
    _save_users(users)

    store = None
    if updated.get("store_id"):
        try:
            store = get_store_by_id(updated["store_id"])
        except HTTPException:
            pass
    if not store and updated.get("store_code"):
        try:
            store = get_store_by_code(updated["store_code"])
        except HTTPException:
            pass
    if store:
        upsert_manager_store_mapping(updated, store)

    return sanitize_user(updated)


def deactivate_manager(manager_id: str) -> dict:
    return update_manager(manager_id, {"status": "inactive"})


def assign_manager_to_store(manager_id: str, store_id: str) -> dict:
    store = get_store_by_id(store_id)
    return update_manager(manager_id, {
        "store_id": store["id"],
        "store_code": store.get("store_code"),
        "site_code": store.get("store_code"),
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
    })


def upsert_manager_store_mapping(manager: dict, store: dict) -> dict:
    mapping = {
        "id": f"mapping-{manager['id']}-{store['id']}",
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "manager_email": manager.get("email"),
        "manager_contact": manager.get("mobile"),
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "site_code": store.get("store_code"),
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
        "zone": manager.get("zone"),
        "latitude": store.get("latitude"),
        "longitude": store.get("longitude"),
        "geofence_radius_meters": store.get("geofence_radius_meters", 200),
        "status": "active",
    }
    return upsert_item("manager_store_mapping", "manager_id", manager["id"], mapping)


def get_my_manager_profile(manager: dict) -> dict:
    store = None
    if manager.get("store_id"):
        try:
            store = get_store_by_id(manager["store_id"])
        except HTTPException:
            pass
    return {"manager": sanitize_user(manager), "store": store}


def import_managers(managers_payload: list[dict]) -> dict:
    imported, skipped, errors = [], [], []
    for payload in managers_payload:
        try:
            existing_by_id = get_raw_manager_by_id(payload.get("id", "")) if payload.get("id") else None
            if existing_by_id:
                updated = update_manager(existing_by_id["id"], {
                    "email": payload.get("email", existing_by_id["email"]),
                    "mobile": payload.get("mobile"),
                    "zone": payload.get("zone"),
                    "site_code": payload.get("site_code"),
                    "employee_code": payload.get("employee_code"),
                })
                imported.append(updated)
                continue

            email = _normalize_email(payload.get("email", ""))
            if find_user_by_email(email):
                skipped.append({"email": email, "reason": "duplicate_email"})
                continue

            manager = create_manager(payload)
            imported.append(manager)
        except Exception as exc:
            errors.append({"manager": payload.get("id") or payload.get("email"), "error": str(exc)})

    return {
        "imported_count": len(imported),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "imported": imported,
        "skipped": skipped,
        "errors": errors,
    }
