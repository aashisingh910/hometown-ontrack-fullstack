from datetime import datetime
from pydantic import BaseModel


class DraftUpsertRequest(BaseModel):
    form_type: str
    entity_id: str = ""
    draft_data: dict


class DraftOut(BaseModel):
    id: str
    form_type: str
    entity_id: str
    draft_data: dict
    last_saved_at: datetime
    model_config = {"from_attributes": True}
