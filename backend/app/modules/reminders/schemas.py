from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class ReminderOut(BaseModel):
    id: str
    user_id: str
    title: str
    message: Optional[str]
    reminder_type: str
    related_entity_type: Optional[str]
    related_entity_id: Optional[str]
    remind_at: datetime
    is_dismissed: bool
    dismissed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateReminderRequest(BaseModel):
    title: str
    message: Optional[str] = None
    reminder_type: str = "personal"
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
    remind_at: datetime


class UpdateReminderRequest(BaseModel):
    title: Optional[str] = None
    message: Optional[str] = None
    remind_at: Optional[datetime] = None
