from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ProductionTestCaseCreatePayload(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    module: str
    description: Optional[str] = None
    steps: Optional[list[str]] = None
    expected_result: Optional[str] = None
    priority: str = "medium"  # low | medium | high | critical
    test_type: str = "functional"  # functional | integration | uat | regression


class ProductionTestResultPayload(BaseModel):
    test_case_id: str
    status: str  # passed | failed | blocked | skipped
    actual_result: Optional[str] = None
    notes: Optional[str] = None
    environment: str = "uat"  # uat | staging | production
    tester_name: Optional[str] = None


class UATFeedbackPayload(BaseModel):
    module: str
    feedback_type: str  # bug | suggestion | question | praise
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    severity: str = "medium"  # low | medium | high | critical
    screen_name: Optional[str] = None
    user_role: Optional[str] = None
    device_info: Optional[str] = None
    steps_to_reproduce: Optional[str] = None
    attachments: Optional[list[str]] = None


class DeploymentChecklistItemUpdatePayload(BaseModel):
    status: str  # pending | in_progress | done | blocked
    notes: Optional[str] = None
    completed_by: Optional[str] = None
