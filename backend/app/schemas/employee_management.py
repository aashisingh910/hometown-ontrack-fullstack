from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class EmployeeCreatePayload(BaseModel):
    full_name: str
    email: str
    mobile: Optional[str] = None
    employee_code: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    store_id: Optional[str] = None
    store_code: Optional[str] = None
    manager_id: Optional[str] = None
    weekly_off: Optional[str] = None
    joining_date: Optional[str] = None
    password: Optional[str] = None
    status: Optional[str] = None


class EmployeeUpdatePayload(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    mobile: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    store_id: Optional[str] = None
    store_code: Optional[str] = None
    status: Optional[str] = None
    weekly_off: Optional[str] = None
    joining_date: Optional[str] = None
    manager_id: Optional[str] = None


class EmployeeImportPayload(BaseModel):
    employees: list[EmployeeCreatePayload]


class AssignEmployeeStorePayload(BaseModel):
    store_id: str


class AssignEmployeeManagerPayload(BaseModel):
    manager_id: str


class ResetEmployeePasswordPayload(BaseModel):
    new_password: str
