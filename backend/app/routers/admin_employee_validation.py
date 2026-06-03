from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.json_store import read_json


router = APIRouter()


@router.get("/admin/employees/validate-mapping")
async def validate_employee_mapping(admin=Depends(get_current_admin)):
    users = read_json("users.json")
    stores = read_json("stores.json")
    manager_mappings = read_json("manager_store_mapping.json")

    staff_users = [
        user for user in users
        if user.get("role") == "STAFF"
    ]

    managers = [
        user for user in users
        if user.get("role") == "MANAGER"
    ]

    store_codes = {
        str(store.get("store_code"))
        for store in stores
    }

    manager_by_store_code = {
        str(manager.get("store_code")): manager
        for manager in managers
        if manager.get("status") == "active"
    }

    errors = []
    warnings = []

    for staff in staff_users:
        staff_id = staff.get("id")
        employee_code = staff.get("employee_code")
        store_code = str(staff.get("store_code") or "")

        if not store_code:
            errors.append(
                {
                    "staff_id": staff_id,
                    "employee_code": employee_code,
                    "error": "missing_store_code",
                }
            )
            continue

        if store_code not in store_codes:
            errors.append(
                {
                    "staff_id": staff_id,
                    "employee_code": employee_code,
                    "store_code": store_code,
                    "error": "store_code_not_found_in_stores",
                }
            )

        manager = manager_by_store_code.get(store_code)

        if not manager:
            errors.append(
                {
                    "staff_id": staff_id,
                    "employee_code": employee_code,
                    "store_code": store_code,
                    "error": "manager_not_found_for_store_code",
                }
            )
            continue

        if staff.get("manager_id") != manager.get("id"):
            warnings.append(
                {
                    "staff_id": staff_id,
                    "employee_code": employee_code,
                    "staff_manager_id": staff.get("manager_id"),
                    "expected_manager_id": manager.get("id"),
                    "warning": "manager_id_mismatch",
                }
            )

    store_wise_counts = {}

    for staff in staff_users:
        store_code = str(staff.get("store_code") or "UNKNOWN")

        if store_code not in store_wise_counts:
            store_wise_counts[store_code] = {
                "store_code": store_code,
                "store_name": staff.get("store_name"),
                "manager_id": staff.get("manager_id"),
                "manager_name": staff.get("manager_name"),
                "staff_count": 0,
            }

        store_wise_counts[store_code]["staff_count"] += 1

    return {
        "total_staff": len(staff_users),
        "total_managers": len(managers),
        "total_stores": len(stores),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "store_wise_counts": list(store_wise_counts.values()),
        "manager_mapping_records": len(manager_mappings),
    }
