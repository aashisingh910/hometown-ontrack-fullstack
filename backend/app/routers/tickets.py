from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff, get_current_user
from app.core.json_store import append_item, read_json, write_json

router = APIRouter()

TicketType = Literal[
    "Attendance issue",
    "Training issue",
    "Target issue",
    "Customer complaint",
    "Store maintenance",
    "IT support",
    "POS issue",
    "Product availability issue",
    "Other",
]

TicketPriority = Literal["low", "medium", "high", "urgent"]

TicketStatus = Literal["open", "in_progress", "resolved", "closed", "escalated"]

_STATUS_ORDER = {"open": 1, "escalated": 2, "in_progress": 3, "resolved": 4, "closed": 5}
_PRIORITY_ORDER = {"urgent": 1, "high": 2, "medium": 3, "low": 4}


class TicketCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    ticket_type: TicketType
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=5, max_length=2000)
    priority: TicketPriority = "medium"
    attachment_name: Optional[str] = Field(default=None, max_length=255)
    attachment_url: Optional[str] = None


class TicketStatusUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    status: TicketStatus
    manager_note: Optional[str] = Field(default=None, max_length=1000)


class TicketCommentPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    comment: str = Field(..., min_length=2, max_length=1000)


def _can_access_ticket(ticket: dict[str, Any], user: dict[str, Any]) -> bool:
    role = str(user.get("role", "")).upper()
    if role == "STAFF":
        return ticket.get("staff_id") == user.get("id")
    if role == "MANAGER":
        return ticket.get("store_code") == user.get("store_code")
    return False


def _sort_tickets(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        items,
        key=lambda t: (
            _STATUS_ORDER.get(t.get("status"), 99),
            _PRIORITY_ORDER.get(t.get("priority"), 99),
            t.get("created_at") or "",
        ),
    )


@router.post("/staff/tickets")
async def create_ticket(
    payload: TicketCreatePayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    now = datetime.utcnow().isoformat()
    ticket = append_item(
        "tickets.json",
        {
            "ticket_type": payload.ticket_type,
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "priority": payload.priority,
            "attachment_name": payload.attachment_name,
            "attachment_url": payload.attachment_url,
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "store_id": staff.get("store_id"),
            "store_name": staff.get("store_name"),
            "status": "open",
            "manager_note": None,
            "assigned_manager_id": staff.get("reporting_manager_id"),
            "assigned_manager_name": staff.get("reporting_manager"),
            "comments": [
                {
                    "comment": payload.description.strip(),
                    "commented_by": staff.get("id"),
                    "commented_by_name": staff.get("full_name"),
                    "commented_by_role": "STAFF",
                    "created_at": now,
                }
            ],
            "created_at": now,
            "updated_at": now,
        },
        id_prefix="ticket",
    )
    return ticket


@router.get("/staff/tickets/my")
async def get_my_tickets(staff: dict[str, Any] = Depends(get_current_staff)):
    tickets = read_json("tickets.json")
    my_tickets = [t for t in tickets if t.get("staff_id") == staff.get("id")]
    return _sort_tickets(my_tickets)


@router.get("/manager/tickets")
async def get_manager_tickets(manager: dict[str, Any] = Depends(get_current_manager)):
    tickets = read_json("tickets.json")
    store_tickets = [t for t in tickets if t.get("store_code") == manager.get("store_code")]
    return _sort_tickets(store_tickets)


@router.post("/manager/tickets/{ticket_id}/status")
async def update_ticket_status(
    ticket_id: str,
    payload: TicketStatusUpdatePayload,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    tickets = read_json("tickets.json")
    idx = next((i for i, t in enumerate(tickets) if t.get("id") == ticket_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = tickets[idx]
    if ticket.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="This ticket does not belong to your store")

    comments = list(ticket.get("comments") or [])
    if payload.manager_note and payload.manager_note.strip():
        comments.append(
            {
                "comment": payload.manager_note.strip(),
                "commented_by": manager.get("id"),
                "commented_by_name": manager.get("full_name"),
                "commented_by_role": "MANAGER",
                "created_at": datetime.utcnow().isoformat(),
            }
        )

    tickets[idx] = {
        **ticket,
        "status": payload.status,
        "manager_note": payload.manager_note.strip() if payload.manager_note else ticket.get("manager_note"),
        "last_updated_by": manager.get("id"),
        "last_updated_by_name": manager.get("full_name"),
        "comments": comments,
        "updated_at": datetime.utcnow().isoformat(),
    }
    write_json("tickets.json", tickets)
    return tickets[idx]


@router.post("/tickets/{ticket_id}/comments")
async def add_ticket_comment(
    ticket_id: str,
    payload: TicketCommentPayload,
    user: dict[str, Any] = Depends(get_current_user),
):
    tickets = read_json("tickets.json")
    idx = next((i for i, t in enumerate(tickets) if t.get("id") == ticket_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = tickets[idx]
    if not _can_access_ticket(ticket, user):
        raise HTTPException(status_code=403, detail="You do not have access to this ticket")

    comments = list(ticket.get("comments") or [])
    comments.append(
        {
            "comment": payload.comment.strip(),
            "commented_by": user.get("id"),
            "commented_by_name": user.get("full_name"),
            "commented_by_role": str(user.get("role", "")).upper(),
            "created_at": datetime.utcnow().isoformat(),
        }
    )

    tickets[idx] = {**ticket, "comments": comments, "updated_at": datetime.utcnow().isoformat()}
    write_json("tickets.json", tickets)
    return tickets[idx]
