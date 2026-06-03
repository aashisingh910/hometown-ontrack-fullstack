from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.core.current_user import get_current_manager
from app.core.json_store import read_json, write_json, now_iso
from app.services.team_mapping_service import get_manager_team_summary

router = APIRouter()


class StaffCreatePayload(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: EmailStr
    mobile: Optional[str] = None
    department: str = Field(..., min_length=2)
    designation: str = Field(..., min_length=2)
    password: str = "staff@123"


class StaffUpdatePayload(BaseModel):
    full_name: Optional[str] = None
    mobile: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    status: Optional[str] = None
    attendance_percentage: Optional[int] = None
    target_percentage: Optional[int] = None
    courses_completed: Optional[int] = None
    courses_total: Optional[int] = None
    assignments_pending: Optional[int] = None
    certificates_count: Optional[int] = None


_READONLY = {
    "id", "email", "role", "employee_code",
    "store_code", "store_id", "store_name", "city", "state", "region",
    "reporting_manager_id", "reporting_manager", "reporting_manager_email",
    "password", "password_hash", "created_at",
}


def _clean(user: dict) -> dict:
    s = dict(user)
    s.pop("password", None)
    s.pop("password_hash", None)
    return s


def _store_staff(manager: dict, users: list[dict]) -> list[dict]:
    store_code = manager.get("store_code")
    return [
        _clean(u)
        for u in users
        if u.get("role") == "STAFF" and u.get("store_code") == store_code
    ]


def _find_staff(staff_id: str, manager: dict) -> tuple[list[dict], int, dict]:
    users = read_json("users.json")
    idx = next(
        (i for i, u in enumerate(users) if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )
    if idx is None:
        raise HTTPException(status_code=404, detail="Staff member not found")
    staff = users[idx]
    if staff.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="Staff not in your store")
    return users, idx, staff


@router.get("/manager/team")
async def get_manager_team(manager: dict = Depends(get_current_manager)):
    users = read_json("users.json")
    staff = _store_staff(manager, users)

    active = [s for s in staff if s.get("status", "active") == "active"]
    inactive = [s for s in staff if s.get("status") == "inactive"]

    return {
        "manager": _clean(manager),
        "store": {
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "city": manager.get("city"),
            "state": manager.get("state"),
            "region": manager.get("region"),
        },
        "summary": {
            "total": len(staff),
            "active": len(active),
            "inactive": len(inactive),
        },
        "total": len(staff),
        "staff": staff,
    }


@router.get("/manager/team/summary")
async def get_manager_team_summary_endpoint(manager: dict = Depends(get_current_manager)):
    return get_manager_team_summary(manager)


@router.get("/manager/team/{staff_id}")
async def get_team_member(
    staff_id: str,
    manager: dict = Depends(get_current_manager),
):
    _, _, staff = _find_staff(staff_id, manager)
    store_code = manager.get("store_code")

    assignments = read_json("assignments.json")
    submissions = read_json("assignment_submissions.json")
    quizzes = read_json("quizzes.json")
    quiz_attempts = read_json("quiz_attempts.json")
    targets = read_json("targets.json")
    attendance = read_json("attendance.json")
    documents = read_json("documents.json")
    tickets = read_json("tickets.json")

    staff_assignments = [
        a for a in assignments
        if a.get("store_code") == store_code
        or staff_id in (a.get("assigned_to") or [])
        or staff.get("email") in (a.get("assigned_to") or [])
        or staff.get("employee_code") in (a.get("assigned_to") or [])
    ]
    staff_subs = [s for s in submissions if s.get("staff_id") == staff_id]
    staff_quizzes = [
        q for q in quizzes
        if q.get("store_code") == store_code
        or staff_id in (q.get("assigned_to") or [])
        or staff.get("email") in (q.get("assigned_to") or [])
        or staff.get("employee_code") in (q.get("assigned_to") or [])
    ]
    staff_attempts = [a for a in quiz_attempts if a.get("staff_id") == staff_id]
    staff_targets = [t for t in targets if t.get("staff_id") == staff_id]
    staff_attendance = [a for a in attendance if a.get("staff_id") == staff_id]
    staff_docs = [d for d in documents if d.get("staff_id") == staff_id]
    staff_tickets = [t for t in tickets if t.get("staff_id") == staff_id]

    avg_quiz = (
        round(sum(int(a.get("percentage") or 0) for a in staff_attempts) / len(staff_attempts))
        if staff_attempts else 0
    )
    avg_target = int(staff.get("target_percentage") or 0)
    if staff_targets:
        avg_target = round(
            sum(int(t.get("achievement_percentage") or 0) for t in staff_targets)
            / len(staff_targets)
        )

    return {
        "staff": _clean(staff),
        "manager": {
            "id": manager.get("id"),
            "full_name": manager.get("full_name"),
            "email": manager.get("email"),
            "store_code": manager.get("store_code"),
            "store_name": manager.get("store_name"),
            "region": manager.get("region"),
        },
        "summary": {
            "assignments_total": len(staff_assignments),
            "assignment_submissions": len(staff_subs),
            "assignment_approved": len([s for s in staff_subs if s.get("status") == "approved"]),
            "quizzes_total": len(staff_quizzes),
            "quiz_attempts": len(staff_attempts),
            "average_quiz_score": avg_quiz,
            "targets_total": len(staff_targets),
            "target_percentage": avg_target,
            "attendance_records": len(staff_attendance),
            "documents_total": len(staff_docs),
            "documents_pending": len([d for d in staff_docs if d.get("status") == "pending"]),
            "tickets_total": len(staff_tickets),
            "tickets_open": len([
                t for t in staff_tickets
                if t.get("status") in ("open", "in_progress", "escalated")
            ]),
        },
        "recent": {
            "assignments": staff_assignments[:5],
            "submissions": staff_subs[:5],
            "quiz_attempts": staff_attempts[:5],
            "targets": staff_targets[:5],
            "attendance": staff_attendance[:5],
            "documents": staff_docs[:5],
            "tickets": staff_tickets[:5],
        },
    }


@router.put("/manager/team/{staff_id}")
async def update_team_member(
    staff_id: str,
    payload: StaffUpdatePayload,
    manager: dict = Depends(get_current_manager),
):
    users, idx, staff = _find_staff(staff_id, manager)

    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if k not in _READONLY}

    if "status" in updates and updates["status"] not in ("active", "inactive"):
        raise HTTPException(status_code=400, detail="Status must be active or inactive")

    for num_field in (
        "attendance_percentage", "target_percentage", "courses_completed",
        "courses_total", "assignments_pending", "certificates_count",
    ):
        if num_field in updates and updates[num_field] is not None and updates[num_field] < 0:
            raise HTTPException(status_code=400, detail=f"{num_field} cannot be negative")

    merged = {**staff, **updates, "updated_at": now_iso()}
    users[idx] = merged
    write_json("users.json", users)

    return {"message": "Staff profile updated successfully", "staff": _clean(merged)}


