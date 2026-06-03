from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.festival import (
    FestivalAssignReadinessPayload,
    FestivalCreatePayload,
    FestivalReadinessTemplatePayload,
    FestivalTaskCompletePayload,
    FestivalTaskUpdatePayload,
    FestivalUpdatePayload,
)
from app.services.festival_service import (
    assign_festival_readiness,
    create_festival,
    create_readiness_template,
    delete_festival,
    get_readiness_tasks_for_manager,
    get_readiness_tasks_for_staff,
    get_readiness_templates,
    list_festivals,
    list_upcoming_festivals,
    manager_update_readiness_task,
    readiness_summary,
    seed_indian_festivals_2026,
    staff_complete_readiness_task,
    update_festival,
)

router = APIRouter()


# ── Admin ─────────────────────────────────────────────────────────────────────
# NOTE: Static paths must come before /{festival_id} to avoid route conflicts

@router.post("/admin/festivals/seed-2026", tags=["Indian Festival Readiness"])
def admin_seed_festivals(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:create")),
):
    return ApiResponse.ok(seed_indian_festivals_2026(admin), "2026 festivals seeded")


@router.get("/admin/festivals/upcoming", tags=["Indian Festival Readiness"])
def admin_upcoming(
    days: int = Query(60),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:read")),
):
    return ApiResponse.ok(list_upcoming_festivals(days))


@router.get("/admin/festivals/readiness-summary", tags=["Indian Festival Readiness"])
def admin_readiness_summary(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:read")),
):
    return ApiResponse.ok(readiness_summary())


@router.get("/admin/festivals", tags=["Indian Festival Readiness"])
def admin_list_festivals(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:read")),
):
    return ApiResponse.ok(list_festivals())


@router.post("/admin/festivals", tags=["Indian Festival Readiness"])
def admin_create_festival(
    payload: FestivalCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:create")),
):
    return ApiResponse.ok(create_festival(admin, payload.model_dump()), "Festival created")


@router.put("/admin/festivals/{festival_id}", tags=["Indian Festival Readiness"])
def admin_update_festival(
    festival_id: str,
    payload: FestivalUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:update")),
):
    return ApiResponse.ok(update_festival(festival_id, payload.model_dump(exclude_unset=True)))


@router.delete("/admin/festivals/{festival_id}", tags=["Indian Festival Readiness"])
def admin_delete_festival(
    festival_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:update")),
):
    return ApiResponse.ok(delete_festival(festival_id), "Festival deactivated")


@router.post("/admin/festivals/{festival_id}/readiness-template", tags=["Indian Festival Readiness"])
def admin_create_template(
    festival_id: str,
    payload: FestivalReadinessTemplatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:update")),
):
    return ApiResponse.ok(create_readiness_template(festival_id, payload.model_dump()), "Template created")


@router.get("/admin/festivals/{festival_id}/readiness", tags=["Indian Festival Readiness"])
def admin_festival_readiness(
    festival_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:read")),
):
    return ApiResponse.ok(get_readiness_templates(festival_id))


@router.post("/admin/festivals/{festival_id}/assign-readiness", tags=["Indian Festival Readiness"])
def admin_assign_readiness(
    festival_id: str,
    payload: FestivalAssignReadinessPayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("festivals:update")),
):
    return ApiResponse.ok(assign_festival_readiness(festival_id, payload.model_dump(), admin), "Readiness tasks assigned")


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/festivals/upcoming", tags=["Indian Festival Readiness"])
def manager_upcoming(
    days: int = Query(60),
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("festivals:read")),
):
    return ApiResponse.ok(list_upcoming_festivals(days))


@router.get("/manager/festivals/readiness-summary", tags=["Indian Festival Readiness"])
def manager_readiness_summary(
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("festivals:read")),
):
    return ApiResponse.ok(readiness_summary(store_code=manager.get("store_code")))


@router.get("/manager/festivals/readiness", tags=["Indian Festival Readiness"])
def manager_readiness(
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("festivals:read")),
):
    return ApiResponse.ok(get_readiness_tasks_for_manager(manager))


@router.post("/manager/festivals/readiness/{task_id}/update", tags=["Indian Festival Readiness"])
def manager_update_task(
    task_id: str,
    payload: FestivalTaskUpdatePayload,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("festivals:update")),
):
    return ApiResponse.ok(manager_update_readiness_task(manager, task_id, payload.model_dump()))


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/festivals/upcoming", tags=["Indian Festival Readiness"])
def staff_upcoming(
    days: int = Query(60),
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(list_upcoming_festivals(days))


@router.get("/staff/festivals/tasks", tags=["Indian Festival Readiness"])
def staff_tasks(
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(get_readiness_tasks_for_staff(staff))


@router.post("/staff/festivals/tasks/{task_id}/complete", tags=["Indian Festival Readiness"])
def staff_complete_task(
    task_id: str,
    payload: FestivalTaskCompletePayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(staff_complete_readiness_task(staff, task_id, payload.model_dump()))
