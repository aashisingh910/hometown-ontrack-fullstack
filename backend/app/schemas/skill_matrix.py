from __future__ import annotations

from typing import Optional, List

from pydantic import BaseModel, Field


class SkillTemplateCreatePayload(BaseModel):
    role_key: str
    department: str
    template_name: str
    description: Optional[str] = None
    skills: List[dict] = []
    status: str = "active"


class SkillTemplateUpdatePayload(BaseModel):
    role_key: Optional[str] = None
    department: Optional[str] = None
    template_name: Optional[str] = None
    description: Optional[str] = None
    skills: Optional[List[dict]] = None
    status: Optional[str] = None


class SkillRecalculatePayload(BaseModel):
    period_key: Optional[str] = None
    staff_ids: List[str] = []


class ManagerSkillRatingPayload(BaseModel):
    period_key: Optional[str] = None
    ratings: List[dict] = Field(default_factory=list)
    remarks: Optional[str] = None


class CoachingPlanCreatePayload(BaseModel):
    staff_id: str
    period_key: Optional[str] = None
    skill_key: str
    skill_name: str
    coaching_title: str
    coaching_notes: Optional[str] = None
    current_score: float = 0
    target_score: float = 70
    recommended_courses: List[str] = []
    recommended_assignments: List[str] = []
    priority: str = "medium"
    due_date: Optional[str] = None


class CoachingSessionCreatePayload(BaseModel):
    session_date: str
    coaching_type: str = "1:1 coaching"
    manager_notes: str
    staff_commitment: Optional[str] = None
    next_review_date: Optional[str] = None
    session_outcome: str = "in_progress"


class CoachingPlanClosePayload(BaseModel):
    closing_note: Optional[str] = None
    final_score: Optional[float] = None
    status: str = "closed"
