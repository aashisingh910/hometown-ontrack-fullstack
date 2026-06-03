from typing import Optional

from pydantic import BaseModel, Field


class AchievementGoalCreatePayload(BaseModel):
    goal_type: str = "course_completion"
    title: str = Field(..., min_length=3)
    description: Optional[str] = None
    target_value: float = Field(..., ge=1)
    target_date: Optional[str] = None


class AchievementGoalUpdatePayload(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    target_value: Optional[float] = None
    current_value: Optional[float] = None
    target_date: Optional[str] = None
    status: Optional[str] = None
