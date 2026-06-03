from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.permissions import require_permission
from app.schemas.store_management import (
    AssignStoreManagerPayload,
    StoreCreatePayload,
    StoreUpdatePayload,
    VerifyGeofencePayload,
)
from app.services.store_management_service import (
    assign_manager_to_store,
    create_admin_store,
    deactivate_admin_store,
    get_admin_store_detail,
    get_store_employees,
    get_store_managers,
    get_store_summary,
    list_admin_stores,
    update_admin_store,
    verify_store_geofence,
)

router = APIRouter()


@router.get("/admin/stores")
async def admin_list_stores(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:read")),
):
    return list_admin_stores()


@router.post("/admin/stores")
async def admin_create_store(
    payload: StoreCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:create")),
):
    return create_admin_store(payload.model_dump())


# ── Routes with {store_id} must come AFTER literal sub-paths ─────────────────
# The /import route is kept in admin_stores.py (registered before this router),
# so no conflict exists here.

@router.get("/admin/stores/{store_id}/summary")
async def admin_store_summary(
    store_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:read")),
):
    return get_store_summary(store_id)


@router.get("/admin/stores/{store_id}/employees")
async def admin_store_employees(
    store_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return get_store_employees(store_id)


@router.get("/admin/stores/{store_id}/managers")
async def admin_store_managers(
    store_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:read")),
):
    return get_store_managers(store_id)


@router.post("/admin/stores/{store_id}/verify-geofence")
async def admin_verify_geofence(
    store_id: str,
    payload: VerifyGeofencePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:update")),
):
    return verify_store_geofence(
        store_id=store_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        note=payload.verification_note,
    )


@router.post("/admin/stores/{store_id}/assign-manager")
async def admin_assign_store_manager(
    store_id: str,
    payload: AssignStoreManagerPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:update")),
):
    return assign_manager_to_store(store_id=store_id, manager_id=payload.manager_id)


@router.get("/admin/stores/{store_id}")
async def admin_get_store(
    store_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:read")),
):
    return get_admin_store_detail(store_id)


@router.put("/admin/stores/{store_id}")
async def admin_update_store(
    store_id: str,
    payload: StoreUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:update")),
):
    return update_admin_store(store_id, payload.model_dump(exclude_unset=True))


@router.delete("/admin/stores/{store_id}")
async def admin_deactivate_store(
    store_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:delete")),
):
    return deactivate_admin_store(store_id)
