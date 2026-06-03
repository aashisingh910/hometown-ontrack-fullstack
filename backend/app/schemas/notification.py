from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class NotificationCreatePayload(BaseModel):
    recipient_id: str
    recipient_role: str
    notification_type: str
    title: str = Field(..., min_length=2)
    message: str = Field(..., min_length=2)
    priority: str = "medium"
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    deep_link: Optional[str] = None


class PushTokenPayload(BaseModel):
    device_id: str
    expo_push_token: str
    platform: str = "android"


class NotificationReadPayload(BaseModel):
    notification_ids: list[str] = []
