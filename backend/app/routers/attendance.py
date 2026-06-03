from fastapi import APIRouter, Depends, Query

from app.core.current_user import (
    get_current_admin,
    get_current_manager,
    get_current_staff,
)
from app.core.permissions import require_permission
from app.schemas.attendance import (
    AttendanceCheckInPayload,
    AttendanceCheckOutPayload,
    LocationPayload,
)
from app.services.attendance_service import (
    check_in_staff,
    check_out_staff,
    get_admin_attendance_all,
    get_admin_attendance_monthly,
    get_admin_attendance_today,
    get_manager_attendance_today,
    get_manager_employee_attendance,
    get_manager_employee_day_summary,
    get_manager_monthly_attendance,
    get_my_attendance,
    get_my_monthly_attendance,
    get_staff_day_summary,
    location_ping_staff,
)

router = APIRouter()


@router.post("/staff/attendance/location-ping")
async def staff_location_ping(
    payload: LocationPayload,
    staff=Depends(get_current_staff),
):
    return location_ping_staff(
        staff=staff,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy=payload.accuracy,
    )


@router.post("/staff/attendance/check-in")
async def staff_check_in(
    payload: AttendanceCheckInPayload,
    staff=Depends(get_current_staff),
):
    return check_in_staff(
        staff=staff,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy=payload.accuracy,
        remarks=payload.remarks,
    )


@router.post("/staff/attendance/check-out")
async def staff_check_out(
    payload: AttendanceCheckOutPayload,
    staff=Depends(get_current_staff),
):
    return check_out_staff(
        staff=staff,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy=payload.accuracy,
        remarks=payload.remarks,
        auto_checkout=False,
    )


@router.get("/staff/attendance/my")
async def staff_my_attendance(staff=Depends(get_current_staff)):
    return get_my_attendance(staff)


@router.get("/staff/attendance/my/day-summary")
async def staff_day_summary(
    attendance_date: str = Query(...),
    staff=Depends(get_current_staff),
):
    return get_staff_day_summary(staff=staff, attendance_date=attendance_date)


@router.get("/staff/attendance/my/monthly")
async def staff_my_monthly_attendance(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    staff=Depends(get_current_staff),
):
    return get_my_monthly_attendance(staff=staff, year=year, month=month)


@router.get("/manager/attendance/today")
async def manager_attendance_today(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_attendance_today(manager)


@router.get("/manager/attendance/monthly")
async def manager_attendance_monthly(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_monthly_attendance(manager=manager, year=year, month=month)


@router.get("/manager/attendance/employee/{staff_id}/day-summary")
async def manager_employee_day_summary(
    staff_id: str,
    attendance_date: str = Query(...),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_employee_day_summary(
        manager=manager, staff_id=staff_id, attendance_date=attendance_date
    )


@router.get("/manager/attendance/employee/{staff_id}")
async def manager_employee_attendance(
    staff_id: str,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_employee_attendance(manager=manager, staff_id=staff_id)


@router.get("/admin/attendance")
async def admin_attendance_all(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_attendance_all()


@router.get("/admin/attendance/today")
async def admin_attendance_today(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_attendance_today()


@router.get("/admin/attendance/monthly")
async def admin_attendance_monthly(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_attendance_monthly(year=year, month=month)
