from __future__ import annotations

from datetime import datetime

from app.core.exceptions import AppException
from app.core.json_store import (
    append_item,
    find_item_by_id,
    read_json,
    update_item,
)


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def _read_users() -> list[dict]:
    return read_json("users.json")


def _find_staff(staff_id: str) -> dict | None:
    return next(
        (u for u in _read_users() if str(u.get("id")) == str(staff_id)),
        None,
    )


def ensure_manager_can_access_staff(manager: dict, staff: dict) -> None:
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise AppException(403, "Staff does not belong to your store.")


# ── Attendance Corrections ────────────────────────────────────────────────────

def create_attendance_correction_request(staff: dict, payload: dict) -> dict:
    item = {
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "attendance_session_id": payload.get("attendance_session_id"),
        "correction_type": payload.get("correction_type"),
        "requested_check_in_time": payload.get("requested_check_in_time"),
        "requested_check_out_time": payload.get("requested_check_out_time"),
        "reason": payload.get("reason"),
        "proof_url": payload.get("proof_url"),
        "status": "pending",
        "manager_remarks": None,
        "reviewed_by": None,
        "reviewed_at": None,
    }
    return append_item("attendance_corrections.json", item, id_prefix="acorr")


def get_my_attendance_corrections(staff: dict) -> list[dict]:
    records = read_json("attendance_corrections.json")
    return [r for r in records if str(r.get("staff_id")) == str(staff.get("id"))]


def get_manager_attendance_corrections(manager: dict) -> list[dict]:
    records = read_json("attendance_corrections.json")
    return [
        r for r in records
        if str(r.get("store_code")) == str(manager.get("store_code"))
    ]


def approve_attendance_correction(manager: dict, request_id: str, remarks: str | None) -> dict:
    record = find_item_by_id("attendance_corrections.json", request_id)
    if not record:
        raise AppException(404, "Correction request not found.")
    if str(record.get("store_code")) != str(manager.get("store_code")):
        raise AppException(403, "This request does not belong to your store.")
    updated = update_item("attendance_corrections.json", request_id, {
        "status": "approved",
        "manager_remarks": remarks,
        "reviewed_by": manager.get("id"),
        "reviewed_at": now_iso(),
    })
    log_manager_action(manager, "approve_correction", request_id, remarks)
    return updated


def reject_attendance_correction(manager: dict, request_id: str, remarks: str | None) -> dict:
    record = find_item_by_id("attendance_corrections.json", request_id)
    if not record:
        raise AppException(404, "Correction request not found.")
    if str(record.get("store_code")) != str(manager.get("store_code")):
        raise AppException(403, "This request does not belong to your store.")
    updated = update_item("attendance_corrections.json", request_id, {
        "status": "rejected",
        "manager_remarks": remarks,
        "reviewed_by": manager.get("id"),
        "reviewed_at": now_iso(),
    })
    log_manager_action(manager, "reject_correction", request_id, remarks)
    return updated


# ── Leave Requests ────────────────────────────────────────────────────────────

def create_leave_request(staff: dict, payload: dict) -> dict:
    item = {
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "leave_type": payload.get("leave_type"),
        "from_date": payload.get("from_date"),
        "to_date": payload.get("to_date"),
        "reason": payload.get("reason"),
        "proof_url": payload.get("proof_url"),
        "status": "pending",
        "manager_remarks": None,
        "reviewed_by": None,
        "reviewed_at": None,
        "request_source": "app",
    }
    return append_item("leave_requests.json", item, id_prefix="lreq")


def get_my_leave_requests(staff: dict) -> list[dict]:
    records = read_json("leave_requests.json")
    return [
        r for r in records
        if str(r.get("staff_id")) == str(staff.get("id"))
        and r.get("request_source") == "app"
    ]


def get_manager_leave_requests(manager: dict) -> list[dict]:
    records = read_json("leave_requests.json")
    return [
        r for r in records
        if str(r.get("store_code")) == str(manager.get("store_code"))
        and r.get("request_source") == "app"
    ]


def approve_leave_request(manager: dict, leave_id: str, remarks: str | None) -> dict:
    record = find_item_by_id("leave_requests.json", leave_id)
    if not record:
        raise AppException(404, "Leave request not found.")
    if str(record.get("store_code")) != str(manager.get("store_code")):
        raise AppException(403, "This request does not belong to your store.")
    updated = update_item("leave_requests.json", leave_id, {
        "status": "approved",
        "manager_remarks": remarks,
        "reviewed_by": manager.get("id"),
        "reviewed_at": now_iso(),
    })
    log_manager_action(manager, "approve_leave", leave_id, remarks)
    return updated


def reject_leave_request(manager: dict, leave_id: str, remarks: str | None) -> dict:
    record = find_item_by_id("leave_requests.json", leave_id)
    if not record:
        raise AppException(404, "Leave request not found.")
    if str(record.get("store_code")) != str(manager.get("store_code")):
        raise AppException(403, "This request does not belong to your store.")
    updated = update_item("leave_requests.json", leave_id, {
        "status": "rejected",
        "manager_remarks": remarks,
        "reviewed_by": manager.get("id"),
        "reviewed_at": now_iso(),
    })
    log_manager_action(manager, "reject_leave", leave_id, remarks)
    return updated


# ── Admin views ───────────────────────────────────────────────────────────────

def get_admin_attendance_corrections() -> list[dict]:
    return read_json("attendance_corrections.json")


def get_admin_leave_requests() -> list[dict]:
    records = read_json("leave_requests.json")
    return [r for r in records if r.get("request_source") == "app"]


# ── Manager action log ────────────────────────────────────────────────────────

def log_manager_action(manager: dict, action: str, target_id: str, remarks: str | None) -> None:
    append_item("manager_actions.json", {
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "store_code": manager.get("store_code"),
        "action": action,
        "target_id": target_id,
        "remarks": remarks,
    }, id_prefix="mact")
