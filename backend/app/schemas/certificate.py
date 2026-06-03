from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class CertificateIssuePayload(BaseModel):
    staff_id: str
    employee_code: str
    staff_name: str
    store_code: Optional[str] = None
    store_name: Optional[str] = None
    course_id: str
    course_title: str
    percentage: float = 0.0
    grade: Optional[str] = None
    template_key: str = "premium_gold"
    issued_by: Optional[str] = None
    issued_by_name: Optional[str] = None
    notes: Optional[str] = None


class CertificateRevokePayload(BaseModel):
    reason: str = Field(..., min_length=3)
