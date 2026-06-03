from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException, ForbiddenException
from .models import Alert
from .schemas import AlertOut, CreateAlertRequest

router = APIRouter(tags=["alerts"])


@router.get("/alerts/my")
def my_alerts(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    items = db.query(Alert).filter(
        Alert.user_id == current_user.id
    ).order_by(Alert.created_at.desc()).all()
    return ApiResponse.ok([AlertOut.model_validate(a) for a in items])


@router.get("/alerts/my/unacknowledged")
def my_unacknowledged_alerts(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    items = db.query(Alert).filter(
        Alert.user_id == current_user.id,
        Alert.is_acknowledged == False,
    ).order_by(Alert.created_at.desc()).all()
    return ApiResponse.ok([AlertOut.model_validate(a) for a in items])


@router.patch("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise NotFoundException("Alert")
    if alert.user_id != current_user.id:
        raise ForbiddenException("Not your alert")
    alert.is_acknowledged = True
    alert.acknowledged_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse.ok(AlertOut.model_validate(alert), "Acknowledged")


@router.post("/alerts/acknowledge-all")
def acknowledge_all(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    db.query(Alert).filter(
        Alert.user_id == current_user.id,
        Alert.is_acknowledged == False,
    ).update({"is_acknowledged": True, "acknowledged_at": datetime.now(timezone.utc)})
    db.commit()
    return ApiResponse.ok(None, "All acknowledged")


@router.post("/admin/alerts")
def create_alert(
    body: CreateAlertRequest,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "STORE_MANAGER", "REGIONAL_MANAGER")),
):
    alert = Alert(**body.model_dump())
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return ApiResponse.ok(AlertOut.model_validate(alert), "Alert created")
