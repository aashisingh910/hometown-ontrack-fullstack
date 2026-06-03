from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException
from .models import Notification
from .schemas import NotificationOut, SendNotificationRequest

router = APIRouter(tags=["notifications"])


@router.get("/notifications/my")
def my_notifications(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    notifs = db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).limit(50).all()
    return ApiResponse.ok([NotificationOut.from_model(n) for n in notifs])


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    notif = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not notif:
        raise NotFoundException("Notification")
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse.ok(NotificationOut.from_model(notif), "Marked as read")


@router.post("/notifications/mark-all-read")
def mark_all_read(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(
        Notification.user_id == current_user.id, Notification.is_read == False
    ).update({"is_read": True, "read_at": datetime.now(timezone.utc)})
    db.commit()
    return ApiResponse.ok(None, "All notifications marked as read")


@router.post("/admin/notifications/send")
def send_notification(
    body: SendNotificationRequest,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "REGIONAL_MANAGER", "STORE_MANAGER")),
):
    notif = Notification(
        user_id=body.user_id,
        title=body.title,
        message=body.message,
        notification_type=body.notification_type,
        deep_link=body.deep_link,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return ApiResponse.ok(NotificationOut.from_model(notif), "Notification sent")
