from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff, get_current_user
from app.core.json_store import read_json
from app.core.audit import write_audit_log
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.services.audit_log_service import (
    export_audit_logs,
    get_admin_audit_logs,
    get_audit_log_detail,
    get_audit_logs_by_module,
    get_audit_logs_by_user,
    get_audit_summary,
    get_manager_employee_audit_logs,
    get_manager_store_audit_logs,
    get_staff_my_audit_logs,
)


router = APIRouter()


# ── Admin routes (Step 81) ────────────────────────────────────────────────────
# NOTE: /summary, /by-user/*, /by-module/*, /export must come BEFORE /{audit_id}

@router.get("/admin/audit-logs/summary", tags=["Audit Logs"])
async def admin_audit_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("audit:read")),
):
    return ApiResponse.ok(get_audit_summary())


@router.get("/admin/audit-logs/export", tags=["Audit Logs"])
async def admin_audit_export(
    module_name: Optional[str] = Query(None),
    action_type: Optional[str] = Query(None),
    actor_id: Optional[str] = Query(None),
    actor_role: Optional[str] = Query(None),
    target_id: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("audit:export")),
):
    filters = dict(module_name=module_name, action_type=action_type, actor_id=actor_id, actor_role=actor_role, target_id=target_id, store_code=store_code, severity=severity, from_date=from_date, to_date=to_date)
    return ApiResponse.ok(export_audit_logs(admin, filters))


@router.get("/admin/audit-logs/by-user/{user_id}", tags=["Audit Logs"])
async def admin_audit_by_user(
    user_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("audit:read")),
):
    return ApiResponse.ok(get_audit_logs_by_user(user_id))


@router.get("/admin/audit-logs/by-module/{module_name}", tags=["Audit Logs"])
async def admin_audit_by_module(
    module_name: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("audit:read")),
):
    return ApiResponse.ok(get_audit_logs_by_module(module_name))


@router.get("/admin/audit-logs/{audit_id}", tags=["Audit Logs"])
async def admin_audit_detail(
    audit_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("audit:read")),
):
    return ApiResponse.ok(get_audit_log_detail(audit_id))


@router.get("/admin/audit-logs", tags=["Audit Logs"])
async def admin_audit_logs(
    module_name: Optional[str] = Query(None),
    action_type: Optional[str] = Query(None),
    actor_id: Optional[str] = Query(None),
    actor_role: Optional[str] = Query(None),
    target_id: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("audit:read")),
):
    filters = dict(module_name=module_name, action_type=action_type, actor_id=actor_id, actor_role=actor_role, target_id=target_id, store_code=store_code, severity=severity, from_date=from_date, to_date=to_date)
    return ApiResponse.ok(get_admin_audit_logs(filters))


# ── Manager routes (Step 81 additions) ───────────────────────────────────────

@router.get("/manager/audit-logs/store", tags=["Audit Logs"])
async def manager_audit_store(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("audit:read")),
):
    return ApiResponse.ok(get_manager_store_audit_logs(manager))


@router.get("/manager/audit-logs/employee/{staff_id}", tags=["Audit Logs"])
async def manager_audit_employee(
    staff_id: str,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("audit:read")),
):
    return ApiResponse.ok(get_manager_employee_audit_logs(manager, staff_id))


# ── Staff routes (Step 81 additions) ─────────────────────────────────────────

@router.get("/staff/audit-logs/my", tags=["Audit Logs"])
async def staff_audit_my(
    staff=Depends(get_current_staff),
):
    return ApiResponse.ok(get_staff_my_audit_logs(staff))


AuditSeverity = Literal["info", "warning", "critical"]

AuditModule = Literal[
    "auth", "assignments", "courses", "quizzes", "attendance", "targets",
    "documents", "tickets", "communications", "checklists", "approvals",
    "skills", "performance_alerts", "coaching", "rewards", "reports",
    "notifications", "reminders", "audit", "system", "general",
]


class AuditLogPayload(BaseModel):
    action: str = Field(..., min_length=3, max_length=150)
    module: AuditModule = "general"
    description: str = Field(..., min_length=3, max_length=1500)
    entity_id: Optional[str] = None
    entity_type: Optional[str] = None
    target_user_id: Optional[str] = None
    target_user_name: Optional[str] = None
    severity: AuditSeverity = "info"
    metadata: dict = Field(default_factory=dict)


