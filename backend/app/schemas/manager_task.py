from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class ManagerTaskCreatePayload(BaseModel):
    staff_id: str
    task_type: str = "daily_duty"
    source_type: str = "manual"
    source_id: Optional[str] = None
    priority: str = "medium"
    title: str = Field(..., min_length=3)
    description: Optional[str] = None
    assigned_date: Optional[str] = None
    due_date: Optional[str] = None
    due_time: Optional[str] = None
    is_recurring: bool = False
    recurrence: Optional[str] = None
    proof_required: bool = False
    completion_note_required: bool = False


class ManagerTaskUpdatePayload(BaseModel):
    task_type: Optional[str] = None
    source_type: Optional[str] = None
    source_id: Optional[str] = None
    priority: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[str] = None
    due_time: Optional[str] = None
    status: Optional[str] = None
    progress_percentage: Optional[float] = None
    proof_required: Optional[bool] = None
    completion_note_required: Optional[bool] = None


class StaffTaskUpdatePayload(BaseModel):
    progress_percentage: float = Field(..., ge=0, le=100)
    staff_note: Optional[str] = None
    proof_url: Optional[str] = None


class StaffTaskCompletePayload(BaseModel):
    completion_note: Optional[str] = None
    proof_url: Optional[str] = None


class ManagerTaskReviewPayload(BaseModel):
    review_status: str = "approved"
    manager_remarks: Optional[str] = None
    rating: Optional[int] = Field(None, ge=1, le=5)


class ManagerTaskReopenPayload(BaseModel):
    manager_remarks: Optional[str] = None
