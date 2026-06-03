from fastapi import APIRouter, Depends, Query

from app.core.current_user import (
    get_current_admin,
    get_current_manager,
    get_current_staff,
)
from app.core.permissions import require_permission
from app.services.attendance_analytics_service import (
    get_admin_attendance_summary,
    get_manager_attendance_summary,
    get_manager_employee_attendance_graph,
    get_staff_attendance_month_wise,
    get_staff_attendance_summary,
)

router = APIRouter()


@router.get("/staff/attendance/summary")
async def staff_attendance_summary(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    staff=Depends(get_current_staff),
):
    return get_staff_attendance_summary(staff=staff, year=year, month=month)


@router.get("/staff/attendance/graph")
async def staff_attendance_graph(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    staff=Depends(get_current_staff),
):
    return get_staff_attendance_summary(staff=staff, year=year, month=month)


@router.get("/staff/attendance/month-wise")
async def staff_attendance_month_wise(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    staff=Depends(get_current_staff),
):
    return get_staff_attendance_month_wise(staff=staff, year=year, month=month)


@router.get("/manager/attendance/summary")
async def manager_attendance_summary(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_attendance_summary(manager=manager, year=year, month=month)


@router.get("/manager/attendance/graph")
async def manager_attendance_graph(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_attendance_summary(manager=manager, year=year, month=month)


@router.get("/manager/attendance/month-wise")
async def manager_attendance_month_wise(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_attendance_summary(manager=manager, year=year, month=month)


@router.get("/manager/attendance/employee/{staff_id}/graph")
async def manager_employee_attendance_graph(
    staff_id: str,
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_employee_attendance_graph(
        manager=manager, staff_id=staff_id, year=year, month=month
    )


@router.get("/admin/attendance/summary")
async def admin_attendance_summary(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_attendance_summary(year=year, month=month)


@router.get("/admin/attendance/graph")
async def admin_attendance_graph(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_attendance_summary(year=year, month=month)


@router.get("/admin/attendance/month-wise")
async def admin_attendance_month_wise(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_attendance_summary(year=year, month=month)
