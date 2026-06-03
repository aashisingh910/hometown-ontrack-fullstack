from pydantic import BaseModel
from ..users.schemas import UserOut


class SendOtpRequest(BaseModel):
    mobile: str
    country_code: str = "+91"


class SendOtpResponse(BaseModel):
    message: str
    expires_in_seconds: int = 300


class VerifyOtpRequest(BaseModel):
    mobile: str
    country_code: str = "+91"
    otp: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthResponse(BaseModel):
    user: UserOut
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    user: UserOut
    token_type: str = "bearer"
