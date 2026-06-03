from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff, get_current_user
from app.schemas.store import StoreResponse, StoreImportPayload
from app.services import store_service

router = APIRouter(tags=["Stores JSON"])


# ── Public / all-roles ──────────────────────────────────────────────────────

@router.get("/stores/list", response_model=list[StoreResponse])
def list_stores(_=Depends(get_current_user)):
    return store_service.get_all_stores(active_only=True)


@router.get("/stores/list/{store_id}", response_model=StoreResponse)
def get_store(store_id: str, _=Depends(get_current_user)):
    return store_service.get_store_by_id(store_id)


# ── Staff: get own store ────────────────────────────────────────────────────

@router.get("/staff/store/my", response_model=StoreResponse)
def staff_my_store(user: dict = Depends(get_current_staff)):
    store_id = user.get("store_id")
    if not store_id:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No store assigned to your account")
    return store_service.get_store_by_id(store_id)


# ── Manager: get own store ──────────────────────────────────────────────────

@router.get("/manager/store/my", response_model=StoreResponse)
def manager_my_store(user: dict = Depends(get_current_manager)):
    store_id = user.get("store_id")
    if not store_id:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No store assigned to your account")
    return store_service.get_store_by_id(store_id)


# ── Admin: bulk import (kept here, not in management router) ─────────────────

@router.post("/admin/stores/import")
def admin_import_stores(body: StoreImportPayload, _=Depends(get_current_admin)):
    patches: dict[str, dict] = {}
    new_stores: list[dict] = []

    for item in body.stores:
        d = item.model_dump()
        existing = None
        try:
            existing = store_service.get_store_by_id(d["id"])
        except Exception:
            pass

        if existing:
            patches[d["id"]] = {
                "latitude": d.get("latitude"),
                "longitude": d.get("longitude"),
                "geofence_radius_meters": d.get("geofence_radius_meters", 200),
                "coordinate_confidence": d.get("coordinate_confidence"),
            }
        else:
            new_stores.append(d)

    result = store_service.import_stores(patches, new_stores)
    return {"status": "ok", "result": result}
