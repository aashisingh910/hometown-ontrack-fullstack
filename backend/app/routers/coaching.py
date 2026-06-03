from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, read_json, write_json


router = APIRouter()


CoachingCategory = Literal[
    "Attendance",
    "Sales Target",
    "Product Knowledge",
    "Customer Handling",
    "POS Billing",
    "Store Operations",
    "Checklist Issue",
    "Skill Gap",
    "Quiz Failure",
    "General",
]

CoachingPriority = Literal["low", "medium", "high", "urgent"]

CoachingStatus = Literal[
    "assigned",
    "in_progress",
    "staff_completed",
    "manager_reviewed",
    "closed",
]


class CoachingActionItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    due_date: Optional[str] = None
    sort_order: int = Field(default=1, ge=1)


class CoachingPlanCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    staff_id: str
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=5, max_length=1500)
    category: CoachingCategory = "General"
    priority: CoachingPriority = "medium"
    start_date: Optional[str] = None
    due_date: Optional[str] = None
    linked_alert_id: Optional[str] = None
    linked_source_module: Optional[str] = None
    linked_source_id: Optional[str] = None
    success_criteria: str = Field(..., min_length=5, max_length=1500)
    action_items: list[CoachingActionItem] = Field(..., min_length=1)


class CoachingActionCompletePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    completion_note: Optional[str] = Field(default=None, max_length=1000)


class CoachingReviewPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    status: Literal["manager_reviewed", "closed"]
    manager_remarks: str = Field(..., min_length=3, max_length=1500)
    final_score: Optional[int] = Field(default=None, ge=0, le=100)


def validate_date(value: str | None, field_name: str):
    if not value:
        return
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} must be in YYYY-MM-DD format",
        )


def get_staff_by_id(staff_id: str):
    users = read_json("users.json")
    return next(
        (user for user in users if user.get("id") == staff_id and user.get("role") == "STAFF"),
        None,
    )


def calculate_action_progress(plan: dict):
    action_items = plan.get("action_items") or []
    completed_action_ids = plan.get("completed_action_ids") or []
    total_actions = len(action_items)
    completed_actions = len(set(completed_action_ids))
    progress_percentage = (
        round((completed_actions / total_actions) * 100) if total_actions else 0
    )
    if progress_percentage == 0:
        status = "assigned"
    elif progress_percentage < 100:
        status = "in_progress"
    else:
        status = "staff_completed"
    return {
        "total_actions": total_actions,
        "completed_actions": completed_actions,
        "progress_percentage": progress_percentage,
        "status": status,
    }


@router.post("/manager/coaching-plans")
async def create_coaching_plan(
    payload: CoachingPlanCreatePayload,
    manager=Depends(get_current_manager),
):
    validate_date(payload.start_date, "start_date")
    validate_date(payload.due_date, "due_date")

    for item in payload.action_items:
        validate_date(item.due_date, f"action_items.{item.id}.due_date")

    staff = get_staff_by_id(payload.staff_id)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")

    if staff.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="This staff member does not belong to your store")

    sorted_actions = sorted(payload.action_items, key=lambda item: item.sort_order)

    plan = append_item(
        "coaching_plans.json",
        {
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "store_id": staff.get("store_id"),
            "store_name": staff.get("store_name"),
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "category": payload.category,
            "priority": payload.priority,
            "start_date": payload.start_date,
            "due_date": payload.due_date,
            "linked_alert_id": payload.linked_alert_id,
            "linked_source_module": payload.linked_source_module,
            "linked_source_id": payload.linked_source_id,
            "success_criteria": payload.success_criteria.strip(),
            "action_items": [item.model_dump() for item in sorted_actions],
            "completed_action_ids": [],
            "action_completion_notes": [],
            "total_actions": len(sorted_actions),
            "completed_actions": 0,
            "progress_percentage": 0,
            "status": "assigned",
            "created_by": manager.get("id"),
            "created_by_name": manager.get("full_name"),
            "manager_remarks": None,
            "final_score": None,
            "reviewed_at": None,
            "closed_at": None,
        },
        id_prefix="coaching-plan",
    )
    try:
        from app.services.notification_service import notify_coaching_plan
        notify_coaching_plan(plan, manager)
    except Exception:
        pass
    return plan


