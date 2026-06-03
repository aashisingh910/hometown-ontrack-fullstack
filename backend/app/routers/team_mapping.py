from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import (
    get_current_admin,
    get_current_staff,
)
from app.services.team_mapping_service import (
    get_admin_team_mapping_summary,
    get_staff_manager,
    get_staff_store,
    get_team_mapping_by_manager,
    get_team_mapping_by_store_code,
    validate_team_mapping,
)


router = APIRouter()


@router.get("/admin/team-mapping/summary")
async def admin_team_mapping_summary(admin=Depends(get_current_admin)):
    return get_admin_team_mapping_summary()


@router.get("/admin/team-mapping/validate")
async def admin_validate_team_mapping(admin=Depends(get_current_admin)):
    return validate_team_mapping()


@router.get("/admin/team-mapping/by-manager")
async def admin_team_mapping_by_manager(admin=Depends(get_current_admin)):
    return get_team_mapping_by_manager()


@router.get("/admin/team-mapping/by-store/{store_code}")
async def admin_team_mapping_by_store(
    store_code: str,
    admin=Depends(get_current_admin),
):
    return get_team_mapping_by_store_code(store_code)


@router.get("/staff/my-manager")
async def staff_my_manager(staff=Depends(get_current_staff)):
    return get_staff_manager(staff)


@router.get("/staff/my-store")
async def staff_my_store(staff=Depends(get_current_staff)):
    return get_staff_store(staff)
