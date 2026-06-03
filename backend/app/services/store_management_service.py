from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitize_user(user: dict | None) -> dict | None:
    if not user:
        return None
    return {k: v for k, v in user.items() if k not in {"password", "password_hash"}}


def validate_coordinates(latitude, longitude) -> bool:
    try:
        lat, lng = float(latitude), float(longitude)
    except (TypeError, ValueError):
        return False
    return -90 <= lat <= 90 and -180 <= lng <= 180


def read_stores() -> list[dict]:
    return read_json("stores.json")


def save_stores(stores: list[dict]) -> None:
    write_json("stores.json", stores)


def read_users() -> list[dict]:
    return read_json("users.json")


def save_users(users: list[dict]) -> None:
    write_json("users.json", users)


def get_store_by_id(store_id: str) -> dict | None:
    return next((s for s in read_stores() if s.get("id") == store_id), None)


def get_store_by_code(store_code: str) -> dict | None:
    return next(
        (s for s in read_stores() if str(s.get("store_code")) == str(store_code)),
        None,
    )


def get_store_staff(store_code: str) -> list[dict]:
    return [
        sanitize_user(u)
        for u in read_users()
        if u.get("role") == "STAFF"
        and str(u.get("store_code")) == str(store_code)
        and u.get("status") == "active"
    ]


def get_store_manager(store_code: str) -> dict | None:
    manager = next(
        (
            u for u in read_users()
            if u.get("role") == "MANAGER"
            and str(u.get("store_code")) == str(store_code)
            and u.get("status") == "active"
        ),
        None,
    )
    return sanitize_user(manager)


# ── List / detail ─────────────────────────────────────────────────────────────

def list_admin_stores() -> list[dict]:
    result = []
    for store in read_stores():
        sc = str(store.get("store_code") or "")
        staff = get_store_staff(sc)
        manager = get_store_manager(sc)
        result.append({
            **store,
            "manager": manager,
            "staff_count": len(staff),
            "geofence_ready": bool(
                validate_coordinates(store.get("latitude"), store.get("longitude"))
                and int(store.get("geofence_radius_meters") or 0) == 200
            ),
        })
    return sorted(result, key=lambda s: str(s.get("store_code") or ""))


def get_admin_store_detail(store_id: str) -> dict:
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    sc = str(store.get("store_code") or "")
    staff = get_store_staff(sc)
    manager = get_store_manager(sc)
    return {
        "store": store,
        "manager": manager,
        "staff_count": len(staff),
        "staff": staff,
        "geofence_ready": bool(
            validate_coordinates(store.get("latitude"), store.get("longitude"))
            and int(store.get("geofence_radius_meters") or 0) == 200
        ),
    }


# ── Create / update / deactivate ─────────────────────────────────────────────

