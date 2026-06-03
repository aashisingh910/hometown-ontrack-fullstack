from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException

from app.core.json_store import read_json, write_json
from app.core.security import hash_password
from app.services.role_classification_service import classify_and_save_employee


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitize_user(user: dict | None) -> dict | None:
    if not user:
        return None
    return {k: v for k, v in user.items() if k not in {"password", "password_hash"}}


def read_users() -> list[dict]:
    return read_json("users.json")


def save_users(users: list[dict]) -> None:
    write_json("users.json", users)


def read_stores() -> list[dict]:
    return read_json("stores.json")


def save_stores(stores: list[dict]) -> None:
    write_json("stores.json", stores)


def get_store_by_id(store_id: str) -> dict | None:
    return next((s for s in read_stores() if s.get("id") == store_id), None)


def get_store_by_code(store_code: str | None) -> dict | None:
    if not store_code:
        return None
    return next(
        (s for s in read_stores() if str(s.get("store_code")) == str(store_code)),
        None,
    )


def get_manager_by_id(manager_id: str) -> dict | None:
    return next(
        (u for u in read_users() if u.get("id") == manager_id and u.get("role") == "MANAGER"),
        None,
    )


def get_manager_by_email(email: str) -> dict | None:
    clean = email.strip().lower()
    return next(
        (u for u in read_users() if str(u.get("email", "")).strip().lower() == clean),
        None,
    )


def _build_manager_id(store_code: str | None, email: str) -> str:
    if store_code:
        return f"manager-{store_code}"
    email_part = email.split("@")[0].replace(".", "-").replace("_", "-")
    return f"manager-{email_part}"


def _build_employee_code(store_code: str | None) -> str:
    if store_code:
        return f"MGR-{store_code}"
    return f"MGR-{int(datetime.now(timezone.utc).timestamp())}"


def _resolve_store(store_id: str | None, store_code: str | None) -> dict | None:
    if store_id:
        s = get_store_by_id(store_id)
        if s:
            return s
    return get_store_by_code(store_code)


# ── List / detail ─────────────────────────────────────────────────────────────

def list_admin_managers() -> list[dict]:
    users = read_users()
    managers = [u for u in users if u.get("role") == "MANAGER"]
    result = []
    for mgr in managers:
        store = _resolve_store(mgr.get("store_id"), mgr.get("store_code"))
        team_count = len([
            u for u in users
            if u.get("role") == "STAFF"
            and str(u.get("store_code")) == str(mgr.get("store_code") or "")
            and u.get("status") == "active"
        ])
        result.append({
            **sanitize_user(mgr),
            "store": store,
            "team_count": team_count,
            "mapping_status": "mapped" if store else "store_missing",
        })
    return sorted(result, key=lambda m: str(m.get("store_code") or ""))


def get_admin_manager_detail(manager_id: str) -> dict:
    mgr = get_manager_by_id(manager_id)
    if not mgr:
        raise HTTPException(status_code=404, detail="Manager not found")
    store = _resolve_store(mgr.get("store_id"), mgr.get("store_code"))
    team = _get_team_by_store_code(str(mgr.get("store_code") or ""))
    return {
        "manager": sanitize_user(mgr),
        "store": store,
        "team_count": len(team),
        "team": team,
    }


def _get_team_by_store_code(store_code: str) -> list[dict]:
    return [
        sanitize_user(u)
        for u in read_users()
        if u.get("role") == "STAFF"
        and str(u.get("store_code")) == store_code
        and u.get("status") == "active"
    ]


# ── Create / update / deactivate ─────────────────────────────────────────────

