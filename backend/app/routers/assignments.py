from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, find_item_by_id, read_json, update_item


router = APIRouter()

AssignmentPriority = Literal["low", "medium", "high", "urgent"]
AssignScope = Literal["store", "individual"]


class AssignmentSubmitPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    # New format (step guide)
    submission_text: Optional[str] = Field(default=None, max_length=3000)
    remarks: Optional[str] = Field(default=None, max_length=1000)
    proof_file_url: Optional[str] = None
    proof_file_name: Optional[str] = None

    # Legacy format (existing assignment-submit.tsx sends comment/file_url/idempotency_key)
    comment: Optional[str] = Field(default=None, max_length=1000)
    file_url: Optional[str] = None
    idempotency_key: Optional[str] = None


class AssignmentCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    instructions: Optional[str] = Field(default=None, max_length=2000)

    priority: AssignmentPriority = "medium"
    due_date: Optional[str] = None

    # Accept any string so both old frontend ('pdf','image') and new ('file','training') values work
    assignment_type: str = "general"
    assign_scope: AssignScope = "store"

    # New format: list of staff IDs
    assigned_to: list[str] = Field(default_factory=list)

    # Legacy format from manager.service.ts
    assigned_to_user_id: Optional[str] = None
    assigned_to_store_id: Optional[str] = None
    assigned_to_role: Optional[str] = None


class AssignmentReviewPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: Literal["approved", "rejected", "revision_required"]
    manager_feedback: Optional[str] = Field(default=None, max_length=1000)


def _validate_due_date(due_date: str | None) -> None:
    if not due_date:
        return
    try:
        parsed = datetime.strptime(due_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="due_date must be in YYYY-MM-DD format")
    if parsed < date.today():
        raise HTTPException(status_code=400, detail="due_date cannot be in the past")


def _get_store_staff_ids(store_code: str) -> set[str]:
    users = read_json("users.json")
    return {
        u.get("id")
        for u in users
        if u.get("role") == "STAFF"
        and u.get("store_code") == store_code
        and u.get("status", "active") == "active"
    }


def _validate_assigned_staff(assigned_to: list[str], manager: dict) -> None:
    if not assigned_to:
        return
    store_code = manager.get("store_code")
    valid_ids = _get_store_staff_ids(store_code)
    invalid = [sid for sid in assigned_to if sid not in valid_ids]
    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Some staff are not assigned to your store: {invalid}",
        )


