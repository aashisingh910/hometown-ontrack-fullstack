from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel, Field


class ChecklistTemplateCreatePayload(BaseModel):
    title: str = Field(..., min_length=3)
    description: Optional[str] = None
    checklist_type: str = "general"
    frequency: str = "daily"

    role_keys: List[str] = []
    departments: List[str] = []
    store_codes: List[str] = []
    zones: List[str] = []

    requires_manager_review: bool = True
    requires_photo: bool = False
    allow_remarks: bool = True

    priority: str = "medium"
    estimated_minutes: int = 10
    status: str = "draft"


class ChecklistTemplateUpdatePayload(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    checklist_type: Optional[str] = None
    frequency: Optional[str] = None

    role_keys: Optional[List[str]] = None
    departments: Optional[List[str]] = None
    store_codes: Optional[List[str]] = None
    zones: Optional[List[str]] = None

    requires_manager_review: Optional[bool] = None
    requires_photo: Optional[bool] = None
    allow_remarks: Optional[bool] = None

    priority: Optional[str] = None
    estimated_minutes: Optional[int] = None
    status: Optional[str] = None


class ChecklistItemCreatePayload(BaseModel):
    item_text: str = Field(..., min_length=3)
    item_type: str = "yes_no"
    item_order: int = 1
    is_required: bool = True
    requires_photo: bool = False
    allow_remarks: bool = True
    status: str = "active"


class ChecklistItemUpdatePayload(BaseModel):
    item_text: Optional[str] = None
    item_type: Optional[str] = None
    item_order: Optional[int] = None
    is_required: Optional[bool] = None
    requires_photo: Optional[bool] = None
    allow_remarks: Optional[bool] = None
    status: Optional[str] = None


class ChecklistAssignPayload(BaseModel):
    template_id: str
    staff_ids: List[str] = []
    due_date: Optional[str] = None
    assigned_date: Optional[str] = None


class ChecklistItemSubmitPayload(BaseModel):
    response_value: Any
    remarks: Optional[str] = None
    photo_url: Optional[str] = None


class ChecklistSubmitPayload(BaseModel):
    items: List[dict] = []
    final_remarks: Optional[str] = None


class ChecklistReviewPayload(BaseModel):
    review_status: str = "approved"
    manager_remarks: Optional[str] = None
