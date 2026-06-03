from datetime import datetime
from pydantic import BaseModel, field_validator


class AssignmentOut(BaseModel):
    id: str
    title: str
    description: str
    priority: str
    assignment_type: str
    due_date: str
    assigned_by_id: str
    assigned_by_name: str
    assigned_to_user_id: str | None = None
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}


class AssignmentCreate(BaseModel):
    title: str
    description: str
    priority: str = "medium"
    assignment_type: str = "text"
    due_date: str
    assigned_to_user_id: str | None = None
    assigned_to_store_id: str | None = None
    assigned_to_role: str | None = None


class SubmitAssignmentRequest(BaseModel):
    comment: str
    file_url: str | None = None
    idempotency_key: str | None = None

    @field_validator("comment")
    @classmethod
    def validate_comment(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10:
            raise ValueError("Comment must be at least 10 characters.")
        if len(v) > 1000:
            raise ValueError("Comment must not exceed 1000 characters.")
        return v


class ReviewSubmissionRequest(BaseModel):
    action: str  # "approve" | "reject" | "resubmit"
    remarks: str | None = None


class SubmissionOut(BaseModel):
    id: str
    assignment_id: str
    user_id: str
    comment: str | None = None
    file_url: str | None = None
    idempotency_key: str | None = None
    status: str
    form_status: str = "SUBMITTED"
    review_remarks: str | None = None
    submitted_at: datetime
    reviewed_at: datetime | None = None
    model_config = {"from_attributes": True}
