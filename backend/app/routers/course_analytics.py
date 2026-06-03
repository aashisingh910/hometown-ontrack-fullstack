from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.services.course_analytics_service import (
    get_admin_course_leaderboard,
    get_admin_ranking_summary,
    get_admin_role_wise_performance,
    get_admin_store_wise_performance,
    get_course_analytics,
    get_manager_course_leaderboard,
    get_manager_pass_fail_rate,
    get_manager_ranking_summary,
    get_pass_fail_rate,
    get_staff_course_leaderboard,
    get_staff_my_ranking,
    get_staff_performance_summary,
)

router = APIRouter()

# Using /course-analytics/ prefix to avoid conflicts with /courses/{course_id} dynamic routes


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/course-analytics/leaderboard", tags=["Course Analytics"])
async def staff_course_leaderboard(
    course_id: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_course_leaderboard(staff=staff, course_id=course_id)


@router.get("/staff/course-analytics/my-ranking", tags=["Course Analytics"])
async def staff_my_ranking(
    course_id: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_my_ranking(staff=staff, course_id=course_id)


@router.get("/staff/course-analytics/my-performance-summary", tags=["Course Analytics"])
async def staff_performance_summary(staff=Depends(get_current_staff)):
    return get_staff_performance_summary(staff)


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/course-analytics/leaderboard", tags=["Course Analytics"])
async def manager_course_leaderboard(
    course_id: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_course_leaderboard(manager=manager, course_id=course_id)


@router.get("/manager/course-analytics/pass-fail-rate", tags=["Course Analytics"])
async def manager_pass_fail_rate(
    course_id: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_pass_fail_rate(manager=manager, course_id=course_id)


@router.get("/manager/course-analytics/ranking-summary", tags=["Course Analytics"])
async def manager_ranking_summary(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_ranking_summary(manager)


@router.get("/manager/course-analytics/course/{course_id}", tags=["Course Analytics"])
async def manager_course_analytics(
    course_id: str,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_course_analytics(course_id=course_id, store_code=manager.get("store_code"))


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/course-analytics/leaderboard", tags=["Course Analytics"])
async def admin_course_leaderboard(
    course_id: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    role_key: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_course_leaderboard(
        course_id=course_id, store_code=store_code,
        role_key=role_key, department=department,
    )


@router.get("/admin/course-analytics/pass-fail-rate", tags=["Course Analytics"])
async def admin_pass_fail_rate(
    course_id: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    role_key: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_pass_fail_rate(
        course_id=course_id, store_code=store_code,
        role_key=role_key, department=department,
    )


@router.get("/admin/course-analytics/ranking-summary", tags=["Course Analytics"])
async def admin_ranking_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_ranking_summary()


@router.get("/admin/course-analytics/course/{course_id}", tags=["Course Analytics"])
async def admin_course_analytics(
    course_id: str,
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_course_analytics(course_id=course_id, store_code=store_code)


@router.get("/admin/course-analytics/store-wise-performance", tags=["Course Analytics"])
async def admin_store_wise_performance(
    course_id: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_store_wise_performance(course_id)


@router.get("/admin/course-analytics/role-wise-performance", tags=["Course Analytics"])
async def admin_role_wise_performance(
    course_id: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_role_wise_performance(course_id)
