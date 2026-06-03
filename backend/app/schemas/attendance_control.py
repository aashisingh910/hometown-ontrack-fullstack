from typing import Optional

from pydantic import BaseModel, Field


class AttendanceCorrectionCreatePayload(BaseModel):
    attendance_session_id: Optional[str] = None
    correction_type: str = Field(..., min_length=2)
    requested_check_in_time: Optional[str] = None
    requested_check_out_time: Optional[str] = None
    reason: str = Field(..., min_length=5)
    proof_url: Optional[str] = None


class ApprovalPayload(BaseModel):
    manager_remarks: Optional[str] = None


class LeaveRequestCreatePayload(BaseModel):
    leave_type: str = Field(..., min_length=2)
    from_date: str
    to_date: str
    reason: str = Field(..., min_length=5)
    proof_url: Optional[str] = None
