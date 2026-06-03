from __future__ import annotations

from fastapi import HTTPException

from app.core.json_store import read_json


def sanitize_user(user: dict | None) -> dict | None:
    if not user:
        return None
    blocked = {"password", "password_hash"}
    return {k: v for k, v in user.items() if k not in blocked}


def get_users():
    return read_json("users.json")


def get_stores():
    return read_json("stores.json")


def get_manager_mappings():
    return read_json("manager_store_mapping.json")


def get_employee_mappings():
    return read_json("employee_store_mapping.json")


def get_staff_users():
    return [
        sanitize_user(user)
        for user in get_users()
        if user.get("role") == "STAFF"
        and user.get("status") == "active"
    ]


def get_manager_users():
    return [
        sanitize_user(user)
        for user in get_users()
        if user.get("role") == "MANAGER"
        and user.get("status") == "active"
    ]


def get_admin_team_mapping_summary() -> dict:
    staff_users = get_staff_users()
    manager_users = get_manager_users()
    stores = get_stores()

    store_wise = {}

    for store in stores:
        store_code = str(store.get("store_code") or "")
        if not store_code:
            continue

        manager = next(
            (m for m in manager_users if str(m.get("store_code")) == store_code),
            None,
        )

        staff = [s for s in staff_users if str(s.get("store_code")) == store_code]

        store_wise[store_code] = {
            "store_id": store.get("id"),
            "store_code": store_code,
            "site_code": store.get("site_code") or store_code,
            "store_name": store.get("store_name"),
            "city": store.get("city"),
            "state": store.get("state"),
            "zone": store.get("zone"),
            "manager_id": manager.get("id") if manager else None,
            "manager_name": manager.get("full_name") if manager else None,
            "manager_email": manager.get("email") if manager else None,
            "staff_count": len(staff),
            "departments": sorted({s.get("department") for s in staff if s.get("department")}),
            "role_keys": sorted({s.get("role_key") for s in staff if s.get("role_key")}),
            "status": "mapped" if manager else "manager_missing",
        }

    total_mapped_staff = len(
        [s for s in staff_users if s.get("store_code") and s.get("manager_id")]
    )

    return {
        "total_stores": len(stores),
        "total_managers": len(manager_users),
        "total_staff": len(staff_users),
        "total_mapped_staff": total_mapped_staff,
        "total_unmapped_staff": len(staff_users) - total_mapped_staff,
        "store_wise": list(store_wise.values()),
    }


