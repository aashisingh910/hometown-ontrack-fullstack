"""
Admin Data API — Teams, Attendance, Targets, Incentives, Courses,
Checklists and Reports with real employee + store joins.

Routes:
  GET /admin/stores/enriched
  GET /admin/managers/enriched
  GET /admin/employees/enriched
  GET /admin/teams/enriched
  GET /admin/attendance/joined
  GET /admin/targets/joined
  GET /admin/incentives/joined
  GET /admin/courses/joined
  GET /admin/checklists/joined
  GET /admin/reports/generate/{report_type}
  GET /admin/reports/types
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin
from app.core.responses import ApiResponse
from app.services.admin_teams_data_service import (
    get_admin_stores,
    get_admin_managers,
    get_admin_employees,
    get_admin_teams,
)
from app.services.admin_join_service import (
    get_attendance_joined,
    get_targets_joined,
    get_incentives_joined,
    get_courses_joined,
    get_checklists_joined,
    generate_report,
)

router = APIRouter()

REPORT_TYPES = [
    {"id": "employee_master",    "label": "Employee Master Report",      "category": "HR"},
    {"id": "store_manpower",     "label": "Store Manpower Report",       "category": "Operations"},
    {"id": "manager_mapping",    "label": "Manager Mapping Report",      "category": "HR"},
    {"id": "role_classification","label": "Role Classification Report",  "category": "HR"},
    {"id": "missing_data",       "label": "Missing Data Report",         "category": "Data Quality"},
    {"id": "geo_missing",        "label": "Geo Location Missing Report", "category": "Data Quality"},
]


# ── Teams / Stores / Managers / Employees ─────────────────────────────────────

@router.get("/admin/stores/enriched")
async def admin_stores_enriched(
    zone:   str | None = Query(None, description="Filter by zone: EAST/WEST/NORTH/etc."),
    status: str | None = Query(None),
    admin=Depends(get_current_admin),
):
    data = get_admin_stores(zone=zone, status=status)
    return ApiResponse.ok(data=data, message=f"{len(data)} stores")


@router.get("/admin/managers/enriched")
async def admin_managers_enriched(
    site_code: str | None = Query(None),
    role:      str | None = Query(None),
    admin=Depends(get_current_admin),
):
    data = get_admin_managers(site_code=site_code, role=role)
    return ApiResponse.ok(data=data, message=f"{len(data)} managers")


@router.get("/admin/employees/enriched")
async def admin_employees_enriched(
    site_code:  str | None = Query(None),
    department: str | None = Query(None),
    role:       str | None = Query(None),
    search:     str | None = Query(None),
    page:       int        = Query(1, ge=1),
    limit:      int        = Query(50, le=200),
    admin=Depends(get_current_admin),
):
    data = get_admin_employees(
        site_code=site_code, department=department, role=role,
        search=search, page=page, limit=limit,
    )
    return ApiResponse.ok(data=data)


@router.get("/admin/teams/enriched")
async def admin_teams_enriched(
    zone:      str | None = Query(None),
    site_code: str | None = Query(None),
    admin=Depends(get_current_admin),
):
    data = get_admin_teams(zone=zone, site_code=site_code)
    return ApiResponse.ok(data=data, message=f"{len(data)} stores")


# ── Attendance ────────────────────────────────────────────────────────────────

@router.get("/admin/attendance/joined")
async def admin_attendance_joined(
    period:     str | None = Query(None, description="YYYY-MM, defaults to current month"),
    site_code:  str | None = Query(None),
    department: str | None = Query(None),
    page:       int        = Query(1, ge=1),
    limit:      int        = Query(50, le=200),
    admin=Depends(get_current_admin),
):
    data = get_attendance_joined(
        period=period, site_code=site_code,
        department=department, page=page, limit=limit,
    )
    return ApiResponse.ok(data=data)


# ── Targets ───────────────────────────────────────────────────────────────────

@router.get("/admin/targets/joined")
async def admin_targets_joined(
    period_id:  str        = Query("2026-05"),
    site_code:  str | None = Query(None),
    department: str | None = Query(None),
    role:       str | None = Query(None),
    level:      str        = Query("employee", description="'store' or 'employee'"),
    page:       int        = Query(1, ge=1),
    limit:      int        = Query(50, le=200),
    admin=Depends(get_current_admin),
):
    data = get_targets_joined(
        period_id=period_id, site_code=site_code, department=department,
        role=role, level=level, page=page, limit=limit,
    )
    return ApiResponse.ok(data=data)


# ── Incentives ────────────────────────────────────────────────────────────────

@router.get("/admin/incentives/joined")
async def admin_incentives_joined(
    period_id: str        = Query("2026-05"),
    site_code: str | None = Query(None),
    status:    str | None = Query(None, description="pending | approved | paid"),
    page:      int        = Query(1, ge=1),
    limit:     int        = Query(50, le=200),
    admin=Depends(get_current_admin),
):
    data = get_incentives_joined(
        period_id=period_id, site_code=site_code, status=status,
        page=page, limit=limit,
    )
    return ApiResponse.ok(data=data)


# ── Courses ───────────────────────────────────────────────────────────────────

@router.get("/admin/courses/joined")
async def admin_courses_joined(
    site_code: str | None = Query(None),
    course_id: str | None = Query(None),
    status:    str | None = Query(None, description="not_started | in_progress | completed"),
    page:      int        = Query(1, ge=1),
    limit:     int        = Query(50, le=200),
    admin=Depends(get_current_admin),
):
    data = get_courses_joined(
        site_code=site_code, course_id=course_id,
        status=status, page=page, limit=limit,
    )
    return ApiResponse.ok(data=data)


# ── Checklists ────────────────────────────────────────────────────────────────

@router.get("/admin/checklists/joined")
async def admin_checklists_joined(
    site_code:   str | None = Query(None),
    template_id: str | None = Query(None),
    page:        int        = Query(1, ge=1),
    limit:       int        = Query(50, le=200),
    admin=Depends(get_current_admin),
):
    data = get_checklists_joined(
        site_code=site_code, template_id=template_id,
        page=page, limit=limit,
    )
    return ApiResponse.ok(data=data)


# ── Reports ───────────────────────────────────────────────────────────────────

@router.get("/admin/reports/types")
async def admin_report_types(admin=Depends(get_current_admin)):
    return ApiResponse.ok(data=REPORT_TYPES)


@router.get("/admin/reports/generate/{report_type}")
async def admin_generate_report(
    report_type: str,
    admin=Depends(get_current_admin),
):
    data = generate_report(report_type)
    return ApiResponse.ok(data=data)
