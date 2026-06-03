from datetime import datetime
from pydantic import BaseModel


class CertificateOut(BaseModel):
    id: str
    certificate_code: str
    user_id: str
    course_id: str
    course_title: str
    employee_name: str
    employee_id: str
    store_name: str
    score: float
    certificate_url: str | None = None
    verification_url: str | None = None
    issued_at: datetime
    status: str
    model_config = {"from_attributes": True}


class GenerateCertificateRequest(BaseModel):
    course_id: str
    quiz_attempt_id: str | None = None
    score: float


class VerifyCertificateOut(BaseModel):
    valid: bool
    certificate: CertificateOut | None = None
