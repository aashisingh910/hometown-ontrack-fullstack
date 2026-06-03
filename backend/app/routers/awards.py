from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.responses import ApiResponse
from app.schemas.award import (
    AwardIssuePayload,
    AwardNominationPayload,
    AwardRuleCreatePayload,
    AwardRuleUpdatePayload,
)
from app.services.award_service import (
    admin_approve_nomination,
    create_award_rule,
    get_admin_awards,
    get_award_leaderboard,
    get_award_summary,
    get_manager_team_awards,
    get_my_awards,
    issue_award,
    list_award_rules,
    manager_nominate_award,
    update_award_rule,
)

router = APIRouter()


# ── Admin — static routes first ───────────────────────────────────────────────

@router.get("/admin/awards/summary")
async def admin_award_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_award_summary(period_key))


@router.get("/admin/awards/leaderboard")
async def admin_award_leaderboard(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_award_leaderboard(period_key, store_code))


@router.get("/admin/awards/rules")
async def admin_award_rules(admin=Depends(get_current_admin)):
    return ApiResponse.ok(list_award_rules())


@router.post("/admin/awards/rules")
async def admin_create_award_rule(
    payload: AwardRuleCreatePayload,
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(create_award_rule(admin, payload.model_dump()))


@router.post("/admin/awards/issue")
async def admin_issue_award(
    payload: AwardIssuePayload,
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(issue_award(admin, payload.model_dump(), source_type="manual"))


@router.get("/admin/awards")
async def admin_awards(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_admin_awards(period_key, store_code))


# ── Admin — dynamic routes ─────────────────────────────────────────────────────

@router.put("/admin/awards/rules/{rule_id}")
async def admin_update_award_rule(
    rule_id: str,
    payload: AwardRuleUpdatePayload,
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(update_award_rule(rule_id, payload.model_dump(exclude_unset=True), actor=admin))


@router.post("/admin/awards/nominations/{nomination_id}/approve")
async def admin_approve_award_nomination(
    nomination_id: str,
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(admin_approve_nomination(admin, nomination_id))


# ── Manager — static routes first ─────────────────────────────────────────────

@router.get("/manager/awards/leaderboard")
async def manager_award_leaderboard(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(get_award_leaderboard(period_key=period_key, store_code=manager.get("store_code")))


@router.get("/manager/awards/team")
async def manager_team_awards(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(get_manager_team_awards(manager, period_key))


@router.post("/manager/awards/nominate")
async def manager_nominate_employee_award(
    payload: AwardNominationPayload,
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(manager_nominate_award(manager, payload.model_dump()))


# ── Staff ──────────────────────────────────────────────────────────────────────

@router.get("/staff/awards/leaderboard")
async def staff_award_leaderboard(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return ApiResponse.ok(get_award_leaderboard(period_key=period_key, store_code=staff.get("store_code")))


@router.get("/staff/awards/my")
async def staff_my_awards(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return ApiResponse.ok(get_my_awards(staff, period_key))
