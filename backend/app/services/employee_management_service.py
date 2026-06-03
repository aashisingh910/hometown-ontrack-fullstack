from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException

from app.core.json_store import read_json, write_json
from app.core.security import hash_password
from app.services.role_classification_service import classify_and_save_employee

DEPARTMENT_TO_ROLE_KEY: dict[str, str] = {
    "FURNITURE": "furniture_sales",
    "HOMEWARE": "homeware_sales",
    "HOME DECOR": "homeware_sales",
    "DESIGN": "design_consultant",
    "OPERATIONS": "store_operations",
    "CASH": "pos_cashier",
    "POS": "pos_cashier",
    "CASHIER": "pos_cashier",
}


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


def get_store_by_id(store_id: str) -> dict | None:
    return next((s for s in read_stores() if s.get("id") == store_id), None)


def get_store_by_code(store_code: str | None) -> dict | None:
    if not store_code:
        return None
    return next(
        (s for s in read_stores() if str(s.get("store_code")) == str(store_code)),
        None,
    )


def _resolve_store(store_id: str | None, store_code: str | None) -> dict | None:
    if store_id:
        s = get_store_by_id(store_id)
        if s:
            return s
    return get_store_by_code(store_code)


def get_active_manager_for_store(store_code: str | None) -> dict | None:
    if not store_code:
        return None
    return next(
        (
            u for u in read_users()
            if u.get("role") == "MANAGER"
            and str(u.get("store_code")) == str(store_code)
            and u.get("status") == "active"
        ),
        None,
    )


def get_employee_by_id(employee_id: str) -> dict | None:
    return next(
        (u for u in read_users() if u.get("id") == employee_id and u.get("role") == "STAFF"),
        None,
    )


def get_employee_by_email(email: str) -> dict | None:
    clean = email.strip().lower()
    return next(
        (u for u in read_users() if str(u.get("email", "")).strip().lower() == clean),
        None,
    )


def get_user_by_mobile(mobile: str) -> dict | None:
    clean = str(mobile).strip()
    return next(
        (u for u in read_users() if str(u.get("mobile", "")).strip() == clean),
        None,
    )


def get_user_by_employee_code(employee_code: str) -> dict | None:
    clean = str(employee_code).strip()
    return next(
        (u for u in read_users() if str(u.get("employee_code", "")).strip() == clean),
        None,
    )


def _derive_role_key(department: str | None) -> str:
    if not department:
        return "store_operations"
    dept = department.upper().strip()
    for key, role_key in DEPARTMENT_TO_ROLE_KEY.items():
        if key in dept:
            return role_key
    return "store_operations"


def _build_employee_code(store_code: str | None) -> str:
    ts = int(datetime.now(timezone.utc).timestamp())
    if store_code:
        return f"EMP-{store_code}-{ts}"
    return f"EMP-{ts}"


def _build_employee_id(employee_code: str) -> str:
    return f"staff-{employee_code.lower().replace(' ', '-')}"


# ── List / detail ─────────────────────────────────────────────────────────────

def list_admin_employees() -> list[dict]:
    users = read_users()
    staff = [u for u in users if u.get("role") == "STAFF"]
    result = []
    for emp in staff:
        store = _resolve_store(emp.get("store_id"), emp.get("store_code"))
        manager = get_active_manager_for_store(emp.get("store_code"))
        result.append({
            **sanitize_user(emp),
            "store": store,
            "manager": sanitize_user(manager),
        })
    return sorted(result, key=lambda e: str(e.get("store_code") or ""))


def get_admin_employee_detail(employee_id: str) -> dict:
    emp = get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    store = _resolve_store(emp.get("store_id"), emp.get("store_code"))
    manager = get_active_manager_for_store(emp.get("store_code"))
    return {
        "employee": sanitize_user(emp),
        "store": store,
        "manager": sanitize_user(manager),
    }


# ── Target seeding ────────────────────────────────────────────────────────────

