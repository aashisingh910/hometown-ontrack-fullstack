from datetime import datetime
from pydantic import BaseModel, field_validator
import re


class ShiftDutyCreate(BaseModel):
    assigned_to_id: str
    shift_date: str
    shift_start: str
    shift_end: str
    description: str | None = None

    @field_validator("shift_date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("shift_date must be YYYY-MM-DD")
        return v

    @field_validator("shift_start", "shift_end")
    @classmethod
    def validate_time(cls, v: str) -> str:
        if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", v):
            raise ValueError("Time must be HH:MM in 24-hour format")
        return v


class ShiftDutyOut(BaseModel):
    id: str
    store_id: str | None = None
    assigned_by_id: str
    assigned_by_name: str
    assigned_to_id: str
    assigned_to_name: str
    shift_date: str
    shift_start: str
    shift_end: str
    description: str | None = None
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}
