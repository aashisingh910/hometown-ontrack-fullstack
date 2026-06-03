from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.schemas.achievement import AchievementGoalCreatePayload, AchievementGoalUpdatePayload
from app.services.achievement_service import (
    create_staff_goal,
    get_admin_all_achievements,
    get_admin_badges,
    get_admin_certificates,
    get_admin_employee_achievements,
    get_admin_goals,
    get_admin_role_summary,
    get_admin_store_summary,
    get_admin_summary,
    get_manager_employee_achievements,
    get_manager_team_achievements,
    get_manager_team_badges,
    get_manager_team_certificates,
    get_manager_team_goals,
    get_manager_team_summary,
    get_staff_achievement_summary,
    get_staff_achievements,
    get_staff_badges,
    get_staff_certificates,
    get_staff_goals,
    update_staff_goal,
    upgrade_existing_certificates,
)

router = APIRouter()


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/achievements/my", tags=["Achievements"])
async def staff_my_achievements(staff=Depends(get_current_staff)):
    return get_staff_achievements(staff)


@router.get("/staff/achievements/my/badges", tags=["Achievements"])
async def staff_my_badges(staff=Depends(get_current_staff)):
    badges = get_staff_badges(staff)
    return {"count": len(badges), "badges": badges}


@router.get("/staff/achievements/my/certificates", tags=["Achievements"])
async def staff_my_certificates(staff=Depends(get_current_staff)):
    certs = get_staff_certificates(staff)
    return {"count": len(certs), "certificates": certs}


@router.get("/staff/achievements/my/goals", tags=["Achievements"])
async def staff_my_goals(staff=Depends(get_current_staff)):
    goals = get_staff_goals(staff)
    return {"count": len(goals), "goals": goals}


@router.post("/staff/achievements/my/goals", tags=["Achievements"])
async def staff_create_goal(
    payload: AchievementGoalCreatePayload,
    staff=Depends(get_current_staff),
):
    return create_staff_goal(staff=staff, payload=payload.model_dump())


@router.put("/staff/achievements/my/goals/{goal_id}", tags=["Achievements"])
async def staff_update_goal(
    goal_id: str,
    payload: AchievementGoalUpdatePayload,
    staff=Depends(get_current_staff),
):
    return update_staff_goal(staff=staff, goal_id=goal_id, payload=payload.model_dump(exclude_unset=True))


@router.get("/staff/achievements/my/summary", tags=["Achievements"])
async def staff_my_achievement_summary(staff=Depends(get_current_staff)):
    return get_staff_achievement_summary(staff)


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/achievements/team", tags=["Achievements"])
async def manager_team_achievements(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_team_achievements(manager)


@router.get("/manager/achievements/team/badges", tags=["Achievements"])
async def manager_team_badges(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_team_badges(manager)


@router.get("/manager/achievements/team/certificates", tags=["Achievements"])
async def manager_team_certificates(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_team_certificates(manager)


@router.get("/manager/achievements/team/goals", tags=["Achievements"])
async def manager_team_goals(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_team_goals(manager)


@router.get("/manager/achievements/team/summary", tags=["Achievements"])
async def manager_team_summary(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_team_summary(manager)


@router.get("/manager/achievements/employee/{staff_id}", tags=["Achievements"])
async def manager_employee_achievements(
    staff_id: str,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("courses:read")),
):
    return get_manager_employee_achievements(manager=manager, staff_id=staff_id)


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/achievements", tags=["Achievements"])
async def admin_achievements(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_all_achievements()


@router.get("/admin/achievements/badges", tags=["Achievements"])
async def admin_badges(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_badges()


@router.get("/admin/achievements/certificates", tags=["Achievements"])
async def admin_certificates(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_certificates()


@router.get("/admin/achievements/goals", tags=["Achievements"])
async def admin_goals(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_goals()


@router.get("/admin/achievements/summary", tags=["Achievements"])
async def admin_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_summary()


@router.get("/admin/achievements/store-summary", tags=["Achievements"])
async def admin_store_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_store_summary()


@router.get("/admin/achievements/role-summary", tags=["Achievements"])
async def admin_role_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_role_summary()


@router.get("/admin/achievements/employee/{staff_id}", tags=["Achievements"])
async def admin_employee_achievements(
    staff_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_admin_employee_achievements(staff_id)


@router.post("/admin/achievements/certificates/upgrade", tags=["Achievements"])
async def admin_upgrade_certificates(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return upgrade_existing_certificates()