def parse_date(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            return None


def apply_filters(
    logs: list[dict],
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    module: str | None = None,
    severity: str | None = None,
    actor_role: str | None = None,
):
    start = parse_date(start_date)
    end = parse_date(end_date)
    filtered = []
    for log in logs:
        event_date = parse_date(log.get("event_time") or log.get("created_at"))
        if start and event_date and event_date < start:
            continue
        if end and event_date and event_date > end:
            continue
        if module and log.get("module") != module:
            continue
        if severity and log.get("severity") != severity:
            continue
        if actor_role and log.get("actor_role") != actor_role:
            continue
        filtered.append(log)
    return filtered


def get_store_staff_ids(store_code: str) -> set[str]:
    users = read_json("users.json")
    return {
        user.get("id")
        for user in users
        if user.get("role") == "STAFF" and user.get("store_code") == store_code
    }


@router.post("/audit/log")
async def create_manual_audit_log(
    payload: AuditLogPayload,
    user=Depends(get_current_user),
):
    log = write_audit_log(
        actor=user,
        action=payload.action,
        module=payload.module,
        description=payload.description,
        entity_id=payload.entity_id,
        entity_type=payload.entity_type,
        target_user_id=payload.target_user_id,
        target_user_name=payload.target_user_name,
        severity=payload.severity,
        metadata=payload.metadata,
    )
    return log


@router.get("/manager/audit/store")
async def get_store_audit_logs(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    module: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    actor_role: Optional[str] = Query(default=None),
    manager=Depends(get_current_manager),
):
    logs = read_json("audit_logs.json")
    store_logs = [item for item in logs if item.get("store_code") == manager.get("store_code")]
    store_logs = apply_filters(
        store_logs, start_date=start_date, end_date=end_date,
        module=module, severity=severity, actor_role=actor_role,
    )
    store_logs.sort(key=lambda item: item.get("event_time") or item.get("created_at") or "", reverse=True)
    return store_logs


@router.get("/manager/audit/staff/{staff_id}")
async def get_staff_audit_logs_for_manager(
    staff_id: str,
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    module: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    manager=Depends(get_current_manager),
):
    valid_staff_ids = get_store_staff_ids(manager.get("store_code"))
    if staff_id not in valid_staff_ids:
        raise HTTPException(status_code=403, detail="This staff member does not belong to your store")
    logs = read_json("audit_logs.json")
    staff_logs = [
        item for item in logs
        if item.get("actor_id") == staff_id or item.get("target_user_id") == staff_id
    ]
    staff_logs = apply_filters(staff_logs, start_date=start_date, end_date=end_date, module=module, severity=severity)
    staff_logs.sort(key=lambda item: item.get("event_time") or item.get("created_at") or "", reverse=True)
    return staff_logs


@router.get("/staff/audit/my")
async def get_my_activity_timeline(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    module: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    staff=Depends(get_current_staff),
):
    logs = read_json("audit_logs.json")
    my_logs = [
        item for item in logs
        if item.get("actor_id") == staff.get("id") or item.get("target_user_id") == staff.get("id")
    ]
    my_logs = apply_filters(my_logs, start_date=start_date, end_date=end_date, module=module, severity=severity)
    my_logs.sort(key=lambda item: item.get("event_time") or item.get("created_at") or "", reverse=True)
    return my_logs


@router.get("/manager/audit/summary")
async def get_audit_summary(manager=Depends(get_current_manager)):
    logs = read_json("audit_logs.json")
    store_logs = [item for item in logs if item.get("store_code") == manager.get("store_code")]
    modules: dict[str, int] = {}
    for log in store_logs:
        module_name = log.get("module") or "general"
        modules[module_name] = modules.get(module_name, 0) + 1
    return {
        "total_logs": len(store_logs),
        "critical": len([item for item in store_logs if item.get("severity") == "critical"]),
        "warning": len([item for item in store_logs if item.get("severity") == "warning"]),
        "info": len([item for item in store_logs if item.get("severity") == "info"]),
        "manager_actions": len([item for item in store_logs if item.get("actor_role") == "MANAGER"]),
        "staff_actions": len([item for item in store_logs if item.get("actor_role") == "STAFF"]),
        "modules": modules,
    }
