import re
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, field_validator


# ── Team ──────────────────────────────────────────────────────────────────────

class StaffOut(BaseModel):
    id: str
    employee_code: str
    full_name: str
    mobile: str
    email: Optional[str] = None
    role: str
    designation: Optional[str] = None
    department: Optional[str] = None
    store_id: Optional[str] = None
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}


class StaffStats(BaseModel):
    assignments_pending: int
    assignments_total: int
    courses_completed: int
    courses_total: int
    targets_total: int
    targets_achieved: int


class StaffDetailOut(BaseModel):
    staff: StaffOut
    stats: StaffStats


# ── Assignments ────────────────────────────────────────────────────────────────

_VALID_PRIORITIES = {"urgent", "high", "medium", "low"}
_VALID_ASSIGNMENT_TYPES = {"text", "pdf", "image", "checklist"}


class AssignmentCreateRequest(BaseModel):
    title: str
    description: str
    priority: str = "medium"
    due_date: str
    assignment_type: str = "text"
    assigned_to_user_id: Optional[str] = None
    assigned_to_store_id: Optional[str] = None
    assigned_to_role: Optional[str] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Title must be at least 3 characters.")
        if len(v) > 200:
            raise ValueError("Title must not exceed 200 characters.")
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10:
            raise ValueError("Description must be at least 10 characters.")
        if len(v) > 2000:
            raise ValueError("Description must not exceed 2000 characters.")
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        if v not in _VALID_PRIORITIES:
            raise ValueError(f"Priority must be one of: {', '.join(_VALID_PRIORITIES)}.")
        return v

    @field_validator("assignment_type")
    @classmethod
    def validate_assignment_type(cls, v: str) -> str:
        if v not in _VALID_ASSIGNMENT_TYPES:
            raise ValueError(f"Assignment type must be one of: {', '.join(_VALID_ASSIGNMENT_TYPES)}.")
        return v

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, v: str) -> str:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("Due date must be in YYYY-MM-DD format.")
        return v


class AssignmentOut(BaseModel):
    id: str
    title: str
    description: str
    priority: str
    assignment_type: str
    due_date: str
    assigned_by_id: str
    assigned_by_name: str
    assigned_to_user_id: Optional[str] = None
    assigned_to_store_id: Optional[str] = None
    assigned_to_role: Optional[str] = None
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}


class SubmissionOut(BaseModel):
    id: str
    assignment_id: str
    user_id: str
    comment: Optional[str] = None
    file_url: Optional[str] = None
    status: str
    review_remarks: Optional[str] = None
    submitted_at: datetime
    reviewed_at: Optional[datetime] = None
    model_config = {"from_attributes": True}


class RejectRequest(BaseModel):
    remarks: str

    @field_validator("remarks")
    @classmethod
    def validate_remarks(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("Rejection remarks must be at least 5 characters.")
        if len(v) > 1000:
            raise ValueError("Rejection remarks must not exceed 1000 characters.")
        return v


# ── Announcements ──────────────────────────────────────────────────────────────

class AnnouncementCreateRequest(BaseModel):
    title: str
    description: str
    announcement_type: str = "general"
    priority: str = "medium"
    expiry_date: Optional[str] = None
    require_acknowledgement: bool = False
    target_store_id: Optional[str] = None
    target_role: Optional[str] = None


class AnnouncementOut(BaseModel):
    id: str
    title: str
    description: str
    announcement_type: str
    priority: str
    expiry_date: Optional[str] = None
    require_acknowledgement: bool
    created_by_id: str
    target_store_id: Optional[str] = None
    target_role: Optional[str] = None
    created_at: datetime
    model_config = {"from_attributes": True}


class AcknowledgementOut(BaseModel):
    id: str
    announcement_id: str
    user_id: str
    acknowledged_at: datetime
    model_config = {"from_attributes": True}


# ── Documents ──────────────────────────────────────────────────────────────────

class DocumentOut(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_type: str
    file_url: str
    approval_status: str
    created_at: datetime
    model_config = {"from_attributes": True}


class DocumentRejectRequest(BaseModel):
    reason: str


# ── Targets ────────────────────────────────────────────────────────────────────

_VALID_PERIOD_TYPES = {"weekly", "monthly", "quarterly", "yearly"}


class TargetCreateRequest(BaseModel):
    user_id: str
    target_type: str
    metric_type: str
    category: str
    period_type: str
    period_start: str
    period_end: str
    target_value: float
    unit: str = ""

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Target type is required.")
        return v

    @field_validator("period_type")
    @classmethod
    def validate_period_type(cls, v: str) -> str:
        if v not in _VALID_PERIOD_TYPES:
            raise ValueError(f"Period must be one of: {', '.join(_VALID_PERIOD_TYPES)}.")
        return v

    @field_validator("period_start", "period_end")
    @classmethod
    def validate_date_fields(cls, v: str) -> str:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("Date must be in YYYY-MM-DD format.")
        return v

    @field_validator("target_value")
    @classmethod
    def validate_target_value(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Target value must be greater than zero.")
        return v


class TargetProgressOut(BaseModel):
    id: str
    user_id: str
    target_type: str
    metric_type: str
    category: str
    period_type: str
    period_start: str
    period_end: str
    target_value: float
    achieved_value: float
    achievement_percentage: float
    unit: str
    status: str
    model_config = {"from_attributes": True}


# ── Tickets ────────────────────────────────────────────────────────────────────

class TicketOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: str
    ticket_type: str
    priority: str
    status: str
    store_id: Optional[str] = None
    created_at: datetime
    model_config = {"from_attributes": True}


class TicketStatusUpdate(BaseModel):
    status: str


class TicketCommentRequest(BaseModel):
    comment: str


class TicketCommentOut(BaseModel):
    id: str
    ticket_id: str
    user_id: str
    comment: str
    created_at: datetime
    model_config = {"from_attributes": True}


# ── Reports ────────────────────────────────────────────────────────────────────

class AttendanceSummaryItem(BaseModel):
    user_id: str
    full_name: str
    status: str
    check_in_time: Optional[datetime] = None
    check_out_time: Optional[datetime] = None


class AttendanceReport(BaseModel):
    date: str
    total_staff: int
    present: int
    absent: int
    records: List[AttendanceSummaryItem]


class LowPerformerItem(BaseModel):
    user_id: str
    full_name: str
    achievement_percentage: float
    target_category: str


class PendingApprovalsReport(BaseModel):
    pending_documents: int
    pending_submissions: int
    total: int


# ── Checklists ─────────────────────────────────────────────────────────────────

class ChecklistItem(BaseModel):
    id: str
    label: str
    required: bool = False


class ChecklistCreateRequest(BaseModel):
    title: str
    description: Optional[str] = None
    items: List[ChecklistItem] = []


class ChecklistOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    items: List[ChecklistItem]
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}
