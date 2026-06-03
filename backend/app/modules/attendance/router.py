from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException
from ...core.notifications import send_notification, get_store_manager_id
from .schemas import CheckInRequest, CheckOutRequest, AttendanceOut, TodayAttendanceOut, CorrectionRequestCreate, CorrectionRequestOut, CorrectionRejectRequest
from .service import check_in, check_out, get_today, get_history
from .models import AttendanceCorrectionRequest
from ..users.models import User

router = APIRouter(prefix="/attendance", tags=["attendance"])


@router.post("/check-in")
def api_check_in(body: CheckInRequest, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    record = check_in(current_user, body.latitude, body.longitude, body.accuracy, body.device_id, body.device_model, db)
    return ApiResponse.ok(AttendanceOut.model_validate(record), "Checked in successfully")


@router.post("/check-out")
def api_check_out(body: CheckOutRequest, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    record = check_out(current_user, body.latitude, body.longitude, db)
    return ApiResponse.ok(AttendanceOut.model_validate(record), "Checked out successfully")


@router.get("/today")
def api_today(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    today_data = get_today(current_user.id, db)
    return ApiResponse.ok(today_data)


@router.get("/history")
def api_history(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    records = get_history(current_user.id, db)
    return ApiResponse.ok([AttendanceOut.model_validate(r) for r in records])


@router.post("/correction-request")
def api_correction_request(body: CorrectionRequestCreate, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    req = AttendanceCorrectionRequest(
        user_id=current_user.id,
        store_id=current_user.store_id,
        correction_type=body.correction_type,
        attendance_date=body.attendance_date,
        reason=body.reason,
        requested_check_in=body.requested_check_in,
        requested_check_out=body.requested_check_out,
        form_status="SUBMITTED",
    )
    db.add(req)
    db.flush()

    mgr_id = get_store_manager_id(current_user.store_id, db)
    if mgr_id:
        send_notification(
            db, mgr_id,
            title=f"Attendance correction request from {current_user.full_name}",
            message=f"{current_user.full_name} submitted a correction for {body.attendance_date}. Reason: {body.reason[:80]}",
            notification_type="attendance",
            deep_link="manager/approvals",
        )

    db.commit()
    db.refresh(req)
    return ApiResponse.ok(CorrectionRequestOut.model_validate(req), "Correction request submitted successfully")


@router.get("/correction-requests")
def api_list_corrections(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    records = (
        db.query(AttendanceCorrectionRequest)
        .filter(AttendanceCorrectionRequest.user_id == current_user.id)
        .order_by(AttendanceCorrectionRequest.created_at.desc())
        .limit(20)
        .all()
    )
    return ApiResponse.ok([CorrectionRequestOut.model_validate(r) for r in records])


@router.get("/manager/correction-requests")
def api_manager_list_corrections(
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
    _=Depends(require_roles("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN")),
):
    records = (
        db.query(AttendanceCorrectionRequest)
        .filter(AttendanceCorrectionRequest.store_id == current_user.store_id)
        .order_by(AttendanceCorrectionRequest.created_at.desc())
        .limit(50)
        .all()
    )
    user_ids = list({r.user_id for r in records})
    users = {u.id: u.full_name for u in db.query(User).filter(User.id.in_(user_ids)).all()}
    result = []
    for r in records:
        out = CorrectionRequestOut.model_validate(r)
        out.staff_name = users.get(r.user_id)
        result.append(out)
    return ApiResponse.ok(result)


@router.post("/manager/correction-requests/{req_id}/approve")
def api_manager_approve_correction(
    req_id: str,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
    _=Depends(require_roles("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN")),
):
    req = db.query(AttendanceCorrectionRequest).filter(AttendanceCorrectionRequest.id == req_id).first()
    if not req:
        raise NotFoundException("Correction request")
    req.status = "approved"
    req.form_status = "APPROVED"
    req.manager_id = current_user.id
    send_notification(
        db, req.user_id,
        title="Attendance correction approved",
        message=f"Your attendance correction for {req.attendance_date} has been approved.",
        notification_type="attendance",
        deep_link="staff/attendance",
    )
    db.commit()
    return ApiResponse.ok(CorrectionRequestOut.model_validate(req), "Approved")


@router.post("/manager/correction-requests/{req_id}/reject")
def api_manager_reject_correction(
    req_id: str,
    body: CorrectionRejectRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
    _=Depends(require_roles("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN")),
):
    req = db.query(AttendanceCorrectionRequest).filter(AttendanceCorrectionRequest.id == req_id).first()
    if not req:
        raise NotFoundException("Correction request")
    req.status = "rejected"
    req.form_status = "REJECTED"
    req.manager_id = current_user.id
    req.manager_remarks = body.remarks
    send_notification(
        db, req.user_id,
        title="Attendance correction rejected",
        message=f"Your attendance correction for {req.attendance_date} was rejected. {('Reason: ' + body.remarks) if body.remarks else ''}",
        notification_type="attendance",
        deep_link="staff/attendance",
    )
    db.commit()
    return ApiResponse.ok(CorrectionRequestOut.model_validate(req), "Rejected")
