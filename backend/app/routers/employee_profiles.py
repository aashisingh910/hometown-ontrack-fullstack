from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import (
    get_current_admin,
    get_current_manager,
    get_current_staff,
)
from app.schemas.employee_profile import (
    EmployeeProfileAdminUpdate,
    EmployeeProfilePersonalUpdate,
)
from app.services.employee_profile_service import (
    admin_update_employee_profile,
    manager_get_employee_profile,
    staff_get_my_profile,
    update_staff_personal_profile,
)


router = APIRouter()


@router.get("/staff/profile/my")
async def get_my_profile(staff=Depends(get_current_staff)):
    return staff_get_my_profile(staff)


@router.put("/staff/profile/my")
async def update_my_profile(
    payload: EmployeeProfilePersonalUpdate,
    staff=Depends(get_current_staff),
):
    return update_staff_personal_profile(
        staff_id=staff.get("id"),
        payload=payload.model_dump(exclude_unset=True),
    )


@router.get("/manager/team/{staff_id}/profile")
async def manager_view_staff_profile(
    staff_id: str,
    manager=Depends(get_current_manager),
):
    return manager_get_employee_profile(manager=manager, staff_id=staff_id)


@router.put("/admin/employees/{staff_id}/profile")
async def admin_update_profile(
    staff_id: str,
    payload: EmployeeProfileAdminUpdate,
    admin=Depends(get_current_admin),
):
    return admin_update_employee_profile(
        staff_id=staff_id,
        payload=payload.model_dump(exclude_unset=True),
    )
