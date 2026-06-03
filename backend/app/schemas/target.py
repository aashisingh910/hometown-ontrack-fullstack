from typing import Optional

from pydantic import BaseModel, Field


class TargetPeriodCreatePayload(BaseModel):
    year: int
    month: int
    period_name: Optional[str] = None
    status: str = "active"


class StoreTargetCreatePayload(BaseModel):
    period_key: str
    store_code: str
    target_amount: float = Field(..., ge=0)
    last_month_target_amount: float = 0
    last_month_achieved_amount: float = 0


class EmployeeTargetCreatePayload(BaseModel):
    period_key: str
    employee_code: str
    target_amount: float = Field(..., ge=0)
    target_orders: int = 0
    last_month_target_amount: float = 0
    last_month_achieved_amount: float = 0


class DailySaleCreatePayload(BaseModel):
    sales_date: str
    employee_code: str
    order_id: str
    order_amount: float = Field(..., ge=0)
    product_category: Optional[str] = None
    customer_name: Optional[str] = None
    quantity: int = 1
    payment_status: str = "paid"
    order_status: str = "confirmed"


class TargetActionCreatePayload(BaseModel):
    staff_id: str
    period_key: str
    action_type: str
    priority: str = "medium"
    title: str
    description: str
    due_date: Optional[str] = None


class TargetActionUpdatePayload(BaseModel):
    priority: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[str] = None
    status: Optional[str] = None


class StoreTargetUpdatePayload(BaseModel):
    target_amount: Optional[float] = None
    achieved_amount: Optional[float] = None
    last_month_target_amount: Optional[float] = None
    last_month_achieved_amount: Optional[float] = None
    status: Optional[str] = None


class EmployeeTargetUpdatePayload(BaseModel):
    target_amount: Optional[float] = None
    target_orders: Optional[int] = None
    achieved_amount: Optional[float] = None
    achieved_orders: Optional[int] = None
    last_month_target_amount: Optional[float] = None
    last_month_achieved_amount: Optional[float] = None
    incentive_eligible: Optional[bool] = None
    incentive_amount: Optional[float] = None
    status: Optional[str] = None
