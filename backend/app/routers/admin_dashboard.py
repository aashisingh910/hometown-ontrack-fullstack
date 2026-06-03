from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.permissions import require_permission
from app.services.admin_dashboard_service import (
    get_dashboard_data,
    get_ontrack_kpis,
    get_ontrack_attendance_trend,
    get_ontrack_dept_performance,
    get_ontrack_store_performance,
    get_ontrack_sales_trend,
    get_ontrack_leads_trend,
    get_ontrack_zone_mix,
    get_ontrack_store_health,
)

router = APIRouter()


@router.get("/admin/dashboard")
async def admin_dashboard(
    admin=Depends(get_current_admin),
    _perm=Depends(require_permission("dashboard:read")),
):
    return get_dashboard_data()


@router.get("/admin/dashboard/summary")
async def admin_dashboard_summary(
    admin=Depends(get_current_admin),
    _perm=Depends(require_permission("dashboard:read")),
):
    data = get_dashboard_data()
    return {"summary_cards": data["summary_cards"], "alerts": data["alerts"]}


@router.get("/admin/dashboard/attendance")
async def admin_dashboard_attendance(
    admin=Depends(get_current_admin),
    _perm=Depends(require_permission("attendance:read")),
):
    data = get_dashboard_data()
    return {
        "attendance_summary": data["attendance_summary"],
        "charts": {"attendance_cards": data["charts"]["attendance_cards"]},
    }


@router.get("/admin/dashboard/targets")
async def admin_dashboard_targets(
    admin=Depends(get_current_admin),
    _perm=Depends(require_permission("targets:read")),
):
    data = get_dashboard_data()
    return {
        "target_summary": data["target_summary"],
        "store_performance": data["store_performance"],
        "department_performance": data["department_performance"],
        "charts": {
            "store_target_bar": data["charts"]["store_target_bar"],
            "department_donut": data["charts"]["department_donut"],
            "top_stores": data["charts"]["top_stores"],
            "bottom_stores": data["charts"]["bottom_stores"],
        },
    }


@router.get("/admin/dashboard/lms")
async def admin_dashboard_lms(
    admin=Depends(get_current_admin),
    _perm=Depends(require_permission("courses:read")),
):
    data = get_dashboard_data()
    return {"lms_summary": data["lms_summary"], "certificate_summary": data["certificate_summary"]}


@router.get("/admin/dashboard/incentives")
async def admin_dashboard_incentives(
    admin=Depends(get_current_admin),
    _perm=Depends(require_permission("incentives:read")),
):
    data = get_dashboard_data()
    return {"incentive_summary": data["incentive_summary"]}


@router.get("/admin/dashboard/kpis")
async def admin_dashboard_kpis(admin=Depends(get_current_admin)):
    return get_ontrack_kpis()


@router.get("/admin/dashboard/attendance-trend")
async def admin_dashboard_attendance_trend(admin=Depends(get_current_admin)):
    return get_ontrack_attendance_trend()


@router.get("/admin/dashboard/dept-performance")
async def admin_dashboard_dept_performance(admin=Depends(get_current_admin)):
    return get_ontrack_dept_performance()


@router.get("/admin/dashboard/store-performance")
async def admin_dashboard_store_performance(admin=Depends(get_current_admin)):
    return get_ontrack_store_performance()


@router.get("/admin/dashboard/sales-trend")
async def admin_dashboard_sales_trend(admin=Depends(get_current_admin)):
    return get_ontrack_sales_trend()


@router.get("/admin/dashboard/leads-trend")
async def admin_dashboard_leads_trend(admin=Depends(get_current_admin)):
    return get_ontrack_leads_trend()


@router.get("/admin/dashboard/zone-mix")
async def admin_dashboard_zone_mix(admin=Depends(get_current_admin)):
    return get_ontrack_zone_mix()


@router.get("/admin/dashboard/region-performance")
async def admin_dashboard_region_performance(admin=Depends(get_current_admin)):
    return get_ontrack_zone_mix()


@router.get("/admin/dashboard/store-health")
async def admin_dashboard_store_health(admin=Depends(get_current_admin)):
    return get_ontrack_store_health()


@router.get("/admin/dashboard/health")
async def admin_dashboard_health(admin=Depends(get_current_admin)):
    data = get_dashboard_data()
    checks = {
        "has_stores": len(data["store_performance"]) > 0,
        "has_managers": len(data["manager_summary"]) > 0,
        "has_employees": data["employee_summary"]["total_employees"] > 0,
        "employees_mapped": data["employee_summary"]["unmapped_employees"] == 0,
        "has_targets": data["target_summary"]["target_records"] > 0,
        "has_weekly_offs": data["attendance_summary"]["weekly_off"] >= 0,
    }
    return {
        "status": "healthy" if all(checks.values()) else "needs_attention",
        "checks": checks,
    }
