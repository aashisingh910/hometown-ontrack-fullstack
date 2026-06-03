from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.schemas.weekly_off import WeeklyOffApprovalPayload, WeeklyOffChangeRequestCreatePayload
from app.services.weekly_off_service import (
    approve_weekly_off_change_request,
    create_weekly_off_change_request,
    get_admin_monthly_weekly_offs,
    get_admin_store_summary,
    get_admin_today_weekly_offs,
    get_admin_weekly_off_change_requests,
    get_manager_manpower_risk,
    get_manager_monthly_weekly_offs,
    get_manager_today_weekly_offs,
    get_manager_upcoming_weekly_offs,
    get_manager_weekly_off_change_requests,
    get_staff_monthly_weekly_offs,
    get_staff_today_weekly_off,
    get_staff_weekly_offs,
    reject_weekly_off_change_request,
)

router = APIRouter()


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/weekly-offs/my")
async def staff_my_weekly_offs(staff=Depends(get_current_staff)):
    return get_staff_weekly_offs(staff)


@router.get("/staff/weekly-offs/my/today")
async def staff_my_weekly_off_today(staff=Depends(get_current_staff)):
    return get_staff_today_weekly_off(staff)


@router.get("/staff/weekly-offs/my/monthly")
async def staff_my_monthly_weekly_offs(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    staff=Depends(get_current_staff),
):
    return get_staff_monthly_weekly_offs(staff=staff, year=year, month=month)


@router.post("/staff/weekly-offs/change-request")
async def staff_weekly_off_change_request(
    payload: WeeklyOffChangeRequestCreatePayload,
    staff=Depends(get_current_staff),
):
    return create_weekly_off_change_request(staff=staff, payload=payload.model_dump(exclude_unset=True))


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/weekly-offs/today")
async def manager_weekly_offs_today(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_today_weekly_offs(manager)


@router.get("/manager/weekly-offs/upcoming")
async def manager_weekly_offs_upcoming(
    days: int = Query(7, ge=1, le=31),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_upcoming_weekly_offs(manager=manager, days=days)


@router.get("/manager/weekly-offs/monthly")
async def manager_weekly_offs_monthly(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_monthly_weekly_offs(manager=manager, year=year, month=month)


@router.get("/manager/weekly-offs/manpower-risk")
async def manager_weekly_offs_manpower_risk(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_manpower_risk(manager=manager, year=year, month=month)


@router.get("/manager/weekly-offs/change-requests")
async def manager_weekly_off_change_requests(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:approve")),
):
    return get_manager_weekly_off_change_requests(manager)


@router.post("/manager/weekly-offs/change-requests/{request_id}/approve")
async def manager_approve_weekly_off_change(
    request_id: str,
    payload: WeeklyOffApprovalPayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:approve")),
):
    return approve_weekly_off_change_request(manager=manager, request_id=request_id, remarks=payload.manager_remarks)


@router.post("/manager/weekly-offs/change-requests/{request_id}/reject")
async def manager_reject_weekly_off_change(
    request_id: str,
    payload: WeeklyOffApprovalPayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:approve")),
):
    return reject_weekly_off_change_request(manager=manager, request_id=request_id, remarks=payload.manager_remarks)


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/weekly-offs/today")
async def admin_weekly_offs_today(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_today_weekly_offs()


@router.get("/admin/weekly-offs/monthly")
async def admin_weekly_offs_monthly(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_monthly_weekly_offs(year=year, month=month)


@router.get("/admin/weekly-offs/store-summary")
async def admin_weekly_offs_store_summary(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_store_summary(year=year, month=month)


@router.get("/admin/weekly-offs/change-requests")
async def admin_weekly_off_change_requests(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_weekly_off_change_requests()
