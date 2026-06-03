from typing import Optional
from pydantic import BaseModel, Field


class StoreCreatePayload(BaseModel):
    store_code: str = Field(..., min_length=1, max_length=50)
    site_code: Optional[str] = None
    store_name: str = Field(..., min_length=2, max_length=255)
    display_name: Optional[str] = None

    brand_name: str = "HomeTown"
    store_type: str = "large_format_store"

    zone: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    address: Optional[str] = None
    pincode: Optional[str] = None

    latitude: Optional[float] = None
    longitude: Optional[float] = None

    manager_id: Optional[str] = None
    status: str = "active"


class StoreUpdatePayload(BaseModel):
    store_name: Optional[str] = None
    display_name: Optional[str] = None
    brand_name: Optional[str] = None
    store_type: Optional[str] = None

    zone: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    address: Optional[str] = None
    pincode: Optional[str] = None

    latitude: Optional[float] = None
    longitude: Optional[float] = None
    geofence_status: Optional[str] = None

    status: Optional[str] = None


class VerifyGeofencePayload(BaseModel):
    latitude: float
    longitude: float
    verification_note: Optional[str] = None


class AssignStoreManagerPayload(BaseModel):
    manager_id: str
