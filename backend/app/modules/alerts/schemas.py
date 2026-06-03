from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class AlertOut(BaseModel):
    id: str
    user_id: str
    title: str
    message: str
    alert_type: str
    severity: str
    related_entity_type: Optional[str]
    related_entity_id: Optional[str]
    is_acknowledged: bool
    acknowledged_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateAlertRequest(BaseModel):
    user_id: str
    title: str
    message: str
    alert_type: str = "general"
    severity: str = "medium"
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
