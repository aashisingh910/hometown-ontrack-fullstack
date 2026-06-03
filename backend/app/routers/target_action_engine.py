from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import (
    get_current_admin,
    get_current_manager,
    get_current_staff,
)
from app.core.permissions import require_permission
from app.schemas.target_action_engine import (
    GenerateLowPerformanceActionsPayload,
    ManagerActionReviewPayload,
    StaffActionProgressPayload,
    TargetActionCreatePayload,
    TargetActionUpdatePayload,
)
from app.services.target_action_engine_service import (
    create_manager_target_action,
    generate_low_performance_actions,
    get_admin_employee_action_insights,
    get_admin_manager_action_insights,
    get_admin_store_action_insights,
    get_admin_target_action_summary,
    get_manager_action_recommendations,
    get_manager_target_action_summary,
    get_staff_target_action_summary,
    list_admin_target_actions,
    list_manager_target_actions,
    list_staff_target_actions,
    manager_review_action,
    staff_acknowledge_action,
    staff_complete_action,
    staff_update_action_progress,
    update_manager_target_action,
)


router = APIRouter()


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/target-actions/my/summary")
async def staff_my_target_action_summary(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_target_action_summary(staff=staff, period_key=period_key)


@router.get("/staff/target-actions/my")
async def staff_my_target_actions(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return list_staff_target_actions(staff=staff, period_key=period_key)


@router.post("/staff/target-actions/{action_id}/acknowledge")
async def staff_acknowledge_target_action(
    action_id: str,
    staff=Depends(get_current_staff),
):
    return staff_acknowledge_action(staff=staff, action_id=action_id)


@router.post("/staff/target-actions/{action_id}/progress")
async def staff_progress_target_action(
    action_id: str,
    payload: StaffActionProgressPayload,
    staff=Depends(get_current_staff),
):
    return staff_update_action_progress(
        staff=staff,
        action_id=action_id,
        payload=payload.model_dump(),
    )


@router.post("/staff/target-actions/{action_id}/complete")
async def staff_complete_target_action(
    action_id: str,
    staff=Depends(get_current_staff),
):
    return staff_complete_action(staff=staff, action_id=action_id)


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/target-actions/summary")
async def manager_target_action_summary(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_target_action_summary(manager=manager, period_key=period_key)


@router.get("/manager/target-actions/recommendations")
async def manager_target_action_recommendations(
    period_key: Optional[str] = Query(None),
    threshold: float = Query(80),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_action_recommendations(
        manager=manager,
        period_key=period_key,
        threshold=threshold,
    )


@router.get("/manager/target-actions")
async def manager_target_actions(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return list_manager_target_actions(manager=manager, period_key=period_key)


@router.post("/manager/target-actions/generate-low-performance-actions")
async def manager_generate_low_performance_actions(
    payload: GenerateLowPerformanceActionsPayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return generate_low_performance_actions(manager=manager, payload=payload.model_dump())


@router.post("/manager/target-actions")
async def manager_create_target_action_engine(
    payload: TargetActionCreatePayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return create_manager_target_action(manager=manager, payload=payload.model_dump())


@router.post("/manager/target-actions/{action_id}/review")
async def manager_review_target_action(
    action_id: str,
    payload: ManagerActionReviewPayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return manager_review_action(
        manager=manager,
        action_id=action_id,
        payload=payload.model_dump(),
    )


@router.put("/manager/target-actions/{action_id}")
async def manager_update_target_action_engine(
    action_id: str,
    payload: TargetActionUpdatePayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return update_manager_target_action(
        manager=manager,
        action_id=action_id,
        payload=payload.model_dump(exclude_unset=True),
    )


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/target-actions/summary")
async def admin_target_action_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_target_action_summary(period_key)


@router.get("/admin/target-actions/manager-insights")
async def admin_target_action_manager_insights(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_manager_action_insights(period_key)


@router.get("/admin/target-actions/store-insights")
async def admin_target_action_store_insights(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_store_action_insights(period_key)


@router.get("/admin/target-actions/employee-insights")
async def admin_target_action_employee_insights(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_employee_action_insights(period_key)


@router.get("/admin/target-actions")
async def admin_target_actions(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return list_admin_target_actions(period_key)
