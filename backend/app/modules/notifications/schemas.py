from datetime import datetime
from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: str
    user_id: str
    title: str
    message: str
    type: str
    read: bool
    deep_link: str | None = None
    created_at: str
    model_config = {"from_attributes": True}

    @classmethod
    def from_model(cls, n) -> "NotificationOut":
        return cls(
            id=n.id,
            user_id=n.user_id,
            title=n.title,
            message=n.message,
            type=n.notification_type,
            read=n.is_read,
            deep_link=getattr(n, "deep_link", None),
            created_at=n.created_at.isoformat(),
        )


class SendNotificationRequest(BaseModel):
    user_id: str
    title: str
    message: str
    notification_type: str = "general"
    deep_link: str | None = None
