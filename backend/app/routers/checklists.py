from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.checklist import (
    ChecklistAssignPayload,
    ChecklistItemCreatePayload,
    ChecklistItemSubmitPayload,
    ChecklistItemUpdatePayload,
    ChecklistReviewPayload,
    ChecklistSubmitPayload,
    ChecklistTemplateCreatePayload,
    ChecklistTemplateUpdatePayload,
)
from app.services import checklist_service as svc

router = APIRouter()


# ── Admin: Template CRUD ───────────────────────────────────────────────────────

@router.post("/admin/checklists/templates", tags=["Checklists JSON"])
async def admin_create_template(
    payload: ChecklistTemplateCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:create")),
):
    return ApiResponse.ok(svc.create_template(admin, payload.model_dump()))


@router.get("/admin/checklists/templates", tags=["Checklists JSON"])
async def admin_list_templates(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:read")),
):
    return ApiResponse.ok(svc.list_templates_enriched())


@router.get("/admin/checklists/past-completions", tags=["Checklists JSON"])
async def admin_past_completions(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:read")),
):
    return ApiResponse.ok(svc.get_past_completions())


@router.get("/admin/checklists/compliance", tags=["Checklists JSON"])
async def admin_compliance_summary(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:read")),
):
    return ApiResponse.ok(svc.get_admin_compliance_summary())


@router.get("/admin/checklists/templates/{template_id}", tags=["Checklists JSON"])
async def admin_get_template(
    template_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:read")),
):
    return ApiResponse.ok(svc.get_template_detail(template_id))


@router.patch("/admin/checklists/templates/{template_id}", tags=["Checklists JSON"])
async def admin_update_template(
    template_id: str,
    payload: ChecklistTemplateUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:update")),
):
    return ApiResponse.ok(svc.update_template(template_id, payload.model_dump(exclude_unset=True), admin))


@router.post("/admin/checklists/templates/{template_id}/publish", tags=["Checklists JSON"])
async def admin_publish_template(
    template_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:update")),
):
    return ApiResponse.ok(svc.publish_template(template_id, admin))


@router.delete("/admin/checklists/templates/{template_id}", tags=["Checklists JSON"])
async def admin_delete_template(
    template_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:delete")),
):
    return ApiResponse.ok(svc.delete_template(template_id, admin))


# ── Admin: Template Items ──────────────────────────────────────────────────────

@router.post("/admin/checklists/templates/{template_id}/items", tags=["Checklists JSON"])
async def admin_create_item(
    template_id: str,
    payload: ChecklistItemCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:create")),
):
    return ApiResponse.ok(svc.create_template_item(template_id, payload.model_dump(), admin))


@router.patch("/admin/checklists/templates/{template_id}/items/{item_id}", tags=["Checklists JSON"])
async def admin_update_item(
    template_id: str,
    item_id: str,
    payload: ChecklistItemUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:update")),
):
    return ApiResponse.ok(svc.update_template_item(template_id, item_id, payload.model_dump(exclude_unset=True), admin))


@router.delete("/admin/checklists/templates/{template_id}/items/{item_id}", tags=["Checklists JSON"])
async def admin_delete_item(
    template_id: str,
    item_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("checklists:delete")),
):
    return ApiResponse.ok(svc.delete_template_item(template_id, item_id, admin))


# ── Manager: Templates & Assignments ──────────────────────────────────────────

@router.get("/manager/checklists/templates", tags=["Checklists JSON"])
async def manager_list_templates(
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("checklists:read")),
):
    return ApiResponse.ok(svc.get_manager_templates(manager))


@router.post("/manager/checklists/assign", tags=["Checklists JSON"])
async def manager_assign_checklist(
    payload: ChecklistAssignPayload,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("checklists:assign")),
):
    return ApiResponse.ok(svc.assign_checklist(manager, payload.model_dump()))


@router.get("/manager/checklists/compliance", tags=["Checklists JSON"])
async def manager_compliance_summary(
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("checklists:read")),
):
    return ApiResponse.ok(svc.get_manager_compliance_summary(manager))


@router.get("/manager/checklists/assignments", tags=["Checklists JSON"])
async def manager_list_assignments(
    status: Optional[str] = Query(None),
    assigned_date: Optional[str] = Query(None),
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("checklists:read")),
):
    return ApiResponse.ok(svc.get_manager_assignments(manager, status, assigned_date))


@router.get("/manager/checklists/assignments/{assignment_id}", tags=["Checklists JSON"])
async def manager_get_assignment(
    assignment_id: str,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("checklists:read")),
):
    detail = svc.get_assignment_detail(assignment_id)
    svc.ensure_manager_assignment_access(manager, detail["assignment"])
    return ApiResponse.ok(detail)


@router.post("/manager/checklists/assignments/{assignment_id}/review", tags=["Checklists JSON"])
async def manager_review_assignment(
    assignment_id: str,
    payload: ChecklistReviewPayload,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("checklists:review")),
):
    return ApiResponse.ok(svc.review_assignment(manager, assignment_id, payload.model_dump()))


# ── Staff: Checklists ──────────────────────────────────────────────────────────

@router.get("/staff/checklists/my", tags=["Checklists JSON"])
async def staff_list_assignments(
    status: Optional[str] = Query(None),
    assigned_date: Optional[str] = Query(None),
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(svc.get_staff_assignments(staff, status, assigned_date))


@router.get("/staff/checklists/{assignment_id}", tags=["Checklists JSON"])
async def staff_get_assignment(
    assignment_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    detail = svc.get_assignment_detail(assignment_id)
    svc.ensure_staff_assignment_access(staff, detail["assignment"])
    return ApiResponse.ok(detail)


@router.post("/staff/checklists/{assignment_id}/items/{item_id}/submit", tags=["Checklists JSON"])
async def staff_submit_item(
    assignment_id: str,
    item_id: str,
    payload: ChecklistItemSubmitPayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(svc.submit_assignment_item(staff, assignment_id, item_id, payload.model_dump()))


@router.post("/staff/checklists/{assignment_id}/submit", tags=["Checklists JSON"])
async def staff_submit_assignment(
    assignment_id: str,
    payload: ChecklistSubmitPayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(svc.submit_full_assignment(staff, assignment_id, payload.model_dump()))
