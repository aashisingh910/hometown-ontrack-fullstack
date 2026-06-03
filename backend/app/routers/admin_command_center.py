from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.responses import ApiResponse
from app.services.admin_command_center_service import get_admin_command_center

router = APIRouter()


@router.get("/admin/command-center")
async def admin_command_center(admin=Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_command_center())


# Alias kept so the mobile app can call either path during migration
@router.get("/admin/mobile-dashboard")
async def admin_mobile_dashboard_alias(admin=Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_command_center())
