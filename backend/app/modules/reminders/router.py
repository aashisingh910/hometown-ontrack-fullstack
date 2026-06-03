from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user
from ...core.exceptions import NotFoundException, ForbiddenException
from .models import Reminder
from .schemas import ReminderOut, CreateReminderRequest, UpdateReminderRequest

router = APIRouter(tags=["reminders"])


@router.get("/reminders/my")
def my_reminders(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    items = db.query(Reminder).filter(
        Reminder.user_id == current_user.id,
        Reminder.is_dismissed == False,
    ).order_by(Reminder.remind_at.asc()).all()
    return ApiResponse.ok([ReminderOut.model_validate(r) for r in items])


@router.post("/reminders")
def create_reminder(body: CreateReminderRequest, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    reminder = Reminder(**body.model_dump(), user_id=current_user.id)
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return ApiResponse.ok(ReminderOut.model_validate(reminder), "Reminder created")


@router.put("/reminders/{reminder_id}")
def update_reminder(reminder_id: str, body: UpdateReminderRequest, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise NotFoundException("Reminder")
    if reminder.user_id != current_user.id:
        raise ForbiddenException("Not your reminder")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(reminder, field, value)
    db.commit()
    db.refresh(reminder)
    return ApiResponse.ok(ReminderOut.model_validate(reminder))


@router.patch("/reminders/{reminder_id}/dismiss")
def dismiss_reminder(reminder_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise NotFoundException("Reminder")
    if reminder.user_id != current_user.id:
        raise ForbiddenException("Not your reminder")
    reminder.is_dismissed = True
    reminder.dismissed_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse.ok(None, "Dismissed")


@router.delete("/reminders/{reminder_id}")
def delete_reminder(reminder_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise NotFoundException("Reminder")
    if reminder.user_id != current_user.id:
        raise ForbiddenException("Not your reminder")
    db.delete(reminder)
    db.commit()
    return ApiResponse.ok(None, "Deleted")
