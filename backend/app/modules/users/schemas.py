from datetime import datetime
import re
from typing import Optional
from pydantic import BaseModel, field_validator


class UserOut(BaseModel):
    id: str
    employee_code: str
    full_name: str
    mobile: str
    email: str | None = None
    role: str
    designation: str | None = None
    department: str | None = None
    store_id: str | None = None
    region_id: str | None = None
    profile_photo_url: str | None = None
    date_of_joining: str | None = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserCreate(BaseModel):
    employee_code: str
    full_name: str
    mobile: str
    email: str | None = None
    role: str = "STORE_STAFF"
    designation: str | None = None
    department: str | None = None
    store_id: str | None = None
    region_id: str | None = None
    date_of_joining: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = None
    email: str | None = None
    designation: str | None = None
    department: str | None = None
    store_id: str | None = None
    region_id: str | None = None


class ProfileOut(BaseModel):
    id: str
    employee_code: str
    full_name: str
    mobile: str
    email: str | None = None
    role: str
    designation: str | None = None
    department: str | None = None
    store_id: str | None = None
    region_id: str | None = None
    profile_photo_url: str | None = None
    date_of_joining: str | None = None
    alternate_mobile: str | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_mobile: str | None = None
    date_of_birth: str | None = None
    preferred_language: str | None = None
    bio: str | None = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    alternate_mobile: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_mobile: Optional[str] = None
    date_of_birth: Optional[str] = None
    preferred_language: Optional[str] = None
    bio: Optional[str] = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("Full name must be at least 2 characters.")
            if len(v) > 200:
                raise ValueError("Full name must not exceed 200 characters.")
        return v

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.strip():
            if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", v):
                raise ValueError("Please enter a valid email address.")
        return v

    @field_validator("alternate_mobile")
    @classmethod
    def validate_alternate_mobile(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.strip():
            if not re.match(r"^[6-9]\d{9}$", v):
                raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return v

    @field_validator("emergency_contact_mobile")
    @classmethod
    def validate_emergency_mobile(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.strip():
            if not re.match(r"^[6-9]\d{9}$", v):
                raise ValueError("Please enter a valid 10-digit Indian mobile number.")
        return v

    @field_validator("bio")
    @classmethod
    def validate_bio(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.strip()) > 500:
            raise ValueError("Bio must not exceed 500 characters.")
        return v

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.strip():
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
                raise ValueError("date_of_birth must be in YYYY-MM-DD format.")
        return v
