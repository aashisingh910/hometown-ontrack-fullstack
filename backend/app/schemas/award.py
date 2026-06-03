from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class AwardRuleCreatePayload(BaseModel):
    award_name: str = Field(..., min_length=2)
    award_category: str
    description: Optional[str] = None
    criteria_type: str
    criteria_value: float = 0
    badge_level: str = "bronze"
    icon: str = "award"
    points: int = 10
    status: str = "active"


class AwardRuleUpdatePayload(BaseModel):
    award_name: Optional[str] = None
    award_category: Optional[str] = None
    description: Optional[str] = None
    criteria_type: Optional[str] = None
    criteria_value: Optional[float] = None
    badge_level: Optional[str] = None
    icon: Optional[str] = None
    points: Optional[int] = None
    status: Optional[str] = None


class AwardNominationPayload(BaseModel):
    staff_id: str
    award_name: str
    award_category: str
    reason: str
    badge_level: str = "silver"
    points: int = 50


class AwardIssuePayload(BaseModel):
    staff_id: str
    award_name: str
    award_category: str
    reason: str
    badge_level: str = "gold"
    points: int = 100
    period_key: Optional[str] = None