@router.get("/manager/coaching-plans")
async def get_manager_coaching_plans(manager=Depends(get_current_manager)):
    plans = read_json("coaching_plans.json")
    store_plans = [
        item for item in plans if item.get("store_code") == manager.get("store_code")
    ]

    status_order = {"assigned": 1, "in_progress": 2, "staff_completed": 3, "manager_reviewed": 4, "closed": 5}
    priority_order = {"urgent": 1, "high": 2, "medium": 3, "low": 4}

    store_plans.sort(
        key=lambda item: (
            status_order.get(item.get("status"), 99),
            priority_order.get(item.get("priority"), 99),
            item.get("created_at") or "",
        )
    )

    summary = {
        "total": len(store_plans),
        "assigned": len([item for item in store_plans if item.get("status") == "assigned"]),
        "in_progress": len([item for item in store_plans if item.get("status") == "in_progress"]),
        "staff_completed": len([item for item in store_plans if item.get("status") == "staff_completed"]),
        "closed": len([item for item in store_plans if item.get("status") == "closed"]),
    }

    return {"summary": summary, "plans": store_plans}


@router.get("/staff/coaching-plans/my")
async def get_my_coaching_plans(staff=Depends(get_current_staff)):
    plans = read_json("coaching_plans.json")
    my_plans = [item for item in plans if item.get("staff_id") == staff.get("id")]

    status_order = {"assigned": 1, "in_progress": 2, "staff_completed": 3, "manager_reviewed": 4, "closed": 5}
    my_plans.sort(
        key=lambda item: (
            status_order.get(item.get("status"), 99),
            item.get("due_date") or "9999-12-31",
        )
    )
    return my_plans


@router.post("/staff/coaching-plans/{plan_id}/actions/{action_id}/complete")
async def complete_coaching_action(
    plan_id: str,
    action_id: str,
    payload: CoachingActionCompletePayload,
    staff=Depends(get_current_staff),
):
    plans = read_json("coaching_plans.json")
    plan_index = next(
        (index for index, item in enumerate(plans) if item.get("id") == plan_id), None
    )
    if plan_index is None:
        raise HTTPException(status_code=404, detail="Coaching plan not found")

    plan = plans[plan_index]
    if plan.get("staff_id") != staff.get("id"):
        raise HTTPException(status_code=403, detail="This coaching plan is not assigned to you")

    if plan.get("status") == "closed":
        raise HTTPException(status_code=400, detail="Closed coaching plan cannot be updated")

    valid_action_ids = {item.get("id") for item in plan.get("action_items") or []}
    if action_id not in valid_action_ids:
        raise HTTPException(status_code=404, detail="Action item not found")

    completed_action_ids = list(plan.get("completed_action_ids") or [])
    if action_id not in completed_action_ids:
        completed_action_ids.append(action_id)

    action_completion_notes = list(plan.get("action_completion_notes") or [])
    action_completion_notes.append({
        "action_id": action_id,
        "completion_note": payload.completion_note.strip() if payload.completion_note else None,
        "completed_at": datetime.utcnow().isoformat(),
        "completed_by": staff.get("id"),
        "completed_by_name": staff.get("full_name"),
    })

    updated_base = {
        **plan,
        "completed_action_ids": completed_action_ids,
        "action_completion_notes": action_completion_notes,
        "updated_at": datetime.utcnow().isoformat(),
    }
    calculated = calculate_action_progress(updated_base)
    updated_plan = {
        **updated_base,
        "completed_actions": calculated["completed_actions"],
        "progress_percentage": calculated["progress_percentage"],
        "status": calculated["status"],
    }

    plans[plan_index] = updated_plan
    write_json("coaching_plans.json", plans)
    return updated_plan


@router.post("/manager/coaching-plans/{plan_id}/review")
async def review_coaching_plan(
    plan_id: str,
    payload: CoachingReviewPayload,
    manager=Depends(get_current_manager),
):
    plans = read_json("coaching_plans.json")
    plan_index = next(
        (index for index, item in enumerate(plans) if item.get("id") == plan_id), None
    )
    if plan_index is None:
        raise HTTPException(status_code=404, detail="Coaching plan not found")

    plan = plans[plan_index]
    if plan.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="This coaching plan does not belong to your store")

    if payload.status == "closed" and plan.get("progress_percentage", 0) < 100:
        raise HTTPException(
            status_code=400,
            detail="Plan can be closed only after all action items are completed",
        )

    updated_plan = {
        **plan,
        "status": payload.status,
        "manager_remarks": payload.manager_remarks.strip(),
        "final_score": payload.final_score,
        "reviewed_by": manager.get("id"),
        "reviewed_by_name": manager.get("full_name"),
        "reviewed_at": datetime.utcnow().isoformat(),
        "closed_at": datetime.utcnow().isoformat() if payload.status == "closed" else plan.get("closed_at"),
        "updated_at": datetime.utcnow().isoformat(),
    }

    plans[plan_index] = updated_plan
    write_json("coaching_plans.json", plans)
    return updated_plan
