from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.json_store import append_item, find_item_by_id, read_json, write_json
from app.core.permissions import require_permission
from app.schemas.target import (
    DailySaleCreatePayload,
    EmployeeTargetCreatePayload,
    EmployeeTargetUpdatePayload,
    StoreTargetCreatePayload,
    StoreTargetUpdatePayload,
    TargetActionCreatePayload,
    TargetActionUpdatePayload,
    TargetPeriodCreatePayload,
)
from app.schemas.target_import import (
    DailySalesBulkImportPayload,
    EmployeeTargetBulkImportPayload,
    FullTargetBulkImportPayload,
    StoreTargetBulkImportPayload,
)
from app.services.target_service import (
    bulk_import_all_targets,
    bulk_import_daily_sales,
    bulk_import_employee_targets,
    bulk_import_store_targets,
    create_daily_sale,
    create_or_update_employee_target,
    create_or_update_store_target,
    create_target_action,
    create_target_period,
    deactivate_admin_employee_target,
    deactivate_admin_store_target,
    get_admin_daily_sales,
    get_admin_department_target_summary,
    get_admin_employee_target_detail,
    get_admin_employee_target_summary,
    get_admin_low_performance_targets,
    get_admin_manager_target_detail,
    get_admin_manager_target_summary,
    get_admin_store_target_detail,
    get_admin_store_target_summary,
    get_admin_target_actions,
    get_admin_target_dashboard,
    get_admin_target_leaderboard,
    get_admin_target_progress_graph,
    get_admin_targets,
    get_daily_sales_import_template,
    get_employee_target_import_template,
    get_manager_store_targets,
    get_manager_employee_target_detail,
    get_manager_employee_targets,
    get_manager_low_performance_targets,
    get_manager_store_target,
    get_manager_target_actions,
    get_manager_target_leaderboard,
    get_manager_target_progress_graph,
    get_manager_target_summary,
    get_staff_incentive_preview,
    get_staff_last_month_target,
    get_staff_target_actions,
    get_staff_target_daily_sales,
    get_staff_target_progress_graph,
    get_staff_target_summary,
    get_staff_targets,
    get_store_target_import_template,
    update_admin_employee_target,
    update_admin_store_target,
    update_manager_target_action,
)


router = APIRouter()


TargetPeriod = Literal["daily", "weekly", "monthly", "quarterly", "yearly"]


class TargetCreatePayload(BaseModel):
    staff_id: str = Field(..., min_length=3)
    target_type: str = Field(..., min_length=2, max_length=100)
    metric_type: str = Field(..., min_length=2, max_length=100)
    category: Optional[str] = None

    period: TargetPeriod = "monthly"
    period_start: str
    period_end: str

    target_value: float = Field(..., gt=0)
    achieved_value: float = Field(default=0, ge=0)
    unit: str = Field(default="₹", max_length=20)


class TargetProgressPayload(BaseModel):
    achieved_value: float = Field(..., ge=0)
    remarks: Optional[str] = Field(default=None, max_length=1000)
    proof_file_url: Optional[str] = None
    proof_file_name: Optional[str] = None


def parse_date(value: str, field_name: str):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} must be in YYYY-MM-DD format",
        )


def calculate_percentage(achieved_value: float, target_value: float) -> int:
    if target_value <= 0:
        return 0
    return round((achieved_value / target_value) * 100)


def calculate_status(percentage: int) -> str:
    if percentage >= 100:
        return "completed"
    if percentage > 0:
        return "in_progress"
    return "not_started"


