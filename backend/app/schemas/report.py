from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ReportGeneratePayload(BaseModel):
    report_type: str
    period_key: Optional[str] = None
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    store_code: Optional[str] = None
    staff_id: Optional[str] = None
    manager_id: Optional[str] = None
    department: Optional[str] = None
    role_key: Optional[str] = None
    format: str = "json"
