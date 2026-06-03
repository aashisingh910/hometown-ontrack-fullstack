from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, read_json, write_json

router = APIRouter()

AnnouncementType = Literal[
    "New offer launched",
    "Festive campaign",
    "Price update",
    "Policy update",
    "Training reminder",
    "Store audit notice",
    "New product arrival",
    "Urgent compliance update",
    "General",
]

Priority = Literal["low", "medium", "high", "urgent"]

ReminderType = Literal[
    "Assignment",
    "Training",
    "Quiz",
    "Target",
    "Document",
    "Attendance",
    "Store Operations",
    "General",
]

_PRIORITY_ORDER = {"urgent": 1, "high": 2, "medium": 3, "low": 4}


class AnnouncementCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=5, max_length=2000)
    announcement_type: AnnouncementType = "General"
    priority: Priority = "medium"
    requires_acknowledgement: bool = True
    attachment_name: Optional[str] = Field(default=None, max_length=255)
    attachment_url: Optional[str] = None


class ReminderCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = Field(..., min_length=3, max_length=150)
    message: str = Field(..., min_length=5, max_length=1500)
    reminder_type: ReminderType = "General"
    priority: Priority = "medium"
    scheduled_date: Optional[str] = None
    assigned_to: list[str] = Field(default_factory=list)


def _validate_date(value: str | None, field_name: str) -> None:
    if not value:
        return
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{field_name} must be in YYYY-MM-DD format")


def _get_store_staff_ids(store_code: str) -> set[str]:
    users = read_json("users.json")
    return {
        u.get("id")
        for u in users
        if u.get("role") == "STAFF"
        and u.get("store_code") == store_code
        and u.get("status", "active") == "active"
    }


def _is_visible_to_staff(item: dict[str, Any], staff: dict[str, Any]) -> bool:
    assigned_to = item.get("assigned_to") or []
    if assigned_to:
        return staff.get("id") in assigned_to
    return item.get("store_code") == staff.get("store_code")


