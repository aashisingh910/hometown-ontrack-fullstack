from __future__ import annotations

import csv
import io
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.core.current_user import (
    get_current_admin,
    get_current_manager,
    get_current_staff,
)
from app.core.permissions import require_permission
from app.schemas.incentive import (
    DreamTargetCreatePayload,
    IncentivePayoutReviewPayload,
    IncentiveRemarkPayload,
    IncentiveRuleCreatePayload,
    IncentiveRuleUpdatePayload,
    IncentiveUpdatePayload,
    PayoutApprovePayload,
    PayoutRejectPayload,
)
from app.services.incentive_service import (
    approve_payout_request,
    approve_staff_incentive,
    create_dream_target,
    create_incentive_rule,
    generate_incentive_earnings,
    get_admin_all_earnings,
    get_admin_change_logs,
    get_admin_command_center,
    get_admin_history,
    get_admin_staff_list,
    get_admin_store_detail,
    get_admin_store_wise,
    get_dream_goals_admin,
    get_manager_incentive_dashboard,
    get_manager_reward_recommendations,
    get_manager_team_earnings,
    get_my_dream_targets,
    get_payout_requests_admin,
    get_staff_earnings,
    list_incentive_rules,
    list_incentives_ontrack,
    mark_incentive_paid_fn,
    mark_payout_paid_fn,
    reject_payout_request,
    reject_staff_incentive,
    review_incentive_payout,
    update_admin_incentive,
    update_incentive_rule,
)

router = APIRouter()


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/earnings/my")
async def staff_my_earnings(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_earnings(staff, period_key)


@router.post("/staff/earnings/dream-targets")
async def staff_create_dream_target(
    payload: DreamTargetCreatePayload,
    staff=Depends(get_current_staff),
):
    return create_dream_target(staff, payload.model_dump())


@router.get("/staff/earnings/dream-targets")
async def staff_my_dream_targets(
    staff=Depends(get_current_staff),
):
    return get_my_dream_targets(staff)


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/incentives/dashboard")
async def manager_incentive_dashboard(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_incentive_dashboard(manager, period_key)


@router.get("/manager/incentives/reward-recommendations")
async def manager_reward_recommendations(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_reward_recommendations(manager, period_key)


@router.get("/manager/incentives/team")
async def manager_team_incentives(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_team_earnings(manager, period_key)


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/incentives")
async def admin_list_incentives(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(list_incentives_ontrack(period_key))


@router.get("/admin/incentives/rules")
async def admin_incentive_rules(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return list_incentive_rules()


@router.post("/admin/incentives/rules")
async def admin_create_incentive_rule(
    payload: IncentiveRuleCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:update")),
):
    return create_incentive_rule(payload.model_dump())


@router.put("/admin/incentives/rules/{rule_id}")
async def admin_update_incentive_rule(
    rule_id: str,
    payload: IncentiveRuleUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:update")),
):
    return update_incentive_rule(rule_id, payload.model_dump(exclude_unset=True))


@router.post("/admin/incentives/generate")
async def admin_generate_incentives(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:update")),
):
    return generate_incentive_earnings(period_key)


@router.get("/admin/incentives/earnings")
async def admin_incentive_earnings(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_all_earnings(period_key)


@router.post("/admin/incentives/earnings/{earning_id}/review")
async def admin_review_incentive_payout(
    earning_id: str,
    payload: IncentivePayoutReviewPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:update")),
):
    return review_incentive_payout(admin, earning_id, payload.model_dump())


# ── Admin Command Centre ───────────────────────────────────────────────────────

@router.get("/admin/incentives/command-center", tags=["Incentives"])
async def admin_incentive_command_center(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_admin_command_center(period_key))


@router.get("/admin/incentives/stores", tags=["Incentives"])
async def admin_incentive_stores(
    period_key: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_admin_store_wise(period_key, zone))


@router.get("/admin/incentives/stores/{store_code}", tags=["Incentives"])
async def admin_incentive_store_detail(
    store_code: str,
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_admin_store_detail(store_code, period_key))


@router.get("/admin/incentives/staff-list", tags=["Incentives"])
async def admin_incentive_staff_list(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    approval_status: Optional[str] = Query(None),
    payout_status: Optional[str] = Query(None),
    slab: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_admin_staff_list(
        period_key=period_key,
        store_code=store_code,
        zone=zone,
        department=department,
        approval_status=approval_status,
        payout_status=payout_status,
        slab=slab,
    ))


@router.put("/admin/incentives/{incentive_id}", tags=["Incentives"])
async def admin_update_incentive(
    incentive_id: str,
    payload: IncentiveUpdatePayload,
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(update_admin_incentive(incentive_id, payload.model_dump(exclude_unset=True), admin))


@router.post("/admin/incentives/{incentive_id}/approve", tags=["Incentives"])
async def admin_approve_incentive(
    incentive_id: str,
    payload: IncentiveRemarkPayload = IncentiveRemarkPayload(),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(approve_staff_incentive(incentive_id, admin, payload.remark or ""))


@router.post("/admin/incentives/{incentive_id}/reject", tags=["Incentives"])
async def admin_reject_incentive(
    incentive_id: str,
    payload: IncentiveRemarkPayload,
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(reject_staff_incentive(incentive_id, admin, payload.remark or ""))


@router.post("/admin/incentives/{incentive_id}/mark-paid", tags=["Incentives"])
async def admin_mark_incentive_paid(
    incentive_id: str,
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(mark_incentive_paid_fn(incentive_id, admin))


@router.get("/admin/incentives/payout-requests", tags=["Incentives"])
async def admin_payout_requests(
    period_key: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_payout_requests_admin(period_key, status, store_code))


@router.post("/admin/incentives/payout-requests/{request_id}/approve", tags=["Incentives"])
async def admin_approve_payout(
    request_id: str,
    payload: PayoutApprovePayload,
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(approve_payout_request(request_id, admin, payload.approved_amount, payload.remark or ""))


@router.post("/admin/incentives/payout-requests/{request_id}/reject", tags=["Incentives"])
async def admin_reject_payout(
    request_id: str,
    payload: PayoutRejectPayload,
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(reject_payout_request(request_id, admin, payload.remark))


@router.post("/admin/incentives/payout-requests/{request_id}/mark-paid", tags=["Incentives"])
async def admin_mark_payout_paid(
    request_id: str,
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(mark_payout_paid_fn(request_id, admin))


@router.get("/admin/incentives/dream-goals", tags=["Incentives"])
async def admin_dream_goals(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_dream_goals_admin(period_key, store_code))


@router.get("/admin/incentives/history", tags=["Incentives"])
async def admin_incentive_history(
    period_key: Optional[str] = Query(None),
    n: int = Query(6, ge=1, le=12),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_admin_history(period_key, n))


@router.get("/admin/incentives/change-logs", tags=["Incentives"])
async def admin_incentive_change_logs(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    from app.core.responses import ApiResponse
    return ApiResponse.ok(get_admin_change_logs(period_key, store_code))


@router.get("/admin/incentives/export-csv", tags=["Incentives"])
async def admin_incentive_export_csv(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    rows = get_admin_staff_list(period_key=period_key, store_code=store_code)
    fields = [
        "period_key", "store_code", "store_name", "employee_code", "staff_name",
        "department", "target_amount", "achieved_amount", "achievement_percentage",
        "slab", "base_incentive", "performance_bonus", "special_bonus",
        "deduction", "total_incentive", "approval_status", "payout_status",
    ]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    output.seek(0)
    filename = f"incentives_{period_key or 'all'}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
