from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff, get_current_user
from app.core.json_store import append_item, read_json, write_json
from app.schemas.notification import NotificationCreatePayload as AdminNotifPayload, NotificationReadPayload, PushTokenPayload
from app.services.notification_service import (
    create_notification as svc_create_notification,
    get_admin_notification_summary,
    get_my_notifications as svc_get_my_notifications,
    mark_all_read as svc_mark_all_read,
    mark_notifications_read,
    register_push_token,
)


router = APIRouter()


NotificationAudience = Literal["staff", "manager", "store", "individual"]
NotificationPriority = Literal["low", "medium", "high", "urgent"]
NotificationType = Literal[
    "assignment", "course", "quiz", "checklist", "attendance", "approval",
    "ticket", "announcement", "performance_alert", "coaching", "reward",
    "certificate", "report", "reminder", "system", "general",
]

ReminderCategory = Literal[
    "Training Reminder", "Target Follow-up", "Checklist Reminder",
    "Document Reminder", "Attendance Reminder", "Customer Follow-up",
    "Store Operations", "Compliance", "General",
]

ReminderStatus = Literal["pending", "completed", "overdue"]


class NotificationCreatePayload(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    message: str = Field(..., min_length=3, max_length=1500)
    notification_type: NotificationType = "general"
    priority: NotificationPriority = "medium"
    audience: NotificationAudience = "store"
    recipient_ids: list[str] = Field(default_factory=list)
    action_label: Optional[str] = Field(default=None, max_length=80)
    action_route: Optional[str] = Field(default=None, max_length=255)
    source_module: Optional[str] = None
    source_id: Optional[str] = None


class ReminderCreatePayload(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=3, max_length=1500)
    category: ReminderCategory = "General"
    priority: NotificationPriority = "medium"
    due_date: str
    due_time: Optional[str] = Field(default=None, max_length=10)
    assigned_to: list[str] = Field(default_factory=list)
    action_route: Optional[str] = Field(default=None, max_length=255)


def validate_date(value: str, field_name: str):
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{field_name} must be in YYYY-MM-DD format")


def validate_time(value: str | None, field_name: str):
    if not value:
        return
    try:
        datetime.strptime(value, "%H:%M")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{field_name} must be in HH:MM format")


def get_store_staff(store_code: str) -> list[dict]:
    users = read_json("users.json")
    return [
        user for user in users
        if user.get("role") == "STAFF"
        and user.get("store_code") == store_code
        and user.get("status", "active") == "active"
    ]


def get_store_managers(store_code: str) -> list[dict]:
    users = read_json("users.json")
    return [
        user for user in users
        if user.get("role") == "MANAGER"
        and user.get("store_code") == store_code
        and user.get("status", "active") == "active"
    ]


def get_user_by_id(user_id: str):
    users = read_json("users.json")
    return next((user for user in users if user.get("id") == user_id), None)


def get_recipients_for_notification(payload: NotificationCreatePayload, manager: dict) -> list[dict]:
    if payload.audience == "store":
        return get_store_staff(manager.get("store_code")) + get_store_managers(manager.get("store_code"))
    if payload.audience == "staff":
        return get_store_staff(manager.get("store_code"))
    if payload.audience == "manager":
        return get_store_managers(manager.get("store_code"))
    if payload.audience == "individual":
        recipients = []
        for recipient_id in payload.recipient_ids:
            user = get_user_by_id(recipient_id)
            if not user:
                continue
            if user.get("store_code") != manager.get("store_code"):
                continue
            recipients.append(user)
        return recipients
    return []


def create_notification(
    *,
    recipient: dict,
    title: str,
    message: str,
    notification_type: str,
    priority: str,
    action_label: str | None,
    action_route: str | None,
    source_module: str | None,
    source_id: str | None,
    created_by: dict | None = None,
):
    return append_item(
        "notifications.json",
        {
            "recipient_id": recipient.get("id"),
            "recipient_name": recipient.get("full_name"),
            "recipient_role": recipient.get("role"),
            "recipient_email": recipient.get("email"),
            "store_code": recipient.get("store_code"),
            "store_id": recipient.get("store_id"),
            "store_name": recipient.get("store_name"),
            "title": title,
            "message": message,
            "notification_type": notification_type,
            "priority": priority,
            "action_label": action_label,
            "action_route": action_route,
            "source_module": source_module,
            "source_id": source_id,
            "is_read": False,
            "read_at": None,
            "created_by": created_by.get("id") if created_by else None,
            "created_by_name": created_by.get("full_name") if created_by else None,
            "status": "active",
        },
        id_prefix="notification",
    )


@router.post("/manager/notifications")
async def create_manager_notification(
    payload: NotificationCreatePayload,
    manager=Depends(get_current_manager),
):
    recipients = get_recipients_for_notification(payload, manager)
    if not recipients:
        raise HTTPException(status_code=400, detail="No valid recipients found for this notification")

    notifications = []
    for recipient in recipients:
        notification = create_notification(
            recipient=recipient,
            title=payload.title.strip(),
            message=payload.message.strip(),
            notification_type=payload.notification_type,
            priority=payload.priority,
            action_label=payload.action_label,
            action_route=payload.action_route,
            source_module=payload.source_module,
            source_id=payload.source_id,
            created_by=manager,
        )
        notifications.append(notification)

    return {"created_count": len(notifications), "notifications": notifications}


@router.get("/notifications/my")
async def get_my_notifications(user=Depends(get_current_user)):
    notifications = read_json("notifications.json")
    my_notifications = [
        item for item in notifications
        if item.get("recipient_id") == user.get("id")
        and item.get("status", "active") == "active"
    ]
    my_notifications.sort(key=lambda item: (item.get("is_read") is True, item.get("created_at") or ""))
    return my_notifications


@router.get("/notifications/unread-count")
async def get_unread_notification_count(user=Depends(get_current_user)):
    notifications = read_json("notifications.json")
    unread = [
        item for item in notifications
        if item.get("recipient_id") == user.get("id")
        and item.get("is_read") is False
        and item.get("status", "active") == "active"
    ]
    urgent = [item for item in unread if item.get("priority") == "urgent"]
    return {"unread_count": len(unread), "urgent_count": len(urgent)}


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    user=Depends(get_current_user),
):
    notifications = read_json("notifications.json")
    index = next((i for i, item in enumerate(notifications) if item.get("id") == notification_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification = notifications[index]
    if notification.get("recipient_id") != user.get("id"):
        raise HTTPException(status_code=403, detail="This notification is not assigned to you")
    updated = {
        **notification,
        "is_read": True,
        "read_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    notifications[index] = updated
    write_json("notifications.json", notifications)
    return updated


@router.post("/notifications/mark-all-read")
async def mark_all_notifications_read(user=Depends(get_current_user)):
    notifications = read_json("notifications.json")
    updated_count = 0
    for index, item in enumerate(notifications):
        if item.get("recipient_id") == user.get("id") and item.get("is_read") is False:
            notifications[index] = {
                **item,
                "is_read": True,
                "read_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat(),
            }
            updated_count += 1
    write_json("notifications.json", notifications)
    return {"updated_count": updated_count}


@router.post("/manager/reminders")
async def create_reminder(
    payload: ReminderCreatePayload,
    manager=Depends(get_current_manager),
):
    validate_date(payload.due_date, "due_date")
    validate_time(payload.due_time, "due_time")

    assigned_staff = []
    if payload.assigned_to:
        for staff_id in payload.assigned_to:
            user = get_user_by_id(staff_id)
            if not user:
                continue
            if user.get("role") != "STAFF":
                continue
            if user.get("store_code") != manager.get("store_code"):
                continue
            assigned_staff.append(user)
    else:
        assigned_staff = get_store_staff(manager.get("store_code"))

    if not assigned_staff:
        raise HTTPException(status_code=400, detail="No valid staff selected for reminder")

    reminders = []
    notifications = []

    for staff in assigned_staff:
        reminder = append_item(
            "reminders.json",
            {
                "title": payload.title.strip(),
                "description": payload.description.strip(),
                "category": payload.category,
                "priority": payload.priority,
                "due_date": payload.due_date,
                "due_time": payload.due_time,
                "assigned_to": staff.get("id"),
                "assigned_to_name": staff.get("full_name"),
                "assigned_to_email": staff.get("email"),
                "employee_code": staff.get("employee_code"),
                "store_code": staff.get("store_code"),
                "store_id": staff.get("store_id"),
                "store_name": staff.get("store_name"),
                "action_route": payload.action_route,
                "status": "pending",
                "completed_at": None,
                "completion_note": None,
                "created_by": manager.get("id"),
                "created_by_name": manager.get("full_name"),
            },
            id_prefix="reminder",
        )
        reminders.append(reminder)

        notification = create_notification(
            recipient=staff,
            title=f"Reminder: {payload.title.strip()}",
            message=payload.description.strip(),
            notification_type="reminder",
            priority=payload.priority,
            action_label="View Reminder",
            action_route=payload.action_route or "/staff/reminders",
            source_module="reminders",
            source_id=reminder.get("id"),
            created_by=manager,
        )
        notifications.append(notification)

    return {"created_count": len(reminders), "reminders": reminders, "notifications": notifications}


@router.get("/manager/reminders")
async def get_manager_reminders(manager=Depends(get_current_manager)):
    reminders = read_json("reminders.json")
    store_reminders = [
        item for item in reminders
        if item.get("store_code") == manager.get("store_code")
    ]
    store_reminders.sort(key=lambda item: (
        item.get("status") == "completed",
        item.get("due_date") or "9999-12-31",
    ))
    summary = {
        "total": len(store_reminders),
        "pending": len([item for item in store_reminders if item.get("status") == "pending"]),
        "completed": len([item for item in store_reminders if item.get("status") == "completed"]),
        "urgent": len([
            item for item in store_reminders
            if item.get("priority") == "urgent" and item.get("status") != "completed"
        ]),
    }
    return {"summary": summary, "reminders": store_reminders}


@router.get("/staff/reminders/my")
async def get_my_reminders(staff=Depends(get_current_staff)):
    reminders = read_json("reminders.json")
    my_reminders = [item for item in reminders if item.get("assigned_to") == staff.get("id")]
    my_reminders.sort(key=lambda item: (
        item.get("status") == "completed",
        item.get("due_date") or "9999-12-31",
    ))
    return my_reminders


@router.post("/staff/reminders/{reminder_id}/complete")
async def complete_reminder(
    reminder_id: str,
    completion_note: Optional[str] = None,
    staff=Depends(get_current_staff),
):
    reminders = read_json("reminders.json")
    index = next((i for i, item in enumerate(reminders) if item.get("id") == reminder_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    reminder = reminders[index]
    if reminder.get("assigned_to") != staff.get("id"):
        raise HTTPException(status_code=403, detail="This reminder is not assigned to you")
    updated = {
        **reminder,
        "status": "completed",
        "completed_at": datetime.utcnow().isoformat(),
        "completion_note": completion_note,
        "updated_at": datetime.utcnow().isoformat(),
    }
    reminders[index] = updated
    write_json("reminders.json", reminders)
    return updated


# ── Push token registration ────────────────────────────────────────────────────

@router.post("/notifications/register-token")
async def register_notification_token(
    payload: PushTokenPayload,
    user=Depends(get_current_user),
):
    return register_push_token(user, payload.model_dump())


# ── Bulk mark-read ─────────────────────────────────────────────────────────────

@router.post("/notifications/mark-read")
async def mark_notifications_read_bulk(
    payload: NotificationReadPayload,
    user=Depends(get_current_user),
):
    return mark_notifications_read(user=user, notification_ids=payload.notification_ids)


# ── Admin notification endpoints ───────────────────────────────────────────────

@router.post("/admin/notifications")
async def admin_create_notification(
    payload: AdminNotifPayload,
    admin=Depends(get_current_admin),
):
    return svc_create_notification(payload=payload.model_dump(), sender=admin)


@router.get("/admin/notifications/summary")
async def admin_notification_summary(admin=Depends(get_current_admin)):
    return get_admin_notification_summary()


@router.get("/admin/notifications")
async def admin_list_notifications(
    unread_only: bool = Query(False),
    priority: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return svc_get_my_notifications(admin, unread_only=False, priority=priority)
