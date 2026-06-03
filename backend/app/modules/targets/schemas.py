from datetime import datetime
from pydantic import BaseModel, field_validator


class TargetOut(BaseModel):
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

    @classmethod
    def from_model(cls, t) -> "TargetOut":
        pct = round((t.achieved_value / t.target_value * 100), 1) if t.target_value else 0
        if pct >= 110:
            status = "exceeded"
        elif pct >= 100:
            status = "achieved"
        elif t.status == "in_progress":
            status = "in_progress"
        else:
            status = t.status
        return cls(
            id=t.id,
            user_id=t.user_id,
            target_type=t.target_type,
            metric_type=t.metric_type,
            category=t.category,
            period_type=t.period_type,
            period_start=t.period_start,
            period_end=t.period_end,
            target_value=t.target_value,
            achieved_value=t.achieved_value,
            achievement_percentage=pct,
            unit=t.unit,
            status=status,
        )


class TargetCreate(BaseModel):
    user_id: str
    target_type: str
    metric_type: str
    category: str
    period_type: str
    period_start: str
    period_end: str
    target_value: float
    unit: str = ""


class TargetUpdate(BaseModel):
    achieved_value: float | None = None
    target_value: float | None = None
    status: str | None = None
