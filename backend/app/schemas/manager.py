from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class ManagerBase(BaseModel):
    employee_code: Optional[str] = None
    full_name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr
    mobile: Optional[str] = None

    department: str = "STORE OPERATIONS"
    designation: str = "Store Manager"

    store_id: Optional[str] = None
    store_code: Optional[str] = None
    site_code: Optional[str] = None
    store_name: Optional[str] = None

    city: Optional[str] = None
    state: Optional[str] = None
    zone: Optional[str] = None

    status: str = "active"


class ManagerCreate(ManagerBase):
    password: str = "manager@123"


class ManagerUpdate(BaseModel):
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

    city: Optional[str] = None
    state: Optional[str] = None
    zone: Optional[str] = None

    status: Optional[str] = None


class ManagerImportPayload(BaseModel):
    managers: list[ManagerCreate]


class AssignManagerStorePayload(BaseModel):
    store_id: str


class ManagerResponse(ManagerBase):
    id: str
    role: str = "MANAGER"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = {"from_attributes": True}