@router.post("/manager/assignments")
async def create_assignment(
    payload: AssignmentCreatePayload,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    _validate_due_date(payload.due_date)

    # Normalise assigned_to — support both old (assigned_to_user_id) and new (assigned_to list) formats
    assigned_to = list(payload.assigned_to)
    if not assigned_to and payload.assigned_to_user_id:
        assigned_to = [payload.assigned_to_user_id]

    # Derive scope from legacy fields when not explicitly set
    assign_scope = payload.assign_scope
    if payload.assigned_to_user_id and not payload.assigned_to:
        assign_scope = "individual"

    if assign_scope == "individual" and not assigned_to:
        raise HTTPException(
            status_code=400,
            detail="assigned_to is required when assign_scope is individual",
        )

    _validate_assigned_staff(assigned_to, manager)

    assignment = append_item(
        "assignments.json",
        {
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "instructions": payload.instructions.strip() if payload.instructions else None,
            "priority": payload.priority,
            "due_date": payload.due_date,
            "assignment_type": payload.assignment_type,
            "assign_scope": assign_scope,
            "assigned_to": assigned_to,
            # legacy fields preserved for backward compat
            "assigned_to_user_id": payload.assigned_to_user_id,
            "assigned_to_store_id": payload.assigned_to_store_id or manager.get("store_id"),
            "assigned_to_role": payload.assigned_to_role,
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "created_by": manager.get("id"),
            "created_by_name": manager.get("full_name"),
            "status": "assigned",
        },
        id_prefix="assignment",
    )

    return assignment


# ── Staff-facing read routes ──────────────────────────────────────────────────

def _is_staff_assignment(assignment: dict, staff: dict) -> bool:
    staff_id = staff.get("id")
    staff_email = staff.get("email")
    employee_code = staff.get("employee_code")
    store_code = staff.get("store_code")

    assigned_to = assignment.get("assigned_to") or []
    assign_scope = assignment.get("assign_scope", "store")

    if staff_id and staff_id in assigned_to:
        return True
    if staff_email and staff_email in assigned_to:
        return True
    if employee_code and employee_code in assigned_to:
        return True
    if assign_scope == "store" and assignment.get("store_code") == store_code:
        return True
    if not assigned_to and assignment.get("store_code") == store_code:
        return True
    # Legacy: assigned_to_user_id field
    if assignment.get("assigned_to_user_id") == staff_id:
        return True
    return False


def _is_overdue(assignment: dict) -> bool:
    due_date = assignment.get("due_date")
    if not due_date:
        return False
    try:
        return datetime.strptime(due_date, "%Y-%m-%d").date() < date.today()
    except ValueError:
        return False


def _build_staff_response(assignment: dict, staff: dict) -> dict:
    submissions = read_json("assignment_submissions.json")
    staff_sub = next(
        (s for s in submissions
         if s.get("assignment_id") == assignment.get("id")
         and s.get("staff_id") == staff.get("id")),
        None,
    )
    response = dict(assignment)
    if staff_sub:
        response["submission"] = staff_sub
        response["staff_status"] = staff_sub.get("status", "submitted")
        response["submitted_at"] = staff_sub.get("created_at")
        response["manager_feedback"] = staff_sub.get("manager_feedback")
    else:
        response["submission"] = None
        response["staff_status"] = "overdue" if _is_overdue(assignment) else "pending"
        response["submitted_at"] = None
        response["manager_feedback"] = None
    return response


_PRIORITY_ORDER = {"urgent": 1, "high": 2, "medium": 3, "low": 4}
_STATUS_ORDER = {
    "overdue": 1, "pending": 2, "revision_required": 3,
    "submitted": 4, "pending_review": 5, "approved": 6, "rejected": 7,
}


@router.get("/assignments/my")
async def get_my_assignments(staff: dict[str, Any] = Depends(get_current_staff)):
    assignments = read_json("assignments.json")
    my = [_build_staff_response(a, staff) for a in assignments if _is_staff_assignment(a, staff)]
    my.sort(key=lambda a: (
        _STATUS_ORDER.get(a.get("staff_status"), 99),
        _PRIORITY_ORDER.get(a.get("priority"), 99),
        a.get("due_date") or "9999-12-31",
    ))
    return my


@router.get("/assignments/{assignment_id}")
async def get_assignment_detail(
    assignment_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    assignment = find_item_by_id("assignments.json", assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if not _is_staff_assignment(assignment, staff):
        raise HTTPException(status_code=403, detail="This assignment is not assigned to you")
    return _build_staff_response(assignment, staff)


@router.post("/assignments/{assignment_id}/submit")
async def submit_assignment(
    assignment_id: str,
    payload: AssignmentSubmitPayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    assignment = find_item_by_id("assignments.json", assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if not _is_staff_assignment(assignment, staff):
        raise HTTPException(status_code=403, detail="This assignment is not assigned to you")

    # Normalise text — accept both new (submission_text) and legacy (comment) formats
    text = (payload.submission_text or payload.comment or "").strip()
    if len(text) < 5:
        raise HTTPException(status_code=400, detail="Submission text must be at least 5 characters")

    submissions = read_json("assignment_submissions.json")

    # Idempotency: if same idempotency_key already exists, return that submission
    if payload.idempotency_key:
        existing_idem = next(
            (s for s in submissions if s.get("idempotency_key") == payload.idempotency_key),
            None,
        )
        if existing_idem:
            return existing_idem

    # Prevent duplicate submission for same staff + assignment
    existing_sub = next(
        (s for s in submissions
         if s.get("assignment_id") == assignment_id
         and s.get("staff_id") == staff.get("id")),
        None,
    )
    if existing_sub:
        raise HTTPException(status_code=400, detail="You have already submitted this assignment")

    submission = append_item(
        "assignment_submissions.json",
        {
            "assignment_id": assignment_id,
            "assignment_title": assignment.get("title"),
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "store_id": staff.get("store_id"),
            "store_name": staff.get("store_name"),
            "submission_text": text,
            "comment": text,
            "remarks": payload.remarks.strip() if payload.remarks else None,
            "proof_file_url": payload.proof_file_url or payload.file_url,
            "proof_file_name": payload.proof_file_name,
            "idempotency_key": payload.idempotency_key,
            "status": "submitted",
            "form_status": "SUBMITTED",
            "manager_feedback": None,
            "reviewed_by": None,
            "reviewed_at": None,
        },
        id_prefix="submission",
    )

    return submission


# ── Manager-facing submission review routes ───────────────────────────────────

_SUBMISSION_STATUS_ORDER = {
    "submitted": 1, "pending_review": 2, "revision_required": 3,
    "rejected": 4, "approved": 5,
}


@router.get("/manager/assignment-submissions")
async def get_manager_submissions(
    manager: dict[str, Any] = Depends(get_current_manager),
):
    submissions = read_json("assignment_submissions.json")
    assignments = read_json("assignments.json")
    store_code = manager.get("store_code")

    assignment_map = {a.get("id"): a for a in assignments}

    result = []
    for sub in submissions:
        if sub.get("store_code") == store_code:
            assignment = assignment_map.get(sub.get("assignment_id"), {})
            enriched = dict(sub)
            enriched["assignment_title"] = enriched.get("assignment_title") or assignment.get("title")
            enriched["assignment_priority"] = assignment.get("priority")
            enriched["assignment_due_date"] = assignment.get("due_date")
            enriched["created_by_name"] = assignment.get("created_by_name")
            result.append(enriched)

    result.sort(key=lambda s: (
        _SUBMISSION_STATUS_ORDER.get(s.get("status"), 99),
        s.get("created_at") or "9999-12-31",
    ))
    return result


@router.post("/manager/assignment-submissions/{submission_id}/review")
async def review_submission(
    submission_id: str,
    payload: AssignmentReviewPayload,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    submission = find_item_by_id("assignment_submissions.json", submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    if submission.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="Submission not in your store")

    if payload.status in ("rejected", "revision_required") and not (payload.manager_feedback or "").strip():
        raise HTTPException(
            status_code=400,
            detail="manager_feedback is required when rejecting or requesting revision",
        )

    updated = update_item(
        "assignment_submissions.json",
        submission_id,
        {
            "status": payload.status,
            "form_status": payload.status.upper(),
            "manager_feedback": payload.manager_feedback.strip() if payload.manager_feedback else None,
            "reviewed_by": manager.get("id"),
            "reviewed_by_name": manager.get("full_name"),
            "reviewed_at": datetime.utcnow().isoformat(),
        },
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Submission not found")
    return updated
