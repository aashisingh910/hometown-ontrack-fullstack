from typing import Optional

from pydantic import BaseModel


class ReportGeneratePayload(BaseModel):
    report_type: str

    period_key: Optional[str] = None
    date: Optional[str] = None
    month: Optional[str] = None

    store_code: Optional[str] = None
    staff_id: Optional[str] = None
    employee_code: Optional[str] = None
    department: Optional[str] = None

    format: str = "json"
