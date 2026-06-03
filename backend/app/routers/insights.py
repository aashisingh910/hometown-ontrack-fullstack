from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.services import insight_service

router = APIRouter()


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/insights/overview", tags=["Insights Engine"])
def admin_overview(
    period_key: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_admin_overview(period_key))


@router.get("/admin/insights/risks", tags=["Insights Engine"])
def admin_risks(
    period_key: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_admin_risks(period_key))


@router.get("/admin/insights/opportunities", tags=["Insights Engine"])
def admin_opportunities(
    period_key: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_admin_opportunities(period_key))


@router.get("/admin/insights/module-health", tags=["Insights Engine"])
def admin_module_health(
    period_key: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_admin_module_health(period_key))


@router.get("/admin/insights/leaderboard", tags=["Insights Engine"])
def admin_leaderboard(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_admin_leaderboard(period_key, store_code))


@router.get("/admin/insights/store/{store_code}", tags=["Insights Engine"])
def admin_store_insight(
    store_code: str,
    period_key: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_admin_store_insight(store_code, period_key))


@router.get("/admin/insights/staff/{employee_code}", tags=["Insights Engine"])
def admin_staff_insight(
    employee_code: str,
    period_key: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("insights:read")),
):
    emp = next((e for e in insight_service._employees() if e.get("employee_code") == employee_code), None)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return ApiResponse.ok(insight_service.get_staff_insights(emp, period_key))


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/insights/overview", tags=["Insights Engine"])
def manager_overview(
    period_key: Optional[str] = Query(None),
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_manager_overview(manager, period_key))


@router.get("/manager/insights/risks", tags=["Insights Engine"])
def manager_risks(
    period_key: Optional[str] = Query(None),
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("insights:read")),
):
    return ApiResponse.ok(insight_service.get_manager_risks(manager, period_key))


@router.get("/manager/insights/staff/{employee_code}", tags=["Insights Engine"])
def manager_staff_insight(
    employee_code: str,
    period_key: Optional[str] = Query(None),
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("insights:read")),
):
    try:
        return ApiResponse.ok(insight_service.get_manager_staff_insight(manager, employee_code, period_key))
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/insights/my", tags=["Insights Engine"])
def staff_my_insights(
    period_key: Optional[str] = Query(None),
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(insight_service.get_staff_insights(staff, period_key))


@router.get("/staff/insights/recommendations", tags=["Insights Engine"])
def staff_recommendations(
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(insight_service.get_staff_recommendations(staff))
