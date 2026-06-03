from typing import Optional

from pydantic import BaseModel


class StoreConversionCreatePayload(BaseModel):
    period_key: str
    store_code: str

    footfall: int = 0
    leads: int = 0
    orders_count: int = 0
    sales_amount: float = 0
    target_amount: float = 0

    status: str = "in_progress"
    remarks: Optional[str] = None


class StoreConversionUpdatePayload(BaseModel):
    footfall: Optional[int] = None
    leads: Optional[int] = None
    orders_count: Optional[int] = None
    sales_amount: Optional[float] = None
    target_amount: Optional[float] = None
    status: Optional[str] = None
    remarks: Optional[str] = None
