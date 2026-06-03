from typing import Optional

from pydantic import BaseModel, Field


class LocationPayload(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = Field(None, ge=0)
    altitude: Optional[float] = None
    heading: Optional[float] = None
    speed: Optional[float] = None
    device_timestamp: Optional[str] = None
    remarks: Optional[str] = None


class AttendanceCheckInPayload(LocationPayload):
    pass


class AttendanceCheckOutPayload(LocationPayload):
    pass


class AttendanceMonthlyQuery(BaseModel):
    year: int
    month: int
