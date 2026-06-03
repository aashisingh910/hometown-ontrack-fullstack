from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class ManagerCreatePayload(BaseModel):
    employee_code: Optional[str] = None
    full_name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    mobile: Optional[str] = None
    password: str = "manager@123"

    department: str = "STORE OPERATIONS"
    designation: str = "Store Manager"

    store_id: Optional[str] = None
    store_code: Optional[str] = None
    site_code: Optional[str] = None
    store_name: Optional[str] = None

    weekly_off: Optional[str] = None
    joining_date: Optional[str] = None

    status: str = "active"


class ManagerUpdatePayload(BaseModel):
    employee_code: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    mobile: Optional[str] = None

    department: Optional[str] = None
    designation: Optional[str] = None

    store_id: Optional[str] = None
    store_code: Optional[str] = None
    site_code: Optional[str] = None
    store_name: Optional[str] = None

    weekly_off: Optional[str] = None
    joining_date: Optional[str] = None

    status: Optional[str] = None


class AssignManagerStorePayload(BaseModel):
    store_id: str


class ResetManagerPasswordPayload(BaseModel):
    new_password: str = Field(..., min_length=6)
