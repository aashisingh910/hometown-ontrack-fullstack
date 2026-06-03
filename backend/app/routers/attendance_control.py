from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.schemas.attendance_control import (
    ApprovalPayload,
    AttendanceCorrectionCreatePayload,
    LeaveRequestCreatePayload,
)
from app.services.attendance_control_service import (
    approve_attendance_correction,
    approve_leave_request,
    create_attendance_correction_request,
    create_leave_request,
    get_admin_attendance_corrections,
    get_admin_leave_requests,
    get_manager_attendance_corrections,
    get_manager_leave_requests,
    get_my_attendance_corrections,
    get_my_leave_requests,
    reject_attendance_correction,
    reject_leave_request,
)

router = APIRouter()


# ── Staff: Correction Requests ────────────────────────────────────────────────

@router.post("/staff/attendance/correction-request")
async def submit_correction_request(
    payload: AttendanceCorrectionCreatePayload,
    staff=Depends(get_current_staff),
):
    return create_attendance_correction_request(staff, payload.model_dump())


@router.get("/staff/attendance/correction-requests/my")
async def my_correction_requests(staff=Depends(get_current_staff)):
    return get_my_attendance_corrections(staff)


# ── Staff: Leave Requests ─────────────────────────────────────────────────────

@router.post("/staff/leave-requests")
async def submit_leave_request(
    payload: LeaveRequestCreatePayload,
    staff=Depends(get_current_staff),
):
    return create_leave_request(staff, payload.model_dump())


@router.get("/staff/leave-requests/my")
async def my_leave_requests(staff=Depends(get_current_staff)):
    return get_my_leave_requests(staff)


# ── Manager: Correction Requests ──────────────────────────────────────────────

@router.get("/manager/attendance/correction-requests")
async def manager_correction_requests(manager=Depends(get_current_manager)):
    return get_manager_attendance_corrections(manager)


@router.post("/manager/attendance/correction-requests/{request_id}/approve")
async def manager_approve_correction(
    request_id: str,
    payload: ApprovalPayload,
    manager=Depends(get_current_manager),
):
    return approve_attendance_correction(manager, request_id, payload.manager_remarks)


@router.post("/manager/attendance/correction-requests/{request_id}/reject")
async def manager_reject_correction(
    request_id: str,
    payload: ApprovalPayload,
    manager=Depends(get_current_manager),
):
    return reject_attendance_correction(manager, request_id, payload.manager_remarks)


# ── Manager: Leave Requests ───────────────────────────────────────────────────

@router.get("/manager/leave-requests")
async def manager_leave_requests(manager=Depends(get_current_manager)):
    return get_manager_leave_requests(manager)


@router.post("/manager/leave-requests/{leave_id}/approve")
async def manager_approve_leave(
    leave_id: str,
    payload: ApprovalPayload,
    manager=Depends(get_current_manager),
):
    return approve_leave_request(manager, leave_id, payload.manager_remarks)


@router.post("/manager/leave-requests/{leave_id}/reject")
async def manager_reject_leave(
    leave_id: str,
    payload: ApprovalPayload,
    manager=Depends(get_current_manager),
):
    return reject_leave_request(manager, leave_id, payload.manager_remarks)


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/attendance/correction-requests")
async def admin_correction_requests(admin=Depends(get_current_admin)):
    return get_admin_attendance_corrections()


@router.get("/admin/leave-requests")
async def admin_leave_requests(admin=Depends(get_current_admin)):
    return get_admin_leave_requests()