def create_admin_manager(payload: dict) -> dict:
    users = read_users()
    email = str(payload.get("email") or "").strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="email is required")
    if get_manager_by_email(email):
        raise HTTPException(status_code=409, detail="Email already exists")

    store = _resolve_store(payload.get("store_id"), payload.get("store_code"))
    store_code = store.get("store_code") if store else payload.get("store_code")
    store_id = store.get("id") if store else payload.get("store_id")
    site_code = store.get("site_code") if store else payload.get("site_code")
    store_name = store.get("store_name") if store else payload.get("store_name")

    manager_id = _build_manager_id(store_code, email)
    if get_manager_by_id(manager_id):
        raise HTTPException(status_code=409, detail=f"Manager id already exists: {manager_id}")

    mobile = str(payload.get("mobile") or "").strip()
    if mobile:
        dup = next(
            (u for u in users if str(u.get("mobile", "")).strip() == mobile),
            None,
        )
        if dup:
            raise HTTPException(status_code=409, detail="Mobile number already registered")

    mgr: dict = {
        "id": manager_id,
        "employee_code": payload.get("employee_code") or _build_employee_code(store_code),
        "full_name": payload.get("full_name"),
        "email": email,
        "mobile": mobile or None,
        "password_hash": hash_password(payload.get("password") or "manager@123"),
        "role": "MANAGER",
        "status": payload.get("status") or "active",
        "department": payload.get("department") or "STORE OPERATIONS",
        "designation": payload.get("designation") or "Store Manager",
        "weekly_off": payload.get("weekly_off"),
        "joining_date": payload.get("joining_date"),
        "mobile_login_enabled": True,
        "store_id": store_id,
        "store_code": store_code,
        "site_code": site_code or store_code,
        "store_name": store_name,
        "city": store.get("city") if store else None,
        "state": store.get("state") if store else None,
        "zone": store.get("zone") if store else None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    users.append(mgr)
    save_users(users)

    if store:
        _update_store_manager_fields(store["id"], mgr)
        _upsert_manager_store_mapping(mgr, store)
    classify_and_save_employee(mgr)

    return sanitize_user(mgr)


def update_admin_manager(manager_id: str, payload: dict) -> dict:
    users = read_users()
    idx = next(
        (i for i, u in enumerate(users) if u.get("id") == manager_id and u.get("role") == "MANAGER"),
        None,
    )
    if idx is None:
        raise HTTPException(status_code=404, detail="Manager not found")

    clean = {k: v for k, v in payload.items() if v is not None}

    if "email" in clean:
        clean["email"] = clean["email"].strip().lower()
        dup = next(
            (u for u in users if u.get("id") != manager_id and str(u.get("email", "")).strip().lower() == clean["email"]),
            None,
        )
        if dup:
            raise HTTPException(status_code=409, detail="Email already exists")

    updated = {**users[idx], **clean, "role": "MANAGER", "updated_at": now_iso()}

    store = _resolve_store(updated.get("store_id"), updated.get("store_code"))
    if store:
        updated.update({
            "store_id": store.get("id"),
            "store_code": store.get("store_code"),
            "site_code": store.get("site_code") or store.get("store_code"),
            "store_name": store.get("store_name"),
            "city": store.get("city"),
            "state": store.get("state"),
            "zone": store.get("zone"),
        })

    users[idx] = updated
    save_users(users)

    if store:
        _update_store_manager_fields(store["id"], updated)
        _upsert_manager_store_mapping(updated, store)
    classify_and_save_employee(updated)

    return sanitize_user(updated)


def deactivate_admin_manager(manager_id: str) -> dict:
    return update_admin_manager(manager_id, {"status": "inactive"})


def reset_manager_password(manager_id: str, new_password: str) -> dict:
    users = read_users()
    idx = next(
        (i for i, u in enumerate(users) if u.get("id") == manager_id and u.get("role") == "MANAGER"),
        None,
    )
    if idx is None:
        raise HTTPException(status_code=404, detail="Manager not found")
    users[idx]["password_hash"] = hash_password(new_password)
    users[idx]["updated_at"] = now_iso()
    save_users(users)
    return {"message": "Manager password reset successfully", "manager_id": manager_id}


# ── Store assignment ──────────────────────────────────────────────────────────

def assign_manager_to_store(manager_id: str, store_id: str) -> dict:
    users = read_users()
    stores = read_stores()

    mgr_idx = next(
        (i for i, u in enumerate(users) if u.get("id") == manager_id and u.get("role") == "MANAGER"),
        None,
    )
    if mgr_idx is None:
        raise HTTPException(status_code=404, detail="Manager not found")

    store_idx = next((i for i, s in enumerate(stores) if s.get("id") == store_id), None)
    if store_idx is None:
        raise HTTPException(status_code=404, detail="Store not found")

    store = stores[store_idx]
    users[mgr_idx] = {
        **users[mgr_idx],
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "site_code": store.get("site_code") or store.get("store_code"),
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
        "zone": store.get("zone"),
        "updated_at": now_iso(),
    }
    stores[store_idx] = {
        **stores[store_idx],
        "manager_id": users[mgr_idx].get("id"),
        "manager_name": users[mgr_idx].get("full_name"),
        "manager_email": users[mgr_idx].get("email"),
        "manager_mobile": users[mgr_idx].get("mobile"),
        "updated_at": now_iso(),
    }

    save_users(users)
    save_stores(stores)
    _upsert_manager_store_mapping(users[mgr_idx], stores[store_idx])
    return sanitize_user(users[mgr_idx])


def _update_store_manager_fields(store_id: str, mgr: dict) -> None:
    stores = read_stores()
    idx = next((i for i, s in enumerate(stores) if s.get("id") == store_id), None)
    if idx is None:
        return
    stores[idx] = {
        **stores[idx],
        "manager_id": mgr.get("id"),
        "manager_name": mgr.get("full_name"),
        "manager_email": mgr.get("email"),
        "manager_mobile": mgr.get("mobile"),
        "updated_at": now_iso(),
    }
    save_stores(stores)


def _upsert_manager_store_mapping(mgr: dict, store: dict) -> None:
    mappings = read_json("manager_store_mapping.json")
    mapping = {
        "id": f"mapping-{mgr.get('id')}-{store.get('id')}",
        "manager_id": mgr.get("id"),
        "manager_name": mgr.get("full_name"),
        "manager_email": mgr.get("email"),
        "manager_contact": mgr.get("mobile"),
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
        (i for i, m in enumerate(mappings) if m.get("manager_id") == mgr.get("id")),
        None,
    )
    if existing_idx is None:
        mapping["created_at"] = now_iso()
        mappings.append(mapping)
    else:
        mapping["created_at"] = mappings[existing_idx].get("created_at")
        mappings[existing_idx] = mapping
    write_json("manager_store_mapping.json", mappings)


# ── Sub-resources ─────────────────────────────────────────────────────────────

def get_manager_team(manager_id: str) -> list[dict]:
    mgr = get_manager_by_id(manager_id)
    if not mgr:
        raise HTTPException(status_code=404, detail="Manager not found")
    return _get_team_by_store_code(str(mgr.get("store_code") or ""))


def get_manager_store(manager_id: str) -> dict | None:
    mgr = get_manager_by_id(manager_id)
    if not mgr:
        raise HTTPException(status_code=404, detail="Manager not found")
    return _resolve_store(mgr.get("store_id"), mgr.get("store_code"))


def get_manager_summary(manager_id: str) -> dict:
    mgr = get_manager_by_id(manager_id)
    if not mgr:
        raise HTTPException(status_code=404, detail="Manager not found")

    team = _get_team_by_store_code(str(mgr.get("store_code") or ""))
    store = _resolve_store(mgr.get("store_id"), mgr.get("store_code"))
    sc = str(mgr.get("store_code") or "")

    attendance = read_json("attendance_sessions.json")
    monthly_targets = read_json("monthly_targets.json")
    daily_targets = read_json("daily_targets.json")
    leave_requests = read_json("leave_requests.json")
    actions = read_json("manager_actions.json")

    dept_counts: dict[str, int] = {}
    for staff in team:
        dept = staff.get("department") or "UNKNOWN"
        dept_counts[dept] = dept_counts.get(dept, 0) + 1

    return {
        "manager": sanitize_user(mgr),
        "store": store,
        "team_count": len(team),
        "department_counts": dept_counts,
        "summary": {
            "attendance_session_records": len([x for x in attendance if str(x.get("store_code")) == sc]),
            "monthly_target_records": len([x for x in monthly_targets if str(x.get("store_code")) == sc]),
            "daily_target_records": len([x for x in daily_targets if str(x.get("store_code")) == sc]),
            "leave_request_records": len([x for x in leave_requests if str(x.get("store_code")) == sc]),
            "manager_action_records": len([x for x in actions if x.get("manager_id") == manager_id]),
        },
        "team": team,
    }


def get_manager_actions(manager_id: str) -> list[dict]:
    return [a for a in read_json("manager_actions.json") if a.get("manager_id") == manager_id]