@router.post("/manager/team")
async def add_team_member(
    payload: StaffCreatePayload,
    manager: dict = Depends(get_current_manager),
):
    users = read_json("users.json")
    email = payload.email.strip().lower()

    if any(u.get("email", "").lower() == email for u in users):
        raise HTTPException(status_code=400, detail="A user with this email already exists")

    store_code = manager.get("store_code", "")
    existing_store_staff = [u for u in users if u.get("role") == "STAFF" and u.get("store_code") == store_code]
    n = len(existing_store_staff) + 1

    staff_id = f"staff-{store_code}-{n:03d}"
    while any(u.get("id") == staff_id for u in users):
        n += 1
        staff_id = f"staff-{store_code}-{n:03d}"

    new_staff = {
        "id": staff_id,
        "full_name": payload.full_name.strip(),
        "email": email,
        "password": payload.password or "staff@123",
        "role": "STAFF",
        "employee_code": f"HT-STF-{store_code}-{n:03d}",
        "mobile": payload.mobile,
        "department": payload.department,
        "designation": payload.designation,
        "store_code": store_code,
        "store_id": manager.get("store_id"),
        "store_name": manager.get("store_name"),
        "city": manager.get("city"),
        "state": manager.get("state"),
        "region": manager.get("region"),
        "reporting_manager_id": manager.get("id"),
        "reporting_manager": manager.get("full_name"),
        "reporting_manager_email": manager.get("email"),
        "status": "active",
        "is_active": True,
        "must_change_password": True,
        "joining_date": datetime.utcnow().date().isoformat(),
        "attendance_percentage": 0,
        "target_percentage": 0,
        "courses_completed": 0,
        "courses_total": 0,
        "assignments_pending": 0,
        "certificates_count": 0,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }

    users.append(new_staff)
    write_json("users.json", users)

    return {
        "message": "Staff member added successfully",
        "staff": _clean(new_staff),
        "login": {"email": email, "password": payload.password or "staff@123"},
    }
