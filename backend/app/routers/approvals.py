from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, read_json, write_json

router = APIRouter()

LeaveType = Literal[
    "casual_leave",
    "sick_leave",
    "emergency_leave",
    "half_day",
    "weekly_off",
    "other",
]

ReviewStatus = Literal["approved", "rejected"]

CorrectionType = Literal[
    "missed_check_in",
    "missed_check_out",
    "wrong_check_in_time",
    "wrong_check_out_time",
    "late_check_in_reason",
    "early_checkout_reason",
]


class LeaveRequestPayload(BaseModel):
    leave_type: LeaveType
    start_date: str
    end_date: str
    reason: str = Field(..., min_length=5, max_length=1500)
    half_day_session: Optional[Literal["first_half", "second_half"]] = None
    attachment_name: Optional[str] = Field(default=None, max_length=255)
    attachment_url: Optional[str] = None


class LeaveReviewPayload(BaseModel):
    status: ReviewStatus
    manager_remarks: Optional[str] = Field(default=None, max_length=1000)


class AttendanceCorrectionPayload(BaseModel):
    attendance_date: str
    correction_type: CorrectionType
    requested_check_in_time: Optional[str] = None
    requested_check_out_time: Optional[str] = None
    reason: str = Field(..., min_length=5, max_length=1500)
    proof_file_name: Optional[str] = Field(default=None, max_length=255)
    proof_file_url: Optional[str] = None


class AttendanceCorrectionReviewPayload(BaseModel):
    status: ReviewStatus
    manager_remarks: Optional[str] = Field(default=None, max_length=1000)


def _validate_date(value: str, field_name: str):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{field_name} must be YYYY-MM-DD")


def _validate_time(value: str | None, field_name: str):
    if not value:
        return
    try:
        datetime.strptime(value, "%H:%M")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{field_name} must be HH:MM")


# ── Staff leave requests ───────────────────────────────────────────────────────

@router.post("/staff/leave-requests", tags=["Approvals"])
async def create_leave_request(
    payload: LeaveRequestPayload,
    staff=Depends(get_current_staff),
):
    start = _validate_date(payload.start_date, "start_date")
    end = _validate_date(payload.end_date, "end_date")
    if end < start:
        raise HTTPException(status_code=400, detail="end_date cannot be before start_date")
    if payload.leave_type == "half_day" and not payload.half_day_session:
        raise HTTPException(status_code=400, detail="half_day_session required for half day leave")

    total_days = 0.5 if payload.leave_type == "half_day" else (end - start).days + 1

    return append_item("leave_requests", {
        "leave_type": payload.leave_type,
        "start_date": payload.start_date,
        "end_date": payload.end_date,
        "total_days": total_days,
        "half_day_session": payload.half_day_session,
        "reason": payload.reason.strip(),
        "attachment_name": payload.attachment_name,
        "attachment_url": payload.attachment_url,
        "staff_id": staff.get("id"),
        "staff_name": staff.get("full_name"),
        "staff_email": staff.get("email"),
        "employee_code": staff.get("employee_code"),
        "store_code": staff.get("store_code"),
        "store_id": staff.get("store_id"),
        "store_name": staff.get("store_name"),
        "status": "pending",
        "manager_remarks": None,
        "reviewed_by": None,
        "reviewed_by_name": None,
        "reviewed_at": None,
    }, id_prefix="leave")


@router.get("/staff/leave-requests/my", tags=["Approvals"])
async def get_my_leave_requests(staff=Depends(get_current_staff)):
    all_requests = read_json("leave_requests")
    result = [r for r in all_requests if r.get("staff_id") == staff.get("id")]
    status_order = {"pending": 0, "approved": 1, "rejected": 2}
    result.sort(key=lambda r: (status_order.get(r.get("status", ""), 9), r.get("created_at", "")))
    return result


@router.get("/manager/leave-requests", tags=["Approvals"])
async def get_manager_leave_requests(manager=Depends(get_current_manager)):
    all_requests = read_json("leave_requests")
    result = [r for r in all_requests if r.get("store_code") == manager.get("store_code")]
    status_order = {"pending": 0, "approved": 1, "rejected": 2}
    result.sort(key=lambda r: (status_order.get(r.get("status", ""), 9), r.get("created_at", "")))
    return result


