from typing import Optional

from pydantic import BaseModel, Field


class AttendanceMonthQuery(BaseModel):
    year: int = Field(..., ge=2020, le=2100)
    month: int = Field(..., ge=1, le=12)


class AttendanceGraphQuery(BaseModel):
    year: int = Field(..., ge=2020, le=2100)
    month: int = Field(..., ge=1, le=12)
    store_code: Optional[str] = None
    staff_id: Optional[str] = None
