from typing import Optional

from pydantic import BaseModel, Field


class WeeklyOffChangeRequestCreatePayload(BaseModel):
    current_off_date: str
    requested_off_date: str
    reason: str = Field(..., min_length=5)
    proof_url: Optional[str] = None


class WeeklyOffApprovalPayload(BaseModel):
    manager_remarks: Optional[str] = None
