from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import HTTPException

from app.core.json_store import read_json, write_json
from app.core.audit import write_audit_log


def _now() -> str:
    return datetime.utcnow().isoformat()


def _ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def _read_logs() -> list[dict]:
    return read_json("audit_logs.json") or []


def _read_exports() -> list[dict]:
    return read_json("audit_log_exports.json") or []


def _save_exports(data: list[dict]) -> None:
    write_json("audit_log_exports.json", data)


def _count_by(rows: list[dict], key: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for r in rows:
        v = str(r.get(key) or "unknown")
        out[v] = out.get(v, 0) + 1
    return out


def _filter(
    rows: list[dict],
    module_name: Optional[str] = None,
    action_type: Optional[str] = None,
    actor_id: Optional[str] = None,
    actor_role: Optional[str] = None,
    target_id: Optional[str] = None,
    store_code: Optional[str] = None,
    severity: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> list[dict]:
    if module_name:
        rows = [r for r in rows if r.get("module") == module_name or r.get("module_name") == module_name]
    if action_type:
        rows = [r for r in rows if r.get("action") == action_type or r.get("action_type") == action_type]
    if actor_id:
        rows = [r for r in rows if r.get("actor_id") == actor_id]
    if actor_role:
        rows = [r for r in rows if r.get("actor_role") == actor_role]
    if target_id:
        rows = [r for r in rows if r.get("entity_id") == target_id or r.get("target_id") == target_id]
    if store_code:
        rows = [r for r in rows if str(r.get("store_code") or "") == str(store_code)]
    if severity:
        rows = [r for r in rows if r.get("severity") == severity]
    if from_date:
        rows = [r for r in rows if str(r.get("event_time") or r.get("created_at") or "") >= from_date]
    if to_date:
        rows = [r for r in rows if str(r.get("event_time") or r.get("created_at") or "") <= to_date]
    rows.sort(key=lambda r: r.get("event_time") or r.get("created_at") or "", reverse=True)
    return rows


def get_admin_audit_logs(filters: dict) -> dict:
    rows = _filter(_read_logs(), **{k: v for k, v in filters.items() if v is not None})
    return {"count": len(rows), "logs": rows}


def get_audit_log_detail(audit_id: str) -> dict:
    record = next((r for r in _read_logs() if r.get("id") == audit_id), None)
    if not record:
        raise HTTPException(status_code=404, detail="Audit log not found")
    return record


def get_audit_summary() -> dict:
    rows = _read_logs()
    return {
        "total_logs": len(rows),
        "critical": sum(1 for r in rows if r.get("severity") == "critical"),
        "warning": sum(1 for r in rows if r.get("severity") == "warning"),
        "info": sum(1 for r in rows if r.get("severity") == "info"),
        "by_module": _count_by(rows, "module"),
        "by_action": _count_by(rows, "action"),
        "by_actor_role": _count_by(rows, "actor_role"),
        "by_store": _count_by(rows, "store_code"),
    }


def get_audit_logs_by_user(user_id: str) -> dict:
    rows = _filter(_read_logs(), actor_id=user_id)
    return {"user_id": user_id, "count": len(rows), "logs": rows}


def get_audit_logs_by_module(module_name: str) -> dict:
    rows = _filter(_read_logs(), module_name=module_name)
    return {"module_name": module_name, "count": len(rows), "logs": rows}


def get_manager_store_audit_logs(manager: dict) -> dict:
    rows = _filter(_read_logs(), store_code=manager.get("store_code"))
    return {"store_code": manager.get("store_code"), "count": len(rows), "logs": rows}


def get_manager_employee_audit_logs(manager: dict, staff_id: str) -> dict:
    rows = _filter(_read_logs(), actor_id=staff_id, store_code=manager.get("store_code"))
    return {"staff_id": staff_id, "store_code": manager.get("store_code"), "count": len(rows), "logs": rows}


def get_staff_my_audit_logs(staff: dict) -> dict:
    rows = _filter(_read_logs(), actor_id=staff.get("id"))
    return {"staff_id": staff.get("id"), "employee_code": staff.get("employee_code"), "count": len(rows), "logs": rows}


def export_audit_logs(admin: dict, filters: dict) -> dict:
    rows = _filter(_read_logs(), **{k: v for k, v in filters.items() if v is not None})
    exports = _read_exports()
    entry = {
        "id": f"audit-export-{_ts()}",
        "exported_by": admin.get("id"),
        "exported_by_name": admin.get("full_name"),
        "filters": filters,
        "record_count": len(rows),
        "created_at": _now(),
    }
    exports.append(entry)
    _save_exports(exports)
    return {"export": entry, "rows": rows}


def audit_from_module(
    module_name: str,
    action_type: str,
    actor: Optional[dict],
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    target_name: Optional[str] = None,
    before_data: Optional[dict] = None,
    after_data: Optional[dict] = None,
    severity: str = "info",
    platform: Optional[str] = None,
) -> dict:
    """Write a structured audit log using the existing write_audit_log infrastructure."""
    _actor = actor or {}
    description = f"{action_type.replace('_', ' ').title()}"
    if target_name:
        description = f"{description}: {target_name}"
    return write_audit_log(
        actor=_actor,
        action=action_type,
        module=module_name,
        description=description,
        entity_id=target_id,
        entity_type=target_type,
        severity=severity,
        metadata={
            "target_name": target_name,
            "platform": platform,
            "before_data": before_data,
            "after_data": after_data,
        },
    )
