from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_staff
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.manager_task import (
    ManagerTaskCreatePayload,
    ManagerTaskReopenPayload,
    ManagerTaskReviewPayload,
    ManagerTaskUpdatePayload,
    StaffTaskCompletePayload,
    StaffTaskUpdatePayload,
)
from app.services.manager_task_service import (
    create_manager_task,
    get_manager_task_analytics,
    get_manager_overdue_tasks,
    get_manager_workload,
    get_manager_task_detail,
    list_manager_tasks,
    manager_reopen_task,
    manager_review_task,
    update_manager_task,
    list_staff_tasks,
    get_staff_task_detail,
    staff_complete_task,
    staff_update_task,
    get_admin_task_analytics,
    get_admin_manager_insights,
    get_admin_overdue_tasks,
    get_admin_store_insights,
    get_admin_workload,
    list_admin_tasks,
)

router = APIRouter()


# ── Manager — static routes first ─────────────────────────────────────────────

@router.get("/manager/tasks/analytics")
async def manager_task_analytics(current_user: dict = Depends(require_permission("tasks:read"))):
    return ApiResponse.ok(get_manager_task_analytics(current_user))


@router.get("/manager/tasks/workload")
async def manager_task_workload(current_user: dict = Depends(require_permission("tasks:read"))):
    return ApiResponse.ok(get_manager_workload(current_user))


@router.get("/manager/tasks/overdue")
async def manager_task_overdue(current_user: dict = Depends(require_permission("tasks:read"))):
    return ApiResponse.ok(get_manager_overdue_tasks(current_user))


@router.get("/manager/tasks")
async def manager_list_tasks(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    staff_id: Optional[str] = Query(None),
    current_user: dict = Depends(require_permission("tasks:read")),
):
    return ApiResponse.ok(list_manager_tasks(current_user, status=status, priority=priority, staff_id=staff_id))


@router.post("/manager/tasks")
async def manager_create_task(
    payload: ManagerTaskCreatePayload,
    current_user: dict = Depends(require_permission("tasks:create")),
):
    return ApiResponse.ok(create_manager_task(current_user, payload.model_dump()))


# ── Manager — dynamic routes ───────────────────────────────────────────────────

@router.get("/manager/tasks/{task_id}")
async def manager_get_task(task_id: str, current_user: dict = Depends(require_permission("tasks:read"))):
    return ApiResponse.ok(get_manager_task_detail(current_user, task_id))


@router.put("/manager/tasks/{task_id}")
async def manager_update_task(
    task_id: str,
    payload: ManagerTaskUpdatePayload,
    current_user: dict = Depends(require_permission("tasks:update")),
):
    return ApiResponse.ok(update_manager_task(current_user, task_id, payload.model_dump(exclude_unset=True)))


@router.post("/manager/tasks/{task_id}/review")
async def manager_review_task_route(
    task_id: str,
    payload: ManagerTaskReviewPayload,
    current_user: dict = Depends(require_permission("tasks:review")),
):
    return ApiResponse.ok(manager_review_task(current_user, task_id, payload.model_dump(exclude_unset=True)))


@router.post("/manager/tasks/{task_id}/reopen")
async def manager_reopen_task_route(
    task_id: str,
    payload: ManagerTaskReopenPayload,
    current_user: dict = Depends(require_permission("tasks:update")),
):
    return ApiResponse.ok(manager_reopen_task(current_user, task_id, payload.model_dump(exclude_unset=True)))


# ── Staff — static routes first ───────────────────────────────────────────────

@router.get("/staff/tasks/my")
async def staff_list_tasks(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_staff),
):
    return ApiResponse.ok(list_staff_tasks(current_user, status=status, priority=priority))


# ── Staff — dynamic routes ─────────────────────────────────────────────────────

@router.get("/staff/tasks/my/{task_id}")
async def staff_get_task(task_id: str, current_user: dict = Depends(get_current_staff)):
    return ApiResponse.ok(get_staff_task_detail(current_user, task_id))


@router.post("/staff/tasks/my/{task_id}/update")
async def staff_task_update(
    task_id: str,
    payload: StaffTaskUpdatePayload,
    current_user: dict = Depends(get_current_staff),
):
    return ApiResponse.ok(staff_update_task(current_user, task_id, payload.model_dump()))


@router.post("/staff/tasks/my/{task_id}/complete")
async def staff_task_complete(
    task_id: str,
    payload: StaffTaskCompletePayload = StaffTaskCompletePayload(),
    current_user: dict = Depends(get_current_staff),
):
    return ApiResponse.ok(staff_complete_task(current_user, task_id, payload.model_dump(exclude_unset=True)))


# ── Admin — static routes first ───────────────────────────────────────────────

@router.get("/admin/tasks/analytics")
async def admin_task_analytics(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_task_analytics())


@router.get("/admin/tasks/workload")
async def admin_task_workload(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_workload())


@router.get("/admin/tasks/overdue")
async def admin_task_overdue(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_overdue_tasks())


@router.get("/admin/tasks/manager-insights")
async def admin_manager_insights(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_manager_insights())


@router.get("/admin/tasks/store-insights")
async def admin_store_insights(current_user: dict = Depends(get_current_admin)):
    return ApiResponse.ok(get_admin_store_insights())


@router.get("/admin/tasks")
async def admin_list_tasks(
    status: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    manager_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_admin),
):
    return ApiResponse.ok(list_admin_tasks(status=status, store_code=store_code, manager_id=manager_id))