def validate_team_mapping() -> dict:
    users = get_users()
    stores = get_stores()

    staff_users = [u for u in users if u.get("role") == "STAFF"]
    managers = [u for u in users if u.get("role") == "MANAGER" and u.get("status") == "active"]

    store_codes = {str(s.get("store_code")) for s in stores if s.get("store_code")}
    managers_by_store_code = {
        str(m.get("store_code")): m for m in managers if m.get("store_code")
    }

    errors = []
    warnings = []

    for staff in staff_users:
        staff_id = staff.get("id")
        employee_code = staff.get("employee_code")
        store_code = str(staff.get("store_code") or "")

        if not staff.get("employee_code"):
            errors.append({"staff_id": staff_id, "error": "missing_employee_code"})

        if not staff.get("role_key"):
            warnings.append({
                "staff_id": staff_id,
                "employee_code": employee_code,
                "warning": "missing_role_key",
            })

        if not store_code:
            errors.append({
                "staff_id": staff_id,
                "employee_code": employee_code,
                "error": "missing_store_code",
            })
            continue

        if store_code not in store_codes:
            errors.append({
                "staff_id": staff_id,
                "employee_code": employee_code,
                "store_code": store_code,
                "error": "store_code_not_found_in_stores_json",
            })

        manager = managers_by_store_code.get(store_code)

        if not manager:
            errors.append({
                "staff_id": staff_id,
                "employee_code": employee_code,
                "store_code": store_code,
                "error": "active_manager_not_found_for_store_code",
            })
            continue

        if staff.get("manager_id") != manager.get("id"):
            errors.append({
                "staff_id": staff_id,
                "employee_code": employee_code,
                "store_code": store_code,
                "current_manager_id": staff.get("manager_id"),
                "expected_manager_id": manager.get("id"),
                "expected_manager_name": manager.get("full_name"),
                "error": "manager_id_mismatch",
            })

        if staff.get("manager_name") != manager.get("full_name"):
            warnings.append({
                "staff_id": staff_id,
                "employee_code": employee_code,
                "current_manager_name": staff.get("manager_name"),
                "expected_manager_name": manager.get("full_name"),
                "warning": "manager_name_mismatch",
            })

    return {
        "total_staff_checked": len(staff_users),
        "total_stores": len(stores),
        "total_managers": len(managers),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def get_team_mapping_by_manager() -> list[dict]:
    managers = get_manager_users()
    staff_users = get_staff_users()

    result = []

    for manager in managers:
        store_code = str(manager.get("store_code") or "")
        staff = [s for s in staff_users if str(s.get("store_code")) == store_code]

        departments: dict[str, int] = {}
        for employee in staff:
            dept = employee.get("department") or "UNKNOWN"
            departments[dept] = departments.get(dept, 0) + 1

        result.append({
            "manager_id": manager.get("id"),
            "manager_name": manager.get("full_name"),
            "manager_email": manager.get("email"),
            "manager_mobile": manager.get("mobile"),
            "store_id": manager.get("store_id"),
            "store_code": manager.get("store_code"),
            "site_code": manager.get("site_code") or manager.get("store_code"),
            "store_name": manager.get("store_name"),
            "city": manager.get("city"),
            "state": manager.get("state"),
            "zone": manager.get("zone"),
            "staff_count": len(staff),
            "department_counts": departments,
            "staff": staff,
        })

    result.sort(key=lambda item: str(item.get("store_code") or ""))
    return result


def get_team_mapping_by_store_code(store_code: str) -> dict:
    managers = get_manager_users()
    staff_users = get_staff_users()
    stores = get_stores()

    store_code_text = str(store_code)

    store = next(
        (s for s in stores if str(s.get("store_code")) == store_code_text), None
    )
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")

    manager = next(
        (m for m in managers if str(m.get("store_code")) == store_code_text), None
    )

    staff = [s for s in staff_users if str(s.get("store_code")) == store_code_text]

    return {
        "store": store,
        "manager": manager,
        "staff_count": len(staff),
        "staff": staff,
    }


def get_manager_team_summary(manager: dict) -> dict:
    staff = get_manager_team(manager)

    department_counts: dict[str, int] = {}
    role_counts: dict[str, int] = {}

    for employee in staff:
        dept = employee.get("department") or "UNKNOWN"
        role_key = employee.get("role_key") or "unknown"
        department_counts[dept] = department_counts.get(dept, 0) + 1
        role_counts[role_key] = role_counts.get(role_key, 0) + 1

    return {
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "store_id": manager.get("store_id"),
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "staff_count": len(staff),
        "department_counts": department_counts,
        "role_counts": role_counts,
        "staff": staff,
    }


def get_manager_team(manager: dict) -> list[dict]:
    staff_users = get_staff_users()
    store_code = str(manager.get("store_code") or "")
    team = [s for s in staff_users if str(s.get("store_code")) == store_code]
    team.sort(key=lambda s: s.get("full_name") or "")
    return team


def get_manager_team_member(manager: dict, staff_id: str) -> dict:
    team = get_manager_team(manager)
    employee = next((s for s in team if s.get("id") == staff_id), None)
    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found in this manager's store",
        )
    return employee


def get_staff_manager(staff: dict) -> dict:
    managers = get_manager_users()

    manager = next(
        (m for m in managers if m.get("id") == staff.get("manager_id")), None
    )
    if not manager:
        manager = next(
            (m for m in managers if str(m.get("store_code")) == str(staff.get("store_code"))),
            None,
        )
    if not manager:
        raise HTTPException(status_code=404, detail="Manager not found for this staff")
    return manager


def get_staff_store(staff: dict) -> dict:
    stores = get_stores()
    store = next(
        (s for s in stores if str(s.get("store_code")) == str(staff.get("store_code"))),
        None,
    )
    if not store:
        raise HTTPException(status_code=404, detail="Store not found for this staff")
    return store
