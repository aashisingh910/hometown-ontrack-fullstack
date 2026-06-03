from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class AssignmentTemplateCreatePayload(BaseModel):
    title: str = Field(..., min_length=3)
    description: Optional[str] = None
    assignment_type: str = "general"
    difficulty: str = "medium"
    priority: str = "medium"

    role_keys: List[str] = []
    departments: List[str] = []
    skill_levels: List[str] = []
    store_codes: List[str] = []
    zones: List[str] = []

    requires_file: bool = False
    requires_photo: bool = False
    requires_link: bool = False
    requires_text_response: bool = True

    max_marks: float = 10
    pass_marks: float = 6
    estimated_minutes: int = 20

    status: str = "draft"


class AssignmentTemplateUpdatePayload(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignment_type: Optional[str] = None
    difficulty: Optional[str] = None
    priority: Optional[str] = None

    role_keys: Optional[List[str]] = None
    departments: Optional[List[str]] = None
    skill_levels: Optional[List[str]] = None
    store_codes: Optional[List[str]] = None
    zones: Optional[List[str]] = None

    requires_file: Optional[bool] = None
    requires_photo: Optional[bool] = None
    requires_link: Optional[bool] = None
    requires_text_response: Optional[bool] = None

    max_marks: Optional[float] = None
    pass_marks: Optional[float] = None
    estimated_minutes: Optional[int] = None

    status: Optional[str] = None


class AssignmentAssignPayload(BaseModel):
    template_id: str
    staff_ids: List[str] = []
    assigned_date: Optional[str] = None
    due_date: Optional[str] = None


class AssignmentSubmitPayload(BaseModel):
    text_response: Optional[str] = None
    file_url: Optional[str] = None
    photo_url: Optional[str] = None
    link_url: Optional[str] = None


class AssignmentReviewPayload(BaseModel):
    review_status: str = "approved"
    marks_awarded: Optional[float] = None
    manager_remarks: Optional[str] = None