def get_staff_for_manager(staff_id: str, manager: dict) -> dict:
    users = read_json("users.json")
    staff = next(
        (u for u in users if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")
    if staff.get("store_code") != manager.get("store_code"):
        raise HTTPException(
            status_code=403,
            detail="This staff member does not belong to your store",
        )
    return staff


@router.post("/manager/targets")
async def create_target(
    payload: TargetCreatePayload,
    manager=Depends(get_current_manager),
):
    parse_date(payload.period_start, "period_start")
    period_end = parse_date(payload.period_end, "period_end")
    period_start = parse_date(payload.period_start, "period_start")

    if period_end < period_start:
        raise HTTPException(status_code=400, detail="period_end cannot be before period_start")

    staff = get_staff_for_manager(payload.staff_id, manager)
    percentage = calculate_percentage(payload.achieved_value, payload.target_value)

    target = append_item(
        "targets.json",
        {
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "created_by": manager.get("id"),
            "created_by_name": manager.get("full_name"),
            "target_type": payload.target_type.strip(),
            "metric_type": payload.metric_type.strip(),
            "category": payload.category.strip() if payload.category else None,
            "period": payload.period,
            "period_start": payload.period_start,
            "period_end": payload.period_end,
            "target_value": payload.target_value,
            "achieved_value": payload.achieved_value,
            "achievement_percentage": percentage,
            "unit": payload.unit,
            "status": calculate_status(percentage),
            "remarks_history": [],
        },
        id_prefix="target",
    )
    return target


@router.get("/targets/my")
async def get_my_targets(staff=Depends(get_current_staff)):
    targets = read_json("targets.json")
    my_targets = [t for t in targets if t.get("staff_id") == staff.get("id")]
    my_targets.sort(key=lambda t: (
        t.get("status") == "completed",
        t.get("period_end") or "9999-12-31",
    ))
    return my_targets


@router.get("/manager/target-progress")
async def get_manager_target_progress(manager=Depends(get_current_manager)):
    store_code = manager.get("store_code")
    targets = read_json("targets.json")
    store_targets = [t for t in targets if t.get("store_code") == store_code]
    store_targets.sort(key=lambda t: (
        int(t.get("achievement_percentage") or 0),
        t.get("period_end") or "9999-12-31",
    ))

    total = len(store_targets)
    average_percentage = (
        round(sum(int(t.get("achievement_percentage") or 0) for t in store_targets) / total)
        if total else 0
    )

    return {
        "summary": {
            "total_targets": total,
            "average_percentage": average_percentage,
            "completed": len([t for t in store_targets if t.get("status") == "completed"]),
            "in_progress": len([t for t in store_targets if t.get("status") == "in_progress"]),
            "not_started": len([t for t in store_targets if t.get("status") == "not_started"]),
            "low_performers": len([t for t in store_targets if int(t.get("achievement_percentage") or 0) < 50]),
            "top_performers": len([t for t in store_targets if int(t.get("achievement_percentage") or 0) >= 90]),
        },
        "targets": store_targets,
    }


@router.post("/staff/targets/{target_id}/progress")
async def update_target_progress(
    target_id: str,
    payload: TargetProgressPayload,
    staff=Depends(get_current_staff),
):
    targets = read_json("targets.json")
    target_index = next(
        (i for i, t in enumerate(targets) if t.get("id") == target_id),
        None,
    )
    if target_index is None:
        raise HTTPException(status_code=404, detail="Target not found")

    target = targets[target_index]
    if target.get("staff_id") != staff.get("id"):
        raise HTTPException(status_code=403, detail="This target is not assigned to you")

    target_value = float(target.get("target_value") or 0)
    percentage = calculate_percentage(payload.achieved_value, target_value)

    history_entry = {
        "achieved_value": payload.achieved_value,
        "achievement_percentage": percentage,
        "remarks": payload.remarks,
        "proof_file_url": payload.proof_file_url,
        "proof_file_name": payload.proof_file_name,
        "updated_at": datetime.utcnow().isoformat(),
    }

    remarks_history = list(target.get("remarks_history") or [])
    remarks_history.append(history_entry)

    updated_target = {
        **target,
        "achieved_value": payload.achieved_value,
        "achievement_percentage": percentage,
        "status": calculate_status(percentage),
        "latest_remarks": payload.remarks,
        "proof_file_url": payload.proof_file_url,
        "proof_file_name": payload.proof_file_name,
        "remarks_history": remarks_history,
        "updated_at": datetime.utcnow().isoformat(),
    }

    targets[target_index] = updated_target
    write_json("targets.json", targets)
    return updated_target


# ── New target system: periods, store/employee targets, daily sales ───────────

@router.post("/admin/targets/periods")
async def admin_create_period(
    payload: TargetPeriodCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return create_target_period(payload.model_dump())


@router.post("/admin/targets/store")
async def admin_create_store_target(
    payload: StoreTargetCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return create_or_update_store_target(payload.model_dump())


@router.post("/admin/targets/employee")
async def admin_create_employee_target(
    payload: EmployeeTargetCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return create_or_update_employee_target(payload.model_dump())


@router.post("/admin/targets/daily-sales")
async def admin_create_daily_sale(
    payload: DailySaleCreatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return create_daily_sale(payload.model_dump(), actor=admin)


@router.get("/admin/targets")
async def admin_get_targets(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_targets(period_key=period_key, store_code=store_code)


@router.post("/manager/targets/actions")
async def manager_create_target_action(
    payload: TargetActionCreatePayload,
    manager=Depends(get_current_manager),
):
    return create_target_action(payload.model_dump(), manager=manager)


@router.get("/manager/store-targets")
async def manager_get_store_targets(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
):
    return get_manager_store_targets(manager=manager, period_key=period_key)


@router.get("/staff/my-targets")
async def staff_get_my_targets(staff=Depends(get_current_staff)):
    return get_staff_targets(staff=staff)


# ── Bulk import ───────────────────────────────────────────────────────────────

@router.post("/admin/targets/import/store-targets")
async def admin_import_store_targets(
    payload: StoreTargetBulkImportPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return bulk_import_store_targets(
        period_key=payload.period_key,
        items=[item.model_dump() for item in payload.items],
    )


@router.post("/admin/targets/import/employee-targets")
async def admin_import_employee_targets(
    payload: EmployeeTargetBulkImportPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return bulk_import_employee_targets(
        period_key=payload.period_key,
        items=[item.model_dump() for item in payload.items],
    )


@router.post("/admin/targets/import/daily-sales")
async def admin_import_daily_sales(
    payload: DailySalesBulkImportPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return bulk_import_daily_sales(
        items=[item.model_dump() for item in payload.items],
        actor=admin,
    )


@router.post("/admin/targets/import/all")
async def admin_import_all_targets(
    payload: FullTargetBulkImportPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:create")),
):
    return bulk_import_all_targets(
        payload={
            "period_key": payload.period_key,
            "store_targets": [item.model_dump() for item in payload.store_targets],
            "employee_targets": [item.model_dump() for item in payload.employee_targets],
            "daily_sales": [item.model_dump() for item in payload.daily_sales],
        },
        actor=admin,
    )


@router.get("/admin/targets/import/template/store-targets")
async def admin_store_target_template(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_store_target_import_template()


@router.get("/admin/targets/import/template/employee-targets")
async def admin_employee_target_template(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_employee_target_import_template()


@router.get("/admin/targets/import/template/daily-sales")
async def admin_daily_sales_template(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_daily_sales_import_template()


# ── Staff target detail APIs (Step 58) ────────────────────────────────────────

@router.get("/staff/targets/my/summary")
async def staff_target_summary(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_target_summary(staff=staff, period_key=period_key)


@router.get("/staff/targets/my/daily-sales")
async def staff_target_daily_sales(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_target_daily_sales(staff=staff, period_key=period_key)


@router.get("/staff/targets/my/progress-graph")
async def staff_target_progress_graph(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_target_progress_graph(staff=staff, period_key=period_key)


@router.get("/staff/targets/my/last-month")
async def staff_target_last_month(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_last_month_target(staff=staff, period_key=period_key)


@router.get("/staff/targets/my/actions")
async def staff_target_actions(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_target_actions(staff=staff, period_key=period_key)


@router.get("/staff/targets/my/incentive-preview")
async def staff_target_incentive_preview(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_incentive_preview(staff=staff, period_key=period_key)


# ── Manager target APIs (Step 59) ─────────────────────────────────────────────

@router.get("/manager/targets/summary")
async def manager_target_summary(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_target_summary(manager=manager, period_key=period_key)


@router.get("/manager/targets/store")
async def manager_store_target(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_store_target(manager=manager, period_key=period_key)


@router.get("/manager/targets/employees")
async def manager_employee_targets(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_employee_targets(manager=manager, period_key=period_key)


@router.get("/manager/targets/leaderboard")
async def manager_target_leaderboard(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_target_leaderboard(manager=manager, period_key=period_key)


@router.get("/manager/targets/low-performance")
async def manager_low_performance_targets(
    period_key: Optional[str] = Query(None),
    threshold: float = Query(60),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_low_performance_targets(manager=manager, period_key=period_key, threshold=threshold)


@router.get("/manager/targets/progress-graph")
async def manager_target_progress_graph(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_target_progress_graph(manager=manager, period_key=period_key)


@router.get("/manager/targets/actions")
async def manager_target_actions(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_target_actions(manager=manager, period_key=period_key)


@router.put("/manager/targets/actions/{action_id}")
async def manager_update_target_action(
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


@router.get("/manager/targets/employee/{staff_id}")
async def manager_employee_target_detail(
    staff_id: str,
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_employee_target_detail(manager=manager, staff_id=staff_id, period_key=period_key)


@router.post("/manager/sales/daily")
async def manager_add_daily_sale(
    payload: DailySaleCreatePayload,
    manager=Depends(get_current_manager),
):
    return create_daily_sale(payload.model_dump(), actor=manager)


# ── Admin target detail APIs (Step 60) ────────────────────────────────────────

@router.get("/admin/targets/dashboard")
async def admin_target_dashboard(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_target_dashboard(period_key)


@router.get("/admin/targets/store-summary")
async def admin_target_store_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_store_target_summary(period_key)


@router.get("/admin/targets/employee-summary")
async def admin_target_employee_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_employee_target_summary(period_key)


@router.get("/admin/targets/department-summary")
async def admin_target_department_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_department_target_summary(period_key)


@router.get("/admin/targets/manager-summary")
async def admin_target_manager_summary(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_manager_target_summary(period_key)


@router.get("/admin/targets/leaderboard")
async def admin_target_leaderboard(
    period_key: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_target_leaderboard(
        period_key=period_key,
        limit=limit,
    )


@router.get("/admin/targets/low-performance")
async def admin_low_performance_targets(
    period_key: Optional[str] = Query(None),
    threshold: float = Query(60),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_low_performance_targets(
        period_key=period_key,
        threshold=threshold,
    )


@router.get("/admin/targets/progress-graph")
async def admin_target_progress_graph(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_target_progress_graph(period_key)


@router.get("/admin/targets/daily-sales")
async def admin_daily_sales(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    employee_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_daily_sales(
        period_key=period_key,
        store_code=store_code,
        employee_code=employee_code,
    )


@router.get("/admin/targets/actions")
async def admin_target_actions(
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_target_actions(period_key)


@router.get("/admin/targets/store/{store_code}")
async def admin_store_target_detail(
    store_code: str,
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_store_target_detail(
        store_code=store_code,
        period_key=period_key,
    )


@router.get("/admin/targets/employee/{staff_id}")
async def admin_employee_target_detail(
    staff_id: str,
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_employee_target_detail(
        staff_id=staff_id,
        period_key=period_key,
    )


@router.get("/admin/targets/manager/{manager_id}")
async def admin_manager_target_detail(
    manager_id: str,
    period_key: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_manager_target_detail(
        manager_id=manager_id,
        period_key=period_key,
    )


@router.put("/admin/targets/store-targets/{target_id}")
async def admin_update_store_target(
    target_id: str,
    payload: StoreTargetUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:update")),
):
    return update_admin_store_target(
        target_id=target_id,
        payload=payload.model_dump(exclude_unset=True),
    )


@router.put("/admin/targets/employee-targets/{target_id}")
async def admin_update_employee_target(
    target_id: str,
    payload: EmployeeTargetUpdatePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:update")),
):
    return update_admin_employee_target(
        target_id=target_id,
        payload=payload.model_dump(exclude_unset=True),
    )


@router.delete("/admin/targets/store-targets/{target_id}")
async def admin_delete_store_target(
    target_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:delete")),
):
    return deactivate_admin_store_target(target_id)


@router.delete("/admin/targets/employee-targets/{target_id}")
async def admin_delete_employee_target(
    target_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:delete")),
):
    return deactivate_admin_employee_target(target_id)
