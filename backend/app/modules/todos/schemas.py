from datetime import datetime
from pydantic import BaseModel, field_validator
from typing import Optional

VALID_PRIORITIES = {"low", "medium", "high", "urgent"}
VALID_TYPES = {"personal", "manager_assigned", "course", "assignment", "target", "document"}


class TodoOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str]
    priority: str
    due_date: Optional[str]
    status: str
    todo_type: str
    related_entity_type: Optional[str]
    related_entity_id: Optional[str]
    created_by_id: str
    assigned_to_id: str
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CreateTodoRequest(BaseModel):
    title: str
    description: Optional[str] = None
    priority: str = "medium"
    due_date: Optional[str] = None
    todo_type: str = "personal"
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Title must be at least 3 characters.")
        if len(v) > 300:
            raise ValueError("Title must not exceed 300 characters.")
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        if v not in VALID_PRIORITIES:
            raise ValueError(f"Priority must be one of: {', '.join(VALID_PRIORITIES)}.")
        return v

    @field_validator("todo_type")
    @classmethod
    def validate_todo_type(cls, v: str) -> str:
        if v not in VALID_TYPES:
            raise ValueError(f"todo_type must be one of: {', '.join(VALID_TYPES)}.")
        return v

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, v: Optional[str]) -> Optional[str]:
        import re
        if v is not None and not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("due_date must be in YYYY-MM-DD format.")
        return v


class UpdateTodoRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    due_date: Optional[str] = None
    status: Optional[str] = None
