from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.responses import ApiResponse
from app.services.admin_mobile_dashboard_service import get_mobile_dashboard

router = APIRouter()


@router.get("/admin/mobile-dashboard")
async def admin_mobile_dashboard(admin=Depends(get_current_admin)):
    return ApiResponse.ok(get_mobile_dashboard())
