from fastapi import APIRouter, Depends, HTTPException

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.schemas.role_classification import (
    ManualRoleClassificationPayload,
    RoleClassificationRuleCreatePayload,
    RoleClassificationRuleUpdatePayload,
)
from app.services.role_classification_service import (
    classify_all_employees,
    create_rule,
    get_all_classifications,
    get_employee_classification,
    get_role_summary,
    list_rules,
    manual_classify_employee,
    update_rule,
)

router = APIRouter()


# ── Admin: Rules management ───────────────────────────────────────────────────

@router.get("/admin/role-classification/rules")
async def admin_list_rules(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("settings:read")),
):
    return list_rules()


@router.post("/admin/role-classification/rules")
async def admin_create_rule(
    payload: RoleClassificationRuleCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("settings:update")),
):
    return create_rule(payload.model_dump())


@router.put("/admin/role-classification/rules/{role_key}")
async def admin_update_rule(
    role_key: str,
    payload: RoleClassificationRuleUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("settings:update")),
):
    return update_rule(role_key=role_key, payload=payload.model_dump(exclude_unset=True))


# ── Admin: Run & view classifications ─────────────────────────────────────────

@router.post("/admin/role-classification/run")
async def admin_run_classification(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:update")),
):
    return classify_all_employees()


@router.get("/admin/role-classification/classifications")
async def admin_get_classifications(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return get_all_classifications()


@router.get("/admin/role-classification/summary")
async def admin_get_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return get_role_summary()


@router.get("/admin/employees/{staff_id}/role-classification")
async def admin_get_employee_classification(
    staff_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return get_employee_classification(staff_id)


@router.post("/admin/employees/{staff_id}/role-classification")
async def admin_manual_classify(
    staff_id: str,
    payload: ManualRoleClassificationPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:update")),
):
    return manual_classify_employee(
        staff_id=staff_id,
        role_key=payload.role_key,
        skill_level=payload.skill_level,
        reason=payload.reason,
    )


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/role-classification/my")
async def staff_my_classification(staff=Depends(get_current_staff)):
    return get_employee_classification(staff.get("id"))


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/team/{staff_id}/role-classification")
async def manager_staff_classification(
    staff_id: str,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("employees:read")),
):
    classification = get_employee_classification(staff_id)
    if str(classification.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")
    return classification
