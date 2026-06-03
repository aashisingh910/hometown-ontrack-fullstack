from typing import Literal, Optional
from pydantic import BaseModel

CoordinateConfidence = Literal[
    "verified_public_source",
    "verified_nearby_public_source",
    "approx_verify",
    "needs_coordinate_verification",
]


class StoreBase(BaseModel):
    store_code: str
    store_name: str
    city: str
    state: str
    region: str
    address: Optional[str] = None
    phone: Optional[str] = None
    manager_id: Optional[str] = None
    manager_name: Optional[str] = None
    manager_email: Optional[str] = None
    team_size: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    geofence_radius_meters: int = 200
    coordinate_confidence: Optional[CoordinateConfidence] = None
    status: str = "active"


class StoreCreate(StoreBase):
    pass


class StoreUpdate(BaseModel):
    store_name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    region: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    manager_id: Optional[str] = None
    manager_name: Optional[str] = None
    manager_email: Optional[str] = None
    team_size: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    geofence_radius_meters: Optional[int] = None
    coordinate_confidence: Optional[CoordinateConfidence] = None
    status: Optional[str] = None


class StoreResponse(StoreBase):
    id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = {"from_attributes": True}


class StoreImportItem(BaseModel):
    id: str
    store_code: str
    store_name: str
    city: str
    state: str
    region: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    geofence_radius_meters: int = 200
    coordinate_confidence: Optional[CoordinateConfidence] = None


class StoreImportPayload(BaseModel):
    stores: list[StoreImportItem]
    overwrite: bool = False
