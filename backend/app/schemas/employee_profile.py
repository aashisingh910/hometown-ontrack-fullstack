from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, EmailStr


class EmployeeProfilePersonalUpdate(BaseModel):
    profile_photo_url: Optional[str] = None
    alternate_mobile: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_mobile: Optional[str] = None
    preferred_language: Optional[str] = None
    bio: Optional[str] = None


class EmployeeProfileAdminUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    mobile: Optional[str] = None

    department: Optional[str] = None
    designation: Optional[str] = None
    role_key: Optional[str] = None
    job_status: Optional[str] = None
    employment_type: Optional[str] = None

    store_id: Optional[str] = None
    store_code: Optional[str] = None
    site_code: Optional[str] = None
    store_name: Optional[str] = None

    manager_id: Optional[str] = None
    manager_name: Optional[str] = None
    manager_email: Optional[str] = None

    skill_level: Optional[str] = None
    risk_status: Optional[str] = None

    profile_photo_url: Optional[str] = None
    alternate_mobile: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_mobile: Optional[str] = None
    preferred_language: Optional[str] = None
    bio: Optional[str] = None