def create_admin_store(payload: dict) -> dict:
    stores = read_stores()
    store_code = str(payload.get("store_code") or "").strip()
    if not store_code:
        raise HTTPException(status_code=400, detail="store_code is required")
    if get_store_by_code(store_code):
        raise HTTPException(status_code=409, detail=f"Store code already exists: {store_code}")

    lat, lng = payload.get("latitude"), payload.get("longitude")
    geo_ok = validate_coordinates(lat, lng)

    store: dict = {
        "id": f"store-{store_code}",
        "store_code": store_code,
        "site_code": payload.get("site_code") or store_code,
        "store_name": payload.get("store_name"),
        "display_name": payload.get("display_name") or payload.get("store_name"),
        "brand_name": payload.get("brand_name") or "HomeTown",
        "store_type": payload.get("store_type") or "large_format_store",
        "zone": payload.get("zone"),
        "region": payload.get("region"),
        "city": payload.get("city"),
        "state": payload.get("state"),
        "address": payload.get("address"),
        "pincode": payload.get("pincode"),
        "latitude": float(lat) if geo_ok else None,
        "longitude": float(lng) if geo_ok else None,
        "geofence_radius_meters": 200,
        "geofence_status": "verified" if geo_ok else "needs_coordinate_verification",
        "manager_id": None,
        "manager_name": None,
        "manager_email": None,
        "manager_mobile": None,
        "status": payload.get("status") or "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    stores.append(store)
    save_stores(stores)

    if payload.get("manager_id"):
        return assign_manager_to_store(store["id"], payload["manager_id"])
    return store


def update_admin_store(store_id: str, payload: dict) -> dict:
    stores = read_stores()
    idx = next((i for i, s in enumerate(stores) if s.get("id") == store_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Store not found")

    clean = {k: v for k, v in payload.items() if v is not None}
    updated = {**stores[idx], **clean, "geofence_radius_meters": 200, "updated_at": now_iso()}

    if "latitude" in clean or "longitude" in clean:
        updated["geofence_status"] = (
            "verified"
            if validate_coordinates(updated.get("latitude"), updated.get("longitude"))
            else "needs_coordinate_verification"
        )

    stores[idx] = updated
    save_stores(stores)
    return updated


def deactivate_admin_store(store_id: str) -> dict:
    return update_admin_store(store_id, {"status": "inactive"})


# ── Geofence verification ─────────────────────────────────────────────────────

def verify_store_geofence(
    store_id: str,
    latitude: float,
    longitude: float,
    note: str | None = None,
) -> dict:
    if not validate_coordinates(latitude, longitude):
        raise HTTPException(status_code=400, detail="Invalid coordinates")
    return update_admin_store(store_id, {
        "latitude": latitude,
        "longitude": longitude,
        "geofence_status": "verified",
        "geofence_verified_at": now_iso(),
        "geofence_verification_note": note,
    })


# ── Manager assignment ────────────────────────────────────────────────────────

def assign_manager_to_store(store_id: str, manager_id: str) -> dict:
    stores = read_stores()
    users = read_users()

    store_idx = next((i for i, s in enumerate(stores) if s.get("id") == store_id), None)
    if store_idx is None:
        raise HTTPException(status_code=404, detail="Store not found")

    mgr_idx = next(
        (
            i for i, u in enumerate(users)
            if u.get("id") == manager_id
            and u.get("role") == "MANAGER"
            and u.get("status") == "active"
        ),
        None,
    )
    if mgr_idx is None:
        raise HTTPException(status_code=404, detail="Active manager not found")

    store = stores[store_idx]
    mgr = users[mgr_idx]

    stores[store_idx] = {
        **store,
        "manager_id": mgr.get("id"),
        "manager_name": mgr.get("full_name"),
        "manager_email": mgr.get("email"),
        "manager_mobile": mgr.get("mobile"),
        "updated_at": now_iso(),
    }
    users[mgr_idx] = {
        **mgr,
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "site_code": store.get("site_code") or store.get("store_code"),
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
        "zone": store.get("zone"),
        "updated_at": now_iso(),
    }

    save_stores(stores)
    save_users(users)
    _upsert_manager_store_mapping(users[mgr_idx], stores[store_idx])
    return stores[store_idx]


def _upsert_manager_store_mapping(manager: dict, store: dict) -> None:
    mappings = read_json("manager_store_mapping.json")
    mapping = {
        "id": f"mapping-{manager.get('id')}-{store.get('id')}",
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "manager_email": manager.get("email"),
        "manager_contact": manager.get("mobile"),
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "site_code": store.get("site_code") or store.get("store_code"),
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
        "zone": store.get("zone"),
        "latitude": store.get("latitude"),
        "longitude": store.get("longitude"),
        "geofence_radius_meters": 200,
        "status": "active",
        "updated_at": now_iso(),
    }
    existing_idx = next(
        (i for i, m in enumerate(mappings) if m.get("manager_id") == manager.get("id")),
        None,
    )
    if existing_idx is None:
        mapping["created_at"] = now_iso()
        mappings.append(mapping)
    else:
        mapping["created_at"] = mappings[existing_idx].get("created_at")
        mappings[existing_idx] = mapping
    write_json("manager_store_mapping.json", mappings)


# ── Store summary / sub-resources ────────────────────────────────────────────

def get_store_summary(store_id: str) -> dict:
    detail = get_admin_store_detail(store_id)
    sc = str(detail["store"].get("store_code") or "")

    monthly_targets = read_json("monthly_targets.json")
    daily_targets = read_json("daily_targets.json")
    weekly_offs = read_json("weekly_offs.json")
    attendance = read_json("attendance_sessions.json")

    detail["summary"] = {
        "monthly_target_records": len([x for x in monthly_targets if str(x.get("store_code")) == sc]),
        "daily_target_records": len([x for x in daily_targets if str(x.get("store_code")) == sc]),
        "weekly_off_records": len([x for x in weekly_offs if str(x.get("store_code")) == sc]),
        "attendance_session_records": len([x for x in attendance if str(x.get("store_code")) == sc]),
    }
    return detail


def get_store_employees(store_id: str) -> list[dict]:
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    return get_store_staff(str(store.get("store_code") or ""))


def get_store_managers(store_id: str) -> list[dict]:
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    sc = str(store.get("store_code") or "")
    return [
        sanitize_user(u)
        for u in read_users()
        if u.get("role") == "MANAGER" and str(u.get("store_code")) == sc
    ]
