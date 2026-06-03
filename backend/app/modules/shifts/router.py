from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException, BadRequestException
from ...core.notifications import send_notification
from ..users.models import User
from .models import ShiftDuty
from .schemas import ShiftDutyCreate, ShiftDutyOut

router = APIRouter(tags=["shifts"])

_MANAGER_ROLES = ("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN")


@router.post("/manager/shifts/assign")
def assign_shift_duty(
    body: ShiftDutyCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user),
    _=Depends(require_roles(*_MANAGER_ROLES)),
):
    staff = db.query(User).filter(
        User.id == body.assigned_to_id,
        User.store_id == current_user.store_id,
        User.status == "active",
    ).first()
    if not staff:
        raise BadRequestException("Staff member not found in your store")

    duty = ShiftDuty(
        store_id=current_user.store_id,
        assigned_by_id=current_user.id,
        assigned_by_name=current_user.full_name,
        assigned_to_id=body.assigned_to_id,
        assigned_to_name=staff.full_name,
        shift_date=body.shift_date,
        shift_start=body.shift_start,
        shift_end=body.shift_end,
        description=body.description,
        status="assigned",
    )
    db.add(duty)
    db.flush()

    send_notification(
        db, body.assigned_to_id,
        title="Shift duty assigned",
        message=f"You have been assigned a shift on {body.shift_date} ({body.shift_start}–{body.shift_end}). {body.description or ''}".strip(),
        notification_type="shift",
        deep_link="staff/duties",
    )

    db.commit()
    db.refresh(duty)
    return ApiResponse.ok(ShiftDutyOut.model_validate(duty), "Shift duty assigned")


@router.get("/manager/shifts")
def list_store_duties(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user),
    _=Depends(require_roles(*_MANAGER_ROLES)),
):
    duties = (
        db.query(ShiftDuty)
        .filter(ShiftDuty.store_id == current_user.store_id)
        .order_by(ShiftDuty.shift_date.desc(), ShiftDuty.shift_start)
        .limit(100)
        .all()
    )
    return ApiResponse.ok([ShiftDutyOut.model_validate(d) for d in duties])


@router.get("/shifts/my")
def my_duties(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    duties = (
        db.query(ShiftDuty)
        .filter(ShiftDuty.assigned_to_id == current_user.id)
        .order_by(ShiftDuty.shift_date.desc())
        .limit(50)
        .all()
    )
    return ApiResponse.ok([ShiftDutyOut.model_validate(d) for d in duties])


@router.post("/shifts/{duty_id}/acknowledge")
def acknowledge_duty(
    duty_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    duty = db.query(ShiftDuty).filter(
        ShiftDuty.id == duty_id,
        ShiftDuty.assigned_to_id == current_user.id,
    ).first()
    if not duty:
        raise NotFoundException("Shift duty")
    duty.status = "acknowledged"
    db.commit()
    return ApiResponse.ok(ShiftDutyOut.model_validate(duty), "Acknowledged")
