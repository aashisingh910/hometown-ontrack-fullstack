from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.role_assignment import (
    AssignmentAssignPayload,
    AssignmentReviewPayload,
    AssignmentSubmitPayload,
    AssignmentTemplateCreatePayload,
    AssignmentTemplateUpdatePayload,
)
from app.services.role_assignment_service import (
    assign_to_staff,
    create_template,
    delete_template,
    get_admin_analytics,
    get_admin_submissions,
    get_assignment_detail_for_manager,
    get_assignment_detail_for_staff,
    get_manager_analytics,
    get_manager_assigned,
    get_manager_templates,
    get_staff_assignments,
    get_template_detail,
    list_admin_templates,
    publish_template,
    review_assignment,
    submit_assignment,
    update_template,
)

router = APIRouter()


# ── Admin: Template CRUD ───────────────────────────────────────────────────────

@router.post("/admin/assignments/templates", tags=["Role-based Assignments"])
async def admin_create_assignment_template(
    payload: AssignmentTemplateCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:create")),
):
    return ApiResponse.ok(create_template(admin, payload.model_dump()))


@router.get("/admin/assignments/templates", tags=["Role-based Assignments"])
async def admin_list_assignment_templates(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(list_admin_templates())


@router.get("/admin/assignments/analytics", tags=["Role-based Assignments"])
async def admin_assignment_analytics(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(get_admin_analytics())


@router.get("/admin/assignments/submissions", tags=["Role-based Assignments"])
async def admin_assignment_submissions(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(get_admin_submissions())


@router.get("/admin/assignments/templates/{template_id}", tags=["Role-based Assignments"])
async def admin_assignment_template_detail(
    template_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(get_template_detail(template_id))


@router.put("/admin/assignments/templates/{template_id}", tags=["Role-based Assignments"])
async def admin_update_assignment_template(
    template_id: str,
    payload: AssignmentTemplateUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:update")),
):
    return ApiResponse.ok(update_template(template_id, payload.model_dump(exclude_unset=True), admin))


@router.post("/admin/assignments/templates/{template_id}/publish", tags=["Role-based Assignments"])
async def admin_publish_assignment_template(
    template_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:update")),
):
    return ApiResponse.ok(publish_template(template_id, admin))


@router.delete("/admin/assignments/templates/{template_id}", tags=["Role-based Assignments"])
async def admin_delete_assignment_template(
    template_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("assignments:delete")),
):
    return ApiResponse.ok(delete_template(template_id, admin))


# ── Manager ────────────────────────────────────────────────────────────────────

@router.get("/manager/assignments/templates", tags=["Role-based Assignments"])
async def manager_assignment_templates(
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(get_manager_templates(manager))


@router.post("/manager/assignments/assign", tags=["Role-based Assignments"])
async def manager_assign_assignment(
    payload: AssignmentAssignPayload,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("assignments:assign")),
):
    return ApiResponse.ok(assign_to_staff(manager, payload.model_dump()))


@router.get("/manager/assignments/analytics", tags=["Role-based Assignments"])
async def manager_assignment_analytics(
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(get_manager_analytics(manager))


@router.get("/manager/assignments/assigned", tags=["Role-based Assignments"])
async def manager_assigned_list(
    status: Optional[str] = Query(None),
    assigned_date: Optional[str] = Query(None),
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(get_manager_assigned(manager, status, assigned_date))


@router.get("/manager/assignments/assigned/{assignment_id}", tags=["Role-based Assignments"])
async def manager_assignment_detail(
    assignment_id: str,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("assignments:read")),
):
    return ApiResponse.ok(get_assignment_detail_for_manager(manager, assignment_id))


@router.post("/manager/assignments/assigned/{assignment_id}/review", tags=["Role-based Assignments"])
async def manager_review_assignment(
    assignment_id: str,
    payload: AssignmentReviewPayload,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("assignments:review")),
):
    return ApiResponse.ok(review_assignment(manager, assignment_id, payload.model_dump()))


# ── Staff ──────────────────────────────────────────────────────────────────────

@router.get("/staff/assignments/my", tags=["Role-based Assignments"])
async def staff_my_assignments(
    status: Optional[str] = Query(None),
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(get_staff_assignments(staff, status))


@router.get("/staff/assignments/my/{assignment_id}", tags=["Role-based Assignments"])
async def staff_my_assignment_detail(
    assignment_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(get_assignment_detail_for_staff(staff, assignment_id))


@router.post("/staff/assignments/my/{assignment_id}/submit", tags=["Role-based Assignments"])
async def staff_submit_assignment(
    assignment_id: str,
    payload: AssignmentSubmitPayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(submit_assignment(staff, assignment_id, payload.model_dump()))