@router.post("/manager/leave-requests/{request_id}/review", tags=["Approvals"])
async def review_leave_request(
    request_id: str,
    payload: LeaveReviewPayload,
    manager=Depends(get_current_manager),
):
    requests = read_json("leave_requests")
    idx = next((i for i, r in enumerate(requests) if r.get("id") == request_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Leave request not found")

    req = requests[idx]
    if req.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="Request does not belong to your store")
    if payload.status == "rejected" and not payload.manager_remarks:
        raise HTTPException(status_code=400, detail="Remarks required when rejecting")

    updated = {
        **req,
        "status": payload.status,
        "manager_remarks": payload.manager_remarks.strip() if payload.manager_remarks else None,
        "reviewed_by": manager.get("id"),
        "reviewed_by_name": manager.get("full_name"),
        "reviewed_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    requests[idx] = updated
    write_json("leave_requests", requests)
    return updated


# ── Staff attendance corrections ───────────────────────────────────────────────

@router.post("/staff/attendance-corrections", tags=["Approvals"])
async def create_attendance_correction(
    payload: AttendanceCorrectionPayload,
    staff=Depends(get_current_staff),
):
    _validate_date(payload.attendance_date, "attendance_date")
    _validate_time(payload.requested_check_in_time, "requested_check_in_time")
    _validate_time(payload.requested_check_out_time, "requested_check_out_time")

    needs_check_in = payload.correction_type in ("missed_check_in", "wrong_check_in_time", "late_check_in_reason")
    needs_check_out = payload.correction_type in ("missed_check_out", "wrong_check_out_time", "early_checkout_reason")

    if needs_check_in and not payload.requested_check_in_time:
        raise HTTPException(status_code=400, detail="requested_check_in_time required for this correction type")
    if needs_check_out and not payload.requested_check_out_time:
        raise HTTPException(status_code=400, detail="requested_check_out_time required for this correction type")

    # Look up attendance record for that date if it exists
    attendance = read_json("attendance")
    existing = next(
        (a for a in attendance
         if a.get("staff_id") == staff.get("id") and a.get("attendance_date") == payload.attendance_date),
        None,
    )

    return append_item("attendance_corrections", {
        "attendance_date": payload.attendance_date,
        "correction_type": payload.correction_type,
        "requested_check_in_time": payload.requested_check_in_time,
        "requested_check_out_time": payload.requested_check_out_time,
        "reason": payload.reason.strip(),
        "proof_file_name": payload.proof_file_name,
        "proof_file_url": payload.proof_file_url,
        "attendance_id": existing.get("id") if existing else None,
        "current_check_in_time": existing.get("check_in_time") if existing else None,
        "current_check_out_time": existing.get("check_out_time") if existing else None,
        "staff_id": staff.get("id"),
        "staff_name": staff.get("full_name"),
        "staff_email": staff.get("email"),
        "employee_code": staff.get("employee_code"),
        "store_code": staff.get("store_code"),
        "store_id": staff.get("store_id"),
        "store_name": staff.get("store_name"),
        "status": "pending",
        "manager_remarks": None,
        "reviewed_by": None,
        "reviewed_by_name": None,
        "reviewed_at": None,
    }, id_prefix="correction")


@router.get("/staff/attendance-corrections/my", tags=["Approvals"])
async def get_my_attendance_corrections(staff=Depends(get_current_staff)):
    all_corrections = read_json("attendance_corrections")
    result = [c for c in all_corrections if c.get("staff_id") == staff.get("id")]
    status_order = {"pending": 0, "approved": 1, "rejected": 2}
    result.sort(key=lambda c: (status_order.get(c.get("status", ""), 9), c.get("created_at", "")))
    return result


@router.get("/manager/attendance-corrections", tags=["Approvals"])
async def get_manager_attendance_corrections(manager=Depends(get_current_manager)):
    all_corrections = read_json("attendance_corrections")
    result = [c for c in all_corrections if c.get("store_code") == manager.get("store_code")]
    status_order = {"pending": 0, "approved": 1, "rejected": 2}
    result.sort(key=lambda c: (status_order.get(c.get("status", ""), 9), c.get("created_at", "")))
    return result


@router.post("/manager/attendance-corrections/{correction_id}/review", tags=["Approvals"])
async def review_attendance_correction(
    correction_id: str,
    payload: AttendanceCorrectionReviewPayload,
    manager=Depends(get_current_manager),
):
    corrections = read_json("attendance_corrections")
    idx = next((i for i, c in enumerate(corrections) if c.get("id") == correction_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Correction not found")

    corr = corrections[idx]
    if corr.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="Request does not belong to your store")
    if payload.status == "rejected" and not payload.manager_remarks:
        raise HTTPException(status_code=400, detail="Remarks required when rejecting")

    updated = {
        **corr,
        "status": payload.status,
        "manager_remarks": payload.manager_remarks.strip() if payload.manager_remarks else None,
        "reviewed_by": manager.get("id"),
        "reviewed_by_name": manager.get("full_name"),
        "reviewed_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    corrections[idx] = updated
    write_json("attendance_corrections", corrections)
    return updated
