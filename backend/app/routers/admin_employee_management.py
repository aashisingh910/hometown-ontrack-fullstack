from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.permissions import require_permission
from app.schemas.employee_management import (
    AssignEmployeeManagerPayload,
    AssignEmployeeStorePayload,
    EmployeeCreatePayload,
    EmployeeImportPayload,
    EmployeeUpdatePayload,
    ResetEmployeePasswordPayload,
)
from app.services.employee_management_service import (
    assign_employee_to_manager,
    assign_employee_to_store,
    create_admin_employee,
    deactivate_admin_employee,
    get_admin_employee_detail,
    get_employee_attendance,
    get_employee_courses,
    get_employee_incentives,
    get_employee_profile,
    get_employee_summary,
    get_employee_targets,
    import_employees,
    list_admin_employees,
    reset_employee_password,
    update_admin_employee,
)

router = APIRouter()


@router.get("/admin/employees")
async def admin_list_employees(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return list_admin_employees()


@router.post("/admin/employees")
async def admin_create_employee(
    payload: EmployeeCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:create")),
):
    return create_admin_employee(payload.model_dump())


# Sub-path routes BEFORE {employee_id} to avoid FastAPI matching literals as IDs

@router.post("/admin/employees/import")
async def admin_import_employees(
    payload: EmployeeImportPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:import")),
):
    return import_employees([e.model_dump() for e in payload.employees])


@router.get("/admin/employees/{employee_id}/summary")
async def admin_employee_summary(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return get_employee_summary(employee_id)


@router.get("/admin/employees/{employee_id}/profile")
async def admin_employee_profile(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("profile:read")),
):
    return get_employee_profile(employee_id)


@router.get("/admin/employees/{employee_id}/targets")
async def admin_employee_targets(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_employee_targets(employee_id)


@router.get("/admin/employees/{employee_id}/attendance")
async def admin_employee_attendance(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_employee_attendance(employee_id)


@router.get("/admin/employees/{employee_id}/courses")
async def admin_employee_courses(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return get_employee_courses(employee_id)


@router.get("/admin/employees/{employee_id}/incentives")
async def admin_employee_incentives(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("incentives:read")),
):
    return get_employee_incentives(employee_id)


@router.post("/admin/employees/{employee_id}/assign-store")
async def admin_assign_employee_store(
    employee_id: str,
    payload: AssignEmployeeStorePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:update")),
):
    return assign_employee_to_store(employee_id=employee_id, store_id=payload.store_id)


@router.post("/admin/employees/{employee_id}/assign-manager")
async def admin_assign_employee_manager(
    employee_id: str,
    payload: AssignEmployeeManagerPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:update")),
):
    return assign_employee_to_manager(employee_id=employee_id, manager_id=payload.manager_id)


@router.post("/admin/employees/{employee_id}/reset-password")
async def admin_reset_employee_password(
    employee_id: str,
    payload: ResetEmployeePasswordPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:update")),
):
    return reset_employee_password(employee_id=employee_id, new_password=payload.new_password)


@router.get("/admin/employees/{employee_id}")
async def admin_get_employee(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:read")),
):
    return get_admin_employee_detail(employee_id)


@router.put("/admin/employees/{employee_id}")
async def admin_update_employee(
    employee_id: str,
    payload: EmployeeUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:update")),
):
    return update_admin_employee(employee_id, payload.model_dump(exclude_unset=True))


@router.delete("/admin/employees/{employee_id}")
async def admin_deactivate_employee(
    employee_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("employees:delete")),
):
    return deactivate_admin_employee(employee_id)
