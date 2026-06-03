from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.permissions import require_permission
from app.schemas.manager_management import (
    AssignManagerStorePayload,
    ManagerCreatePayload,
    ManagerUpdatePayload,
    ResetManagerPasswordPayload,
)
from app.services.manager_management_service import (
    assign_manager_to_store,
    create_admin_manager,
    deactivate_admin_manager,
    get_admin_manager_detail,
    get_manager_actions,
    get_manager_store,
    get_manager_summary,
    get_manager_team,
    list_admin_managers,
    reset_manager_password,
    update_admin_manager,
)

router = APIRouter()


@router.get("/admin/managers")
async def admin_list_managers(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:read")),
):
    return list_admin_managers()


@router.post("/admin/managers")
async def admin_create_manager(
    payload: ManagerCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:create")),
):
    return create_admin_manager(payload.model_dump())


# Sub-path routes before {manager_id} to avoid ambiguity
# (the /import route stays in the old router, registered after this one)

@router.get("/admin/managers/{manager_id}/summary")
async def admin_manager_summary(
    manager_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:read")),
):
    return get_manager_summary(manager_id)


@router.get("/admin/managers/{manager_id}/team")
async def admin_manager_team(
    manager_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return get_manager_team(manager_id)


@router.get("/admin/managers/{manager_id}/store")
async def admin_manager_store(
    manager_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("stores:read")),
):
    return get_manager_store(manager_id)


@router.get("/admin/managers/{manager_id}/actions")
async def admin_manager_actions(
    manager_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:read")),
):
    return get_manager_actions(manager_id)


@router.post("/admin/managers/{manager_id}/assign-store")
async def admin_assign_manager_store(
    manager_id: str,
    payload: AssignManagerStorePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:update")),
):
    return assign_manager_to_store(manager_id=manager_id, store_id=payload.store_id)


@router.post("/admin/managers/{manager_id}/reset-password")
async def admin_reset_manager_password(
    manager_id: str,
    payload: ResetManagerPasswordPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:update")),
):
    return reset_manager_password(manager_id=manager_id, new_password=payload.new_password)


@router.get("/admin/managers/{manager_id}")
async def admin_get_manager(
    manager_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:read")),
):
    return get_admin_manager_detail(manager_id)


@router.put("/admin/managers/{manager_id}")
async def admin_update_manager(
    manager_id: str,
    payload: ManagerUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:update")),
):
    return update_admin_manager(manager_id, payload.model_dump(exclude_unset=True))


@router.delete("/admin/managers/{manager_id}")
async def admin_deactivate_manager(
    manager_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("managers:delete")),
):
    return deactivate_admin_manager(manager_id)
