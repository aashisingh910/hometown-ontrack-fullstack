from typing import List, Optional

from pydantic import BaseModel, Field


class IncentiveRuleCreatePayload(BaseModel):
    rule_name: str
    achievement_min: float
    achievement_max: float
    incentive_percentage: float = 0
    bonus_amount: float = 0
    role_keys: List[str] = []
    status: str = "active"


class IncentiveRuleUpdatePayload(BaseModel):
    rule_name: Optional[str] = None
    achievement_min: Optional[float] = None
    achievement_max: Optional[float] = None
    incentive_percentage: Optional[float] = None
    bonus_amount: Optional[float] = None
    role_keys: Optional[List[str]] = None
    status: Optional[str] = None


class DreamTargetCreatePayload(BaseModel):
    title: str = Field(..., min_length=2)
    target_amount: float = Field(..., ge=0)
    description: Optional[str] = None


class IncentivePayoutReviewPayload(BaseModel):
    status: str
    admin_remarks: Optional[str] = None


class IncentiveUpdatePayload(BaseModel):
    base_incentive: Optional[float] = None
    performance_bonus: Optional[float] = None
    special_bonus: Optional[float] = None
    deduction: Optional[float] = None
    total_incentive: Optional[float] = None
    admin_remark: Optional[str] = None


class IncentiveRemarkPayload(BaseModel):
    remark: Optional[str] = None


class PayoutApprovePayload(BaseModel):
    approved_amount: float
    remark: Optional[str] = None


class PayoutRejectPayload(BaseModel):
    remark: str
