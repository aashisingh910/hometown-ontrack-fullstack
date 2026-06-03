from datetime import datetime
from pydantic import BaseModel


class RegionOut(BaseModel):
    id: str
    name: str
    code: str
    active: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class RegionCreate(BaseModel):
    name: str
    code: str


class StoreOut(BaseModel):
    id: str
    store_code: str
    store_name: str
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None
    region_id: str | None = None
    latitude: float
    longitude: float
    geofence_radius_meters: int
    active: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class StoreCreate(BaseModel):
    store_code: str
    store_name: str
    address: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None
    region_id: str | None = None
    latitude: float
    longitude: float
    geofence_radius_meters: int = 150
