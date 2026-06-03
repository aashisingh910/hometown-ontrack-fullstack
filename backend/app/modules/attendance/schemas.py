from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, field_validator


class CheckInRequest(BaseModel):
    latitude: float
    longitude: float
    accuracy: float | None = None
    device_id: str | None = None
    device_model: str | None = None


class CheckOutRequest(BaseModel):
    latitude: float
    longitude: float
    accuracy: float | None = None


class AttendanceOut(BaseModel):
    id: str
    user_id: str
    store_id: str
    attendance_date: date
    check_in_time: datetime | None = None
    check_out_time: datetime | None = None
    check_in_latitude: float | None = None
    check_in_longitude: float | None = None
    check_in_distance_meters: float | None = None
    check_out_distance_meters: float | None = None
    status: str
    created_at: datetime
    model_config = {"from_attributes": True}


class TodayAttendanceOut(BaseModel):
    checked_in: bool
    checked_out: bool
    check_in_time: str | None = None
    check_out_time: str | None = None
    distance_meters: float | None = None
    status: str | None = None


_VALID_CORRECTION_TYPES = {
    "forgot_check_in", "forgot_check_out", "wrong_location",
    "network_issue", "manager_exception",
}


class CorrectionRequestCreate(BaseModel):
    correction_type: Optional[str] = None
    attendance_date: str
    reason: str
    requested_check_in: Optional[str] = None
    requested_check_out: Optional[str] = None

    @field_validator("correction_type")
    @classmethod
    def validate_correction_type(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        if v not in _VALID_CORRECTION_TYPES:
            raise ValueError(f"correction_type must be one of: {', '.join(sorted(_VALID_CORRECTION_TYPES))}")
        return v

    @field_validator("attendance_date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        import re
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("attendance_date must be in YYYY-MM-DD format.")
        return v

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10:
            raise ValueError("Reason must be at least 10 characters.")
        if len(v) > 500:
            raise ValueError("Reason must not exceed 500 characters.")
        return v


class CorrectionRejectRequest(BaseModel):
    remarks: str | None = None


class CorrectionRequestOut(BaseModel):
    id: str
    user_id: str
    staff_name: Optional[str] = None
    correction_type: Optional[str] = None
    attendance_date: str
    reason: str
    requested_check_in: Optional[str] = None
    requested_check_out: Optional[str] = None
    status: str
    form_status: str = "SUBMITTED"
    manager_remarks: Optional[str] = None
    created_at: datetime
    model_config = {"from_attributes": True}
