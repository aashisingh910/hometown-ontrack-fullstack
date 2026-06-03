from datetime import datetime
from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_type: str
    file_size: int
    file_url: str
    upload_status: str
    approval_status: str
    form_status: str = "SUBMITTED"
    rejection_reason: str | None = None
    uploaded_at: str
    created_at: datetime
    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, doc) -> "DocumentOut":
        return cls(
            id=doc.id,
            user_id=doc.user_id,
            file_name=doc.file_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            file_url=doc.file_url,
            upload_status=doc.upload_status,
            approval_status=doc.approval_status,
            form_status=getattr(doc, "form_status", "SUBMITTED"),
            rejection_reason=doc.rejection_reason,
            uploaded_at=doc.created_at.strftime("%Y-%m-%d"),
            created_at=doc.created_at,
        )
