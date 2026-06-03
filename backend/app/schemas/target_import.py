from typing import Optional

from pydantic import BaseModel, Field


class StoreTargetImportItem(BaseModel):
    store_code: str
    target_amount: float = Field(..., ge=0)
    last_month_target_amount: float = 0
    last_month_achieved_amount: float = 0


class StoreTargetBulkImportPayload(BaseModel):
    period_key: str
    items: list[StoreTargetImportItem]


class EmployeeTargetImportItem(BaseModel):
    employee_code: str
    target_amount: float = Field(..., ge=0)
    target_orders: int = 0
    last_month_target_amount: float = 0
    last_month_achieved_amount: float = 0


class EmployeeTargetBulkImportPayload(BaseModel):
    period_key: str
    items: list[EmployeeTargetImportItem]


class DailySalesImportItem(BaseModel):
    sales_date: str
    employee_code: str
    order_id: str
    order_amount: float = Field(..., ge=0)
    product_category: Optional[str] = None
    customer_name: Optional[str] = None
    quantity: int = 1
    payment_status: str = "paid"
    order_status: str = "confirmed"


class DailySalesBulkImportPayload(BaseModel):
    items: list[DailySalesImportItem]


class FullTargetBulkImportPayload(BaseModel):
    period_key: str
    store_targets: list[StoreTargetImportItem] = []
    employee_targets: list[EmployeeTargetImportItem] = []
    daily_sales: list[DailySalesImportItem] = []
