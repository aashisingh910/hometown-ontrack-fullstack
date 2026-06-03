from typing import Literal, Optional

from pydantic import BaseModel, EmailStr


UserRole = Literal["ADMIN", "MANAGER", "STAFF"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class AuthUserResponse(BaseModel):
    id: str
    employee_code: Optional[str] = None
    full_name: str
    email: str
    role: UserRole
    status: str

    department: Optional[str] = None
    designation: Optional[str] = None

    store_id: Optional[str] = None
    store_code: Optional[str] = None
    store_name: Optional[str] = None

    manager_id: Optional[str] = None
    manager_name: Optional[str] = None


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: AuthUserResponse
