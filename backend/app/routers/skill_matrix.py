from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.responses import ApiResponse
from app.schemas.skill_matrix import (
    CoachingPlanClosePayload,
    CoachingPlanCreatePayload,
    CoachingSessionCreatePayload,
    ManagerSkillRatingPayload,
    SkillRecalculatePayload,
    SkillTemplateCreatePayload,
    SkillTemplateUpdatePayload,
)
from app.services.skill_matrix_service import (
    add_coaching_session,
    close_coaching_plan,
    create_coaching_plan,
    create_manager_skill_rating,
    create_skill_template,
    delete_skill_template,
    escalate_coaching_plan,
    get_all_skill_matrix,
    get_employee_skill_matrix,
    get_manager_coaching_plan_detail,
    get_manager_employee_matrix,
    get_manager_skill_gaps,
    get_manager_team_matrix,
    get_role_summary,
    get_skill_gaps,
    get_skill_history,
    get_skill_template,
    get_staff_coaching_detail,
    get_staff_my_coaching,
    get_staff_my_skill_history,
    get_staff_my_skill_matrix,
    get_store_summary,
    list_manager_coaching_plans,
    list_skill_templates,
    recalculate_skill_matrix,
    update_skill_template,
)

router = APIRouter()


# ── Admin: skill templates ─────────────────────────────────────────────────────

@router.post("/admin/skills/templates")
async def admin_create_skill_template(
    payload: SkillTemplateCreatePayload,
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(create_skill_template(admin, payload.model_dump()))


@router.get("/admin/skills/templates")
async def admin_list_skill_templates(admin=Depends(get_current_admin)):
    return ApiResponse.ok(list_skill_templates())


@router.get("/admin/skills/recalculate")
async def admin_recalculate_skills_get(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(recalculate_skill_matrix(period_key=period_key, actor=admin))


@router.post("/admin/skills/recalculate")
async def admin_recalculate_skills(
    payload: SkillRecalculatePayload,
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(recalculate_skill_matrix(
        period_key=payload.period_key,
        staff_ids=payload.staff_ids,
        actor=admin,
    ))


@router.get("/admin/skills/matrix")
async def admin_skill_matrix(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_all_skill_matrix(period_key))


@router.get("/admin/skills/gaps")
async def admin_skill_gaps(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_skill_gaps(period_key=period_key))


@router.get("/admin/skills/store-summary")
async def admin_skill_store_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_store_summary(period_key))


@router.get("/admin/skills/role-summary")
async def admin_skill_role_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_role_summary(period_key))


@router.get("/admin/skills/history")
async def admin_skill_history(
    period_key: Optional[str] = Query(None),
    staff_id: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_skill_history(period_key=period_key, staff_id=staff_id))


@router.get("/admin/skills/employee/{staff_id}")
async def admin_employee_skill_matrix(
    staff_id: str,
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(get_employee_skill_matrix(staff_id, period_key))


@router.get("/admin/skills/templates/{template_id}")
async def admin_skill_template_detail(template_id: str, admin=Depends(get_current_admin)):
    return ApiResponse.ok(get_skill_template(template_id))


@router.put("/admin/skills/templates/{template_id}")
async def admin_update_skill_template(
    template_id: str,
    payload: SkillTemplateUpdatePayload,
    admin=Depends(get_current_admin),
):
    return ApiResponse.ok(update_skill_template(template_id, payload.model_dump(exclude_unset=True), actor=admin))


@router.delete("/admin/skills/templates/{template_id}")
async def admin_delete_skill_template(template_id: str, admin=Depends(get_current_admin)):
    return ApiResponse.ok(delete_skill_template(template_id, admin))


# ── Manager: skill team ────────────────────────────────────────────────────────

@router.get("/manager/skills/team")
async def manager_team_skills(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(get_manager_team_matrix(manager, period_key))


@router.get("/manager/skills/gaps")
async def manager_skill_gaps(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(get_manager_skill_gaps(manager, period_key))


@router.get("/manager/skills/employee/{staff_id}")
async def manager_employee_skills(
    staff_id: str,
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(get_manager_employee_matrix(manager, staff_id, period_key))


@router.post("/manager/skills/employee/{staff_id}/rating")
async def manager_rate_employee_skills(
    staff_id: str,
    payload: ManagerSkillRatingPayload,
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(create_manager_skill_rating(manager, staff_id, payload.model_dump()))


# ── Manager: coaching plans ────────────────────────────────────────────────────

@router.post("/manager/coaching/plans")
async def manager_create_coaching_plan(
    payload: CoachingPlanCreatePayload,
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(create_coaching_plan(manager, payload.model_dump()))


@router.get("/manager/coaching/plans")
async def manager_list_coaching_plans(
    status: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(list_manager_coaching_plans(manager, status=status))


@router.get("/manager/coaching/plans/{plan_id}")
async def manager_coaching_plan_detail(plan_id: str, manager=Depends(get_current_manager)):
    return ApiResponse.ok(get_manager_coaching_plan_detail(manager, plan_id))


@router.post("/manager/coaching/plans/{plan_id}/sessions")
async def manager_add_coaching_session(
    plan_id: str,
    payload: CoachingSessionCreatePayload,
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(add_coaching_session(manager, plan_id, payload.model_dump()))


@router.put("/manager/coaching/plans/{plan_id}/close")
async def manager_close_coaching_plan(
    plan_id: str,
    payload: CoachingPlanClosePayload,
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(close_coaching_plan(manager, plan_id, payload.model_dump()))


@router.put("/manager/coaching/plans/{plan_id}/escalate")
async def manager_escalate_coaching_plan(
    plan_id: str,
    payload: dict = {},
    manager=Depends(get_current_manager),
):
    return ApiResponse.ok(escalate_coaching_plan(manager, plan_id, payload))


# ── Staff: skills ──────────────────────────────────────────────────────────────

@router.get("/staff/skills/my")
async def staff_my_skills(
    period_key: Optional[str] = Query(None),
    current_user=Depends(get_current_staff),
):
    return ApiResponse.ok(get_staff_my_skill_matrix(current_user, period_key))


@router.get("/staff/skills/my/history")
async def staff_my_skill_history(current_user=Depends(get_current_staff)):
    return ApiResponse.ok(get_staff_my_skill_history(current_user))


@router.get("/staff/coaching/my")
async def staff_my_coaching(
    status: Optional[str] = Query(None),
    current_user=Depends(get_current_staff),
):
    return ApiResponse.ok(get_staff_my_coaching(current_user, status=status))


@router.get("/staff/coaching/my/{plan_id}")
async def staff_coaching_detail(plan_id: str, current_user=Depends(get_current_staff)):
    return ApiResponse.ok(get_staff_coaching_detail(current_user, plan_id))
