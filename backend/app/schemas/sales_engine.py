from typing import Optional

from pydantic import BaseModel, Field


class SalesOrderCreatePayload(BaseModel):
    sales_date: str
    employee_code: str
    order_id: str
    order_amount: float = Field(..., ge=0)
    product_category: Optional[str] = None
    product_name: Optional[str] = None
    customer_name: Optional[str] = None
    customer_mobile: Optional[str] = None
    quantity: int = 1
    payment_status: str = "paid"
    order_status: str = "confirmed"
    remarks: Optional[str] = None


class SalesOrderUpdatePayload(BaseModel):
    order_amount: Optional[float] = None
    product_category: Optional[str] = None
    product_name: Optional[str] = None
    customer_name: Optional[str] = None
    customer_mobile: Optional[str] = None
    quantity: Optional[int] = None
    payment_status: Optional[str] = None
    order_status: Optional[str] = None
    remarks: Optional[str] = None


class SalesCorrectionRequestPayload(BaseModel):
    order_id: str
    correction_type: str
    requested_order_amount: Optional[float] = None
    requested_order_status: Optional[str] = None
    reason: str = Field(..., min_length=5)


class SalesCorrectionReviewPayload(BaseModel):
    status: str
    manager_remarks: Optional[str] = None