@router.post("/manager/announcements")
async def create_announcement(
    payload: AnnouncementCreatePayload,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    now = datetime.utcnow().isoformat()
    announcement = append_item(
        "announcements.json",
        {
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "announcement_type": payload.announcement_type,
            "priority": payload.priority,
            "requires_acknowledgement": payload.requires_acknowledgement,
            "attachment_name": payload.attachment_name,
            "attachment_url": payload.attachment_url,
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "created_by": manager.get("id"),
            "created_by_name": manager.get("full_name"),
            "status": "active",
            "acknowledged_by": [],
            "acknowledgements": [],
            "created_at": now,
            "updated_at": now,
        },
        id_prefix="announcement",
    )
    return announcement


@router.get("/manager/announcements")
async def get_manager_announcements(manager: dict[str, Any] = Depends(get_current_manager)):
    announcements = read_json("announcements.json")
    store_announcements = [a for a in announcements if a.get("store_code") == manager.get("store_code")]
    staff_count = len(_get_store_staff_ids(manager.get("store_code")))

    enriched = []
    for item in store_announcements:
        acknowledged_by = item.get("acknowledged_by") or []
        enriched.append({
            **item,
            "acknowledged_count": len(acknowledged_by),
            "pending_acknowledgement_count": max(staff_count - len(acknowledged_by), 0)
            if item.get("requires_acknowledgement") else 0,
        })

    enriched.sort(key=lambda a: a.get("created_at") or "", reverse=True)
    return enriched


@router.get("/staff/announcements/my")
async def get_my_announcements(staff: dict[str, Any] = Depends(get_current_staff)):
    announcements = read_json("announcements.json")
    visible = [
        a for a in announcements
        if a.get("status", "active") == "active" and _is_visible_to_staff(a, staff)
    ]

    response = []
    for item in visible:
        acknowledged_by = item.get("acknowledged_by") or []
        response.append({**item, "is_acknowledged": staff.get("id") in acknowledged_by})

    response.sort(key=lambda a: (
        a.get("is_acknowledged") is True,
        _PRIORITY_ORDER.get(a.get("priority"), 99),
        a.get("created_at") or "",
    ))
    return response


@router.post("/staff/announcements/{announcement_id}/acknowledge")
async def acknowledge_announcement(
    announcement_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    announcements = read_json("announcements.json")
    idx = next((i for i, a in enumerate(announcements) if a.get("id") == announcement_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Announcement not found")

    announcement = announcements[idx]
    if not _is_visible_to_staff(announcement, staff):
        raise HTTPException(status_code=403, detail="This announcement is not assigned to you")

    acknowledged_by = list(announcement.get("acknowledged_by") or [])
    acknowledgements = list(announcement.get("acknowledgements") or [])

    if staff.get("id") not in acknowledged_by:
        acknowledged_by.append(staff.get("id"))
        acknowledgements.append({
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "employee_code": staff.get("employee_code"),
            "acknowledged_at": datetime.utcnow().isoformat(),
        })

    announcements[idx] = {
        **announcement,
        "acknowledged_by": acknowledged_by,
        "acknowledgements": acknowledgements,
        "updated_at": datetime.utcnow().isoformat(),
    }
    write_json("announcements.json", announcements)
    return {**announcements[idx], "is_acknowledged": True}


@router.post("/manager/reminders")
async def create_reminder(
    payload: ReminderCreatePayload,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    _validate_date(payload.scheduled_date, "scheduled_date")
    if payload.assigned_to:
        valid_ids = _get_store_staff_ids(manager.get("store_code"))
        invalid = [sid for sid in payload.assigned_to if sid not in valid_ids]
        if invalid:
            raise HTTPException(status_code=400, detail=f"Some staff are not in your store: {invalid}")

    now = datetime.utcnow().isoformat()
    reminder = append_item(
        "reminders.json",
        {
            "title": payload.title.strip(),
            "message": payload.message.strip(),
            "reminder_type": payload.reminder_type,
            "priority": payload.priority,
            "scheduled_date": payload.scheduled_date,
            "assigned_to": payload.assigned_to,
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "created_by": manager.get("id"),
            "created_by_name": manager.get("full_name"),
            "status": "active",
            "read_by": [],
            "read_receipts": [],
            "created_at": now,
            "updated_at": now,
        },
        id_prefix="reminder",
    )
    return reminder


@router.get("/manager/reminders")
async def get_manager_reminders(manager: dict[str, Any] = Depends(get_current_manager)):
    reminders = read_json("reminders.json")
    store_reminders = [r for r in reminders if r.get("store_code") == manager.get("store_code")]
    staff_count = len(_get_store_staff_ids(manager.get("store_code")))

    enriched = []
    for item in store_reminders:
        read_by = item.get("read_by") or []
        assigned_to = item.get("assigned_to") or []
        expected = len(assigned_to) if assigned_to else staff_count
        enriched.append({
            **item,
            "read_count": len(read_by),
            "unread_count": max(expected - len(read_by), 0),
        })

    enriched.sort(key=lambda r: (r.get("scheduled_date") or "9999-12-31", r.get("created_at") or ""), reverse=True)
    return enriched


@router.get("/staff/reminders/my")
async def get_my_reminders(staff: dict[str, Any] = Depends(get_current_staff)):
    reminders = read_json("reminders.json")
    visible = [
        r for r in reminders
        if r.get("status", "active") == "active" and _is_visible_to_staff(r, staff)
    ]

    response = []
    for item in visible:
        read_by = item.get("read_by") or []
        response.append({**item, "is_read": staff.get("id") in read_by})

    response.sort(key=lambda r: (
        r.get("is_read") is True,
        _PRIORITY_ORDER.get(r.get("priority"), 99),
        r.get("scheduled_date") or "9999-12-31",
    ))
    return response


@router.post("/staff/reminders/{reminder_id}/mark-read")
async def mark_reminder_read(
    reminder_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    reminders = read_json("reminders.json")
    idx = next((i for i, r in enumerate(reminders) if r.get("id") == reminder_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Reminder not found")

    reminder = reminders[idx]
    if not _is_visible_to_staff(reminder, staff):
        raise HTTPException(status_code=403, detail="This reminder is not assigned to you")

    read_by = list(reminder.get("read_by") or [])
    read_receipts = list(reminder.get("read_receipts") or [])

    if staff.get("id") not in read_by:
        read_by.append(staff.get("id"))
        read_receipts.append({
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "employee_code": staff.get("employee_code"),
            "read_at": datetime.utcnow().isoformat(),
        })

    reminders[idx] = {
        **reminder,
        "read_by": read_by,
        "read_receipts": read_receipts,
        "updated_at": datetime.utcnow().isoformat(),
    }
    write_json("reminders.json", reminders)
    return {**reminders[idx], "is_read": True}
