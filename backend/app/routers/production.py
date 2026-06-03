from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_user
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.production import (
    DeploymentChecklistItemUpdatePayload,
    ProductionTestCaseCreatePayload,
    ProductionTestResultPayload,
    UATFeedbackPayload,
)
from app.services.production_service import (
    create_test_case,
    create_uat_feedback,
    get_production_summary,
    list_test_cases,
    list_uat_feedback,
    resolve_uat_feedback,
    seed_deployment_checklist,
    update_deployment_item,
    update_test_result,
)
from app.core.json_store import read_json

router = APIRouter()


# ── Admin: Test Cases ─────────────────────────────────────────────────────────

@router.post("/admin/production/test-cases", tags=["Production Testing"])
async def admin_create_test_case(
    payload: ProductionTestCaseCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:update")),
):
    return ApiResponse.ok(create_test_case(admin, payload))


@router.get("/admin/production/test-cases", tags=["Production Testing"])
async def admin_list_test_cases(
    module: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:read")),
):
    return ApiResponse.ok(list_test_cases(module, priority, status))


# ── Admin: Test Results ───────────────────────────────────────────────────────

@router.post("/admin/production/test-results", tags=["Production Testing"])
async def admin_update_test_result(
    payload: ProductionTestResultPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:update")),
):
    return ApiResponse.ok(update_test_result(admin, payload))


@router.get("/admin/production/test-results", tags=["Production Testing"])
async def admin_list_test_results(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:read")),
):
    return ApiResponse.ok(read_json("production_test_results.json") or [])


# ── Admin: UAT Feedback ───────────────────────────────────────────────────────

@router.get("/admin/production/uat-feedback", tags=["Production Testing"])
async def admin_list_uat_feedback(
    module: Optional[str] = Query(None),
    feedback_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:read")),
):
    return ApiResponse.ok(list_uat_feedback(module, feedback_type, severity, status))


@router.post("/admin/production/uat-feedback/{feedback_id}/resolve", tags=["Production Testing"])
async def admin_resolve_uat_feedback(
    feedback_id: str,
    resolution_notes: str = Query(...),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:update")),
):
    return ApiResponse.ok(resolve_uat_feedback(admin, feedback_id, resolution_notes))


# ── Admin: Deployment Checklist ───────────────────────────────────────────────

@router.post("/admin/production/checklist/seed", tags=["Production Testing"])
async def admin_seed_checklist(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:update")),
):
    return ApiResponse.ok(seed_deployment_checklist(admin))


@router.get("/admin/production/checklist", tags=["Production Testing"])
async def admin_get_checklist(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:read")),
):
    return ApiResponse.ok(read_json("deployment_checklist.json") or [])


@router.put("/admin/production/checklist/{item_id}", tags=["Production Testing"])
async def admin_update_checklist_item(
    item_id: str,
    payload: DeploymentChecklistItemUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:update")),
):
    return ApiResponse.ok(update_deployment_item(admin, item_id, payload))


# ── Admin: Summary ────────────────────────────────────────────────────────────

@router.get("/admin/production/summary", tags=["Production Testing"])
async def admin_production_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("production:read")),
):
    return ApiResponse.ok(get_production_summary())


# ── Any authenticated user: Submit UAT feedback ───────────────────────────────

@router.post("/production/uat-feedback", tags=["Production Testing"])
async def submit_uat_feedback(
    payload: UATFeedbackPayload,
    user=Depends(get_current_user),
):
    return ApiResponse.ok(create_uat_feedback(user, payload))
