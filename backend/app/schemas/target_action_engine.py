from typing import Optional

from pydantic import BaseModel, Field


class TargetActionCreatePayload(BaseModel):
    staff_id: str
    period_key: str
    action_type: str = "target_recovery"
    priority: str = "medium"
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=5)
    due_date: Optional[str] = None


class TargetActionUpdatePayload(BaseModel):
    action_type: Optional[str] = None
    priority: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[str] = None
    status: Optional[str] = None


class StaffActionProgressPayload(BaseModel):
    progress_percentage: int = Field(..., ge=0, le=100)
    staff_progress_note: str = Field(..., min_length=3)


class ManagerActionReviewPayload(BaseModel):
    manager_review_status: str = "reviewed"
    manager_review_note: Optional[str] = None
    close_action: bool = False


class GenerateLowPerformanceActionsPayload(BaseModel):
    period_key: str
    threshold: float = 60
    create_duplicate: bool = False
