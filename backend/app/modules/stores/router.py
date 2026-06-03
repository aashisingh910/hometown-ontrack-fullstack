from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException
from .models import Store, Region
from .schemas import StoreOut, StoreCreate, RegionOut, RegionCreate

router = APIRouter(tags=["stores"])


@router.get("/stores")
def list_stores(db: Session = Depends(get_db), _=Depends(get_current_active_user)):
    stores = db.query(Store).filter(Store.active == True).all()
    return ApiResponse.ok([StoreOut.model_validate(s) for s in stores])


@router.get("/stores/{store_id}")
def get_store(store_id: str, db: Session = Depends(get_db), _=Depends(get_current_active_user)):
    store = db.query(Store).filter(Store.id == store_id).first()
    if not store:
        raise NotFoundException("Store")
    return ApiResponse.ok(StoreOut.model_validate(store))


@router.post("/stores")
def create_store(
    body: StoreCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN")),
):
    store = Store(**body.model_dump())
    db.add(store)
    db.commit()
    db.refresh(store)
    return ApiResponse.ok(StoreOut.model_validate(store), "Store created")


@router.get("/regions")
def list_regions(db: Session = Depends(get_db), _=Depends(get_current_active_user)):
    regions = db.query(Region).filter(Region.active == True).all()
    return ApiResponse.ok([RegionOut.model_validate(r) for r in regions])


@router.post("/regions")
def create_region(
    body: RegionCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN")),
):
    region = Region(**body.model_dump())
    db.add(region)
    db.commit()
    db.refresh(region)
    return ApiResponse.ok(RegionOut.model_validate(region), "Region created")
