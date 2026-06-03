from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.responses import ApiResponse
from app.services.role_course_service import (
    get_staff_role_courses,
    get_manager_team_courses,
    get_admin_coverage,
    get_admin_gaps,
    auto_assign_courses,
)

router = APIRouter()


@router.get("/staff/role-courses/my")
async def staff_my_courses(current_user: dict = Depends(get_current_staff)):
    return ApiResponse.ok(get_staff_role_courses(current_user))


@router.get("/manager/role-courses/team")
async def manager_team_courses(current_user: dict = Depends(get_current_manager)):
    return ApiResponse.ok(get_manager_team_courses(current_user))


@router.get("/admin/role-courses/coverage")
async def admin_coverage(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_coverage())


@router.get("/admin/role-courses/gaps")
async def admin_gaps(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_gaps())


@router.post("/admin/role-courses/auto-assign")
async def admin_auto_assign(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(auto_assign_courses(current_user))
