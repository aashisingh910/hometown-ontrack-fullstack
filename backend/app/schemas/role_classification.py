from typing import Optional

from pydantic import BaseModel, Field


class RoleClassificationRuleCreatePayload(BaseModel):
    role_key: str = Field(..., min_length=2)
    role_name: str = Field(..., min_length=2)
    department_keywords: list[str] = []
    designation_keywords: list[str] = []
    course_path: str
    checklist_group: str
    target_type: str
    skill_matrix_group: str
    coaching_group: str
    priority: int = 100
    status: str = "active"


class RoleClassificationRuleUpdatePayload(BaseModel):
    role_name: Optional[str] = None
    department_keywords: Optional[list[str]] = None
    designation_keywords: Optional[list[str]] = None
    course_path: Optional[str] = None
    checklist_group: Optional[str] = None
    target_type: Optional[str] = None
    skill_matrix_group: Optional[str] = None
    coaching_group: Optional[str] = None
    priority: Optional[int] = None
    status: Optional[str] = None


class ManualRoleClassificationPayload(BaseModel):
    role_key: str
    skill_level: Optional[str] = "new"
    reason: Optional[str] = None