def _seed_default_employee_target(emp: dict) -> None:
    """Insert a ₹0 placeholder target for a new employee so they appear in the Targets page."""
    from app.services.target_service import (
        current_period_key, read_employee_targets, save_employee_targets,
    )
    period_key = current_period_key()
    employee_code = str(emp.get("employee_code") or "")
    target_id = f"emp-target-{employee_code}-{period_key}"

    targets = read_employee_targets()
    if any(t.get("id") == target_id for t in targets):
        return  # already exists — skip

    targets.append({
        "id": target_id,
        "period_key": period_key,
        "staff_id": emp.get("id"),
        "employee_code": employee_code,
        "staff_name": emp.get("full_name"),
        "store_id": emp.get("store_id"),
        "store_code": str(emp.get("store_code") or ""),
        "store_name": emp.get("store_name"),
        "manager_id": emp.get("manager_id"),
        "manager_name": emp.get("manager_name"),
        "department": emp.get("department"),
        "designation": emp.get("designation"),
        "role_key": emp.get("role_key"),
        "target_type": "sales_target",
        "target_amount": 0.0,
        "achieved_amount": 0.0,
        "achievement_percentage": 0.0,
        "shortfall_amount": 0.0,
        "target_orders": 0,
        "achieved_orders": 0,
        "order_achievement_percentage": 0.0,
        "last_month_target_amount": 0.0,
        "last_month_achieved_amount": 0.0,
        "last_month_achievement_percentage": 0.0,
        "incentive_eligible": False,
        "incentive_amount": 0.0,
        "status": "active",
        "created_by": "admin",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    save_employee_targets(targets)


# ── Create / update / deactivate ─────────────────────────────────────────────

def create_admin_employee(payload: dict) -> dict:
    users = read_users()
    email = str(payload.get("email") or "").strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="email is required")
    if get_employee_by_email(email):
        raise HTTPException(status_code=409, detail="Email already exists")

    mobile = str(payload.get("mobile") or "").strip()
    if mobile and get_user_by_mobile(mobile):
        raise HTTPException(status_code=409, detail="Mobile number already registered")

    employee_code = payload.get("employee_code") or _build_employee_code(payload.get("store_code"))
    if payload.get("employee_code") and get_user_by_employee_code(employee_code):
        raise HTTPException(status_code=409, detail=f"Employee code already exists: {employee_code}")

    store = _resolve_store(payload.get("store_id"), payload.get("store_code"))
    store_code = store.get("store_code") if store else payload.get("store_code")
    store_id = store.get("id") if store else payload.get("store_id")
    store_name = store.get("store_name") if store else payload.get("store_name")
    site_code = store.get("site_code") if store else payload.get("site_code")
    city = store.get("city") if store else None
    state = store.get("state") if store else None
    zone = store.get("zone") if store else None

    # Resolve manager: explicit override → auto from store
    explicit_manager_id = payload.get("manager_id")
    if explicit_manager_id:
        mgr = next(
            (u for u in users if u.get("id") == explicit_manager_id and u.get("role") == "MANAGER"),
            None,
        )
        if not mgr:
            raise HTTPException(status_code=404, detail="Manager not found")
        mgr_store_code = str(mgr.get("store_code") or "")
        if store_code and mgr_store_code and mgr_store_code != str(store_code):
            raise HTTPException(
                status_code=400,
                detail=f"Selected manager belongs to store {mgr_store_code}, not {store_code}",
            )
        manager_id = mgr.get("id")
        manager_name = mgr.get("full_name")
        manager_email = mgr.get("email")
    else:
        manager = get_active_manager_for_store(store_code)
        manager_id = manager.get("id") if manager else None
        manager_name = manager.get("full_name") if manager else None
        manager_email = manager.get("email") if manager else None

    employee_id = _build_employee_id(employee_code)
    if get_employee_by_id(employee_id):
        raise HTTPException(status_code=409, detail=f"Employee id already exists: {employee_id}")

    department = payload.get("department")
    emp: dict = {
        "id": employee_id,
        "employee_code": employee_code,
        "full_name": payload.get("full_name"),
        "email": email,
        "mobile": mobile or None,
        "password_hash": hash_password(payload.get("password") or "staff@123"),
        "role": "STAFF",
        "role_key": _derive_role_key(department),
        "status": payload.get("status") or "active",
        "department": department,
        "designation": payload.get("designation"),
        "weekly_off": payload.get("weekly_off"),
        "joining_date": payload.get("joining_date"),
        "mobile_login_enabled": True,
        "store_id": store_id,
        "store_code": store_code,
        "site_code": site_code or store_code,
        "store_name": store_name,
        "city": city,
        "state": state,
        "zone": zone,
        "manager_id": manager_id,
        "manager_name": manager_name,
        "manager_email": manager_email,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    users.append(emp)
    save_users(users)

    if store:
        upsert_employee_store_mapping(emp, store)
    upsert_employee_profile(emp)
    classify_and_save_employee(emp)
    _seed_default_employee_target(emp)

    return sanitize_user(emp)


def update_admin_employee(employee_id: str, payload: dict) -> dict:
    users = read_users()
    idx = next(
        (i for i, u in enumerate(users) if u.get("id") == employee_id and u.get("role") == "STAFF"),
        None,
    )
    if idx is None:
        raise HTTPException(status_code=404, detail="Employee not found")

    clean = {k: v for k, v in payload.items() if v is not None}

    if "email" in clean:
        clean["email"] = clean["email"].strip().lower()
        dup = next(
            (u for u in users if u.get("id") != employee_id and str(u.get("email", "")).strip().lower() == clean["email"]),
            None,
        )
        if dup:
            raise HTTPException(status_code=409, detail="Email already exists")

    updated = {**users[idx], **clean, "role": "STAFF", "updated_at": now_iso()}

    if "department" in clean:
        updated["role_key"] = _derive_role_key(clean["department"])

    store = _resolve_store(updated.get("store_id"), updated.get("store_code"))
    if store:
        manager = get_active_manager_for_store(store.get("store_code"))
        updated.update({
            "store_id": store.get("id"),
            "store_code": store.get("store_code"),
            "site_code": store.get("site_code") or store.get("store_code"),
            "store_name": store.get("store_name"),
            "city": store.get("city"),
            "state": store.get("state"),
            "zone": store.get("zone"),
            "manager_id": manager.get("id") if manager else updated.get("manager_id"),
            "manager_name": manager.get("full_name") if manager else updated.get("manager_name"),
            "manager_email": manager.get("email") if manager else updated.get("manager_email"),
        })

    users[idx] = updated
    save_users(users)

    if store:
        upsert_employee_store_mapping(updated, store)
    upsert_employee_profile(updated)
    classify_and_save_employee(updated)

    return sanitize_user(updated)


def deactivate_admin_employee(employee_id: str) -> dict:
    return update_admin_employee(employee_id, {"status": "inactive"})


def reset_employee_password(employee_id: str, new_password: str) -> dict:
    users = read_users()
    idx = next(
        (i for i, u in enumerate(users) if u.get("id") == employee_id and u.get("role") == "STAFF"),
        None,
    )
    if idx is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    users[idx]["password_hash"] = hash_password(new_password)
    users[idx]["updated_at"] = now_iso()
    save_users(users)
    return {"message": "Employee password reset successfully", "employee_id": employee_id}


# ── Store / manager assignment ────────────────────────────────────────────────

def assign_employee_to_store(employee_id: str, store_id: str) -> dict:
    users = read_users()
    stores = read_stores()

    emp_idx = next(
        (i for i, u in enumerate(users) if u.get("id") == employee_id and u.get("role") == "STAFF"),
        None,
    )
    if emp_idx is None:
        raise HTTPException(status_code=404, detail="Employee not found")

    store_idx = next((i for i, s in enumerate(stores) if s.get("id") == store_id), None)
    if store_idx is None:
        raise HTTPException(status_code=404, detail="Store not found")

    store = stores[store_idx]
    manager = get_active_manager_for_store(store.get("store_code"))

    users[emp_idx] = {
        **users[emp_idx],
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "site_code": store.get("site_code") or store.get("store_code"),
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
        "zone": store.get("zone"),
        "manager_id": manager.get("id") if manager else None,
        "manager_name": manager.get("full_name") if manager else None,
        "manager_email": manager.get("email") if manager else None,
        "updated_at": now_iso(),
    }
    save_users(users)
    upsert_employee_store_mapping(users[emp_idx], store)
    upsert_employee_profile(users[emp_idx])
    return sanitize_user(users[emp_idx])


def assign_employee_to_manager(employee_id: str, manager_id: str) -> dict:
    users = read_users()

    emp_idx = next(
        (i for i, u in enumerate(users) if u.get("id") == employee_id and u.get("role") == "STAFF"),
        None,
    )
    if emp_idx is None:
        raise HTTPException(status_code=404, detail="Employee not found")

    mgr = next(
        (u for u in users if u.get("id") == manager_id and u.get("role") == "MANAGER"),
        None,
    )
    if not mgr:
        raise HTTPException(status_code=404, detail="Manager not found")

    emp_store_code = str(users[emp_idx].get("store_code") or "")
    mgr_store_code = str(mgr.get("store_code") or "")

    if emp_store_code != mgr_store_code:
        raise HTTPException(
            status_code=400,
            detail=f"Employee store ({emp_store_code}) and manager store ({mgr_store_code}) must match",
        )

    users[emp_idx] = {
        **users[emp_idx],
        "manager_id": mgr.get("id"),
        "manager_name": mgr.get("full_name"),
        "manager_email": mgr.get("email"),
        "updated_at": now_iso(),
    }
    save_users(users)
    upsert_employee_profile(users[emp_idx])
    return sanitize_user(users[emp_idx])


# ── Import ─────────────────────────────────────────────────────────────────────

def import_employees(employees: list[dict]) -> dict:
    created = []
    updated = []
    errors = []

    for emp_data in employees:
        email = str(emp_data.get("email") or "").strip().lower()
        try:
            existing = get_employee_by_email(email)
            if existing:
                result = update_admin_employee(existing["id"], emp_data)
                updated.append(result)
            else:
                result = create_admin_employee(emp_data)
                created.append(result)
        except HTTPException as exc:
            errors.append({"email": email, "error": exc.detail})

    return {
        "created": len(created),
        "updated": len(updated),
        "errors": len(errors),
        "error_details": errors,
    }


# ── Sync helpers ──────────────────────────────────────────────────────────────

def upsert_employee_store_mapping(emp: dict, store: dict) -> None:
    mappings = read_json("employee_store_mapping.json")
    ts = now_iso()
    mapping = {
        "id": f"esm-{emp.get('id')}",
        "employee_id": emp.get("id"),
        "employee_code": emp.get("employee_code"),
        "employee_name": emp.get("full_name"),
        "store_id": store.get("id"),
        "store_code": store.get("store_code"),
        "site_code": store.get("site_code") or store.get("store_code"),
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
        "zone": store.get("zone"),
        "manager_id": emp.get("manager_id"),
        "manager_name": emp.get("manager_name"),
        "latitude": store.get("latitude"),
        "longitude": store.get("longitude"),
        "geofence_radius_meters": 200,
        "status": emp.get("status", "active"),
        "updated_at": ts,
    }
    existing_idx = next(
        (i for i, m in enumerate(mappings) if m.get("employee_id") == emp.get("id")),
        None,
    )
    if existing_idx is None:
        mapping["created_at"] = ts
        mappings.append(mapping)
    else:
        mapping["created_at"] = mappings[existing_idx].get("created_at", ts)
        mappings[existing_idx] = mapping
    write_json("employee_store_mapping.json", mappings)


def upsert_employee_profile(emp: dict) -> None:
    profiles = read_json("employee_profiles.json")
    ts = now_iso()
    profile = {
        "id": f"profile-{emp.get('employee_code')}",
        "staff_id": emp.get("id"),
        "employee_code": emp.get("employee_code"),
        "full_name": emp.get("full_name"),
        "email": emp.get("email"),
        "mobile": emp.get("mobile"),
        "department": emp.get("department"),
        "designation": emp.get("designation"),
        "role_key": emp.get("role_key"),
        "job_status": emp.get("status", "active"),
        "employment_type": emp.get("employment_type") or "full_time",
        "store_id": emp.get("store_id"),
        "store_code": emp.get("store_code"),
        "site_code": emp.get("site_code"),
        "store_name": emp.get("store_name"),
        "city": emp.get("city"),
        "state": emp.get("state"),
        "zone": emp.get("zone"),
        "manager_id": emp.get("manager_id"),
        "manager_name": emp.get("manager_name"),
        "manager_email": emp.get("manager_email"),
        "profile_photo_url": emp.get("profile_photo_url"),
        "updated_at": ts,
    }
    existing_idx = next(
        (i for i, p in enumerate(profiles) if p.get("staff_id") == emp.get("id")),
        None,
    )
    if existing_idx is None:
        profile["created_at"] = ts
        profiles.append(profile)
    else:
        profile["created_at"] = profiles[existing_idx].get("created_at", ts)
        profiles[existing_idx] = {**profiles[existing_idx], **profile}
    write_json("employee_profiles.json", profiles)


# ── Sub-resources ─────────────────────────────────────────────────────────────

def get_employee_profile(employee_id: str) -> dict:
    emp = get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    profiles = read_json("employee_profiles.json")
    profile = next((p for p in profiles if p.get("staff_id") == employee_id), None)
    if not profile:
        upsert_employee_profile(emp)
        profiles = read_json("employee_profiles.json")
        profile = next((p for p in profiles if p.get("staff_id") == employee_id), None)
    return {
        "employee": sanitize_user(emp),
        "profile": profile,
    }


def get_employee_summary(employee_id: str) -> dict:
    emp = get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    employee_code = str(emp.get("employee_code") or "")
    store_code = str(emp.get("store_code") or "")

    def match(item: dict) -> bool:
        return (
            str(item.get("employee_code")) == employee_code
            or item.get("staff_id") == employee_id
            or item.get("user_id") == employee_id
        )

    attendance_count = len([x for x in read_json("attendance_sessions.json") if match(x)])
    target_count = len([x for x in read_json("monthly_targets.json") if match(x)])
    cert_count = len([x for x in read_json("certificates.json") if match(x)])
    incentive_count = len([x for x in read_json("employee_incentives.json") if match(x)])
    course_count = len([x for x in read_json("course_results.json") if match(x)])

    store = _resolve_store(emp.get("store_id"), store_code)
    manager = get_active_manager_for_store(store_code)

    return {
        "employee": sanitize_user(emp),
        "store": store,
        "manager": sanitize_user(manager),
        "summary": {
            "attendance_sessions": attendance_count,
            "monthly_targets": target_count,
            "certificates": cert_count,
            "incentives": incentive_count,
            "courses_attempted": course_count,
        },
    }


def get_employee_targets(employee_id: str) -> dict:
    emp = get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    employee_code = str(emp.get("employee_code") or "")

    def match(item: dict) -> bool:
        return (
            str(item.get("employee_code")) == employee_code
            or item.get("staff_id") == employee_id
        )

    monthly = [x for x in read_json("monthly_targets.json") if match(x)]
    daily = [x for x in read_json("daily_targets.json") if match(x)]

    return {
        "employee": sanitize_user(emp),
        "monthly_targets": monthly,
        "daily_targets": daily,
    }


def get_employee_attendance(employee_id: str) -> dict:
    emp = get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    employee_code = str(emp.get("employee_code") or "")

    def match(item: dict) -> bool:
        return (
            str(item.get("employee_code")) == employee_code
            or item.get("staff_id") == employee_id
            or item.get("user_id") == employee_id
        )

    sessions = [x for x in read_json("attendance_sessions.json") if match(x)]

    return {
        "employee": sanitize_user(emp),
        "attendance_sessions": sessions,
        "total": len(sessions),
    }


def get_employee_courses(employee_id: str) -> dict:
    emp = get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    employee_code = str(emp.get("employee_code") or "")

    def match(item: dict) -> bool:
        return (
            str(item.get("employee_code")) == employee_code
            or item.get("staff_id") == employee_id
            or item.get("user_id") == employee_id
        )

    results = [x for x in read_json("course_results.json") if match(x)]
    certs = [x for x in read_json("certificates.json") if match(x)]

    return {
        "employee": sanitize_user(emp),
        "course_results": results,
        "certificates": certs,
    }


def get_employee_incentives(employee_id: str) -> dict:
    emp = get_employee_by_id(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    employee_code = str(emp.get("employee_code") or "")

    def match(item: dict) -> bool:
        return (
            str(item.get("employee_code")) == employee_code
            or item.get("staff_id") == employee_id
            or item.get("user_id") == employee_id
        )

    incentives = [x for x in read_json("employee_incentives.json") if match(x)]

    return {
        "employee": sanitize_user(emp),
        "incentives": incentives,
        "total": len(incentives),
    }
