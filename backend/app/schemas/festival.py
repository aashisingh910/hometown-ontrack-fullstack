from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class FestivalCreatePayload(BaseModel):
    festival_name: str = Field(..., min_length=2)
    festival_date: str
    category: str = "national"
    region: str = "India"
    applicable_states: list[str] = []
    campaign_theme: Optional[str] = None
    suggested_offer: Optional[str] = None
    readiness_start_days_before: int = 14
    priority: str = "medium"
    status: str = "active"


class FestivalUpdatePayload(BaseModel):
    festival_name: Optional[str] = None
    festival_date: Optional[str] = None
    category: Optional[str] = None
    region: Optional[str] = None
    applicable_states: Optional[list[str]] = None
    campaign_theme: Optional[str] = None
    suggested_offer: Optional[str] = None
    readiness_start_days_before: Optional[int] = None
    priority: Optional[str] = None
    status: Optional[str] = None


class FestivalReadinessTemplatePayload(BaseModel):
    tasks: list[dict] = []
    status: str = "active"


class FestivalAssignReadinessPayload(BaseModel):
    store_codes: list[str] = []
    manager_ids: list[str] = []


class FestivalTaskUpdatePayload(BaseModel):
    status: str = "in_progress"
    manager_note: Optional[str] = None


class FestivalTaskCompletePayload(BaseModel):
    completion_note: Optional[str] = None
    proof_url: Optional[str] = None
