from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import HTTPException

from app.core.json_store import append_item, read_json, write_json


def _now() -> str:
    return datetime.utcnow().isoformat()


def _ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def _read_test_cases() -> list[dict]:
    return read_json("production_test_cases.json") or []


def _read_test_results() -> list[dict]:
    return read_json("production_test_results.json") or []


def _read_uat_feedback() -> list[dict]:
    return read_json("uat_feedback.json") or []


def _read_checklist() -> list[dict]:
    return read_json("deployment_checklist.json") or []


def _save_checklist(data: list[dict]) -> None:
    write_json("deployment_checklist.json", data)


def create_test_case(admin: dict, payload) -> dict:
    entry = {
        "id": f"tc-{_ts()}",
        "title": payload.title,
        "module": payload.module,
        "description": payload.description,
        "steps": payload.steps or [],
        "expected_result": payload.expected_result,
        "priority": payload.priority,
        "test_type": payload.test_type,
        "status": "pending",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": _now(),
    }
    return append_item("production_test_cases", entry, id_prefix="tc")


def list_test_cases(module: Optional[str] = None, priority: Optional[str] = None, status: Optional[str] = None) -> dict:
    rows = _read_test_cases()
    if module:
        rows = [r for r in rows if r.get("module") == module]
    if priority:
        rows = [r for r in rows if r.get("priority") == priority]
    if status:
        rows = [r for r in rows if r.get("status") == status]
    return {"count": len(rows), "test_cases": rows}


def update_test_result(user: dict, payload) -> dict:
    test_cases = _read_test_cases()
    tc = next((t for t in test_cases if t.get("id") == payload.test_case_id), None)
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")

    result = {
        "id": f"tr-{_ts()}",
        "test_case_id": payload.test_case_id,
        "test_case_title": tc.get("title"),
        "module": tc.get("module"),
        "status": payload.status,
        "actual_result": payload.actual_result,
        "notes": payload.notes,
        "environment": payload.environment,
        "tester_id": user.get("id"),
        "tester_name": payload.tester_name or user.get("full_name"),
        "tested_at": _now(),
    }

    # Update the test case status
    save_cases = []
    for t in test_cases:
        if t.get("id") == payload.test_case_id:
            t = {**t, "status": payload.status, "last_tested_at": _now()}
        save_cases.append(t)
    write_json("production_test_cases.json", save_cases)

    return append_item("production_test_results", result, id_prefix="tr")


def create_uat_feedback(user: dict, payload) -> dict:
    entry = {
        "id": f"uat-{_ts()}",
        "module": payload.module,
        "feedback_type": payload.feedback_type,
        "title": payload.title,
        "description": payload.description,
        "severity": payload.severity,
        "screen_name": payload.screen_name,
        "user_role": payload.user_role or user.get("role"),
        "device_info": payload.device_info,
        "steps_to_reproduce": payload.steps_to_reproduce,
        "attachments": payload.attachments or [],
        "status": "open",
        "submitted_by": user.get("id"),
        "submitted_by_name": user.get("full_name"),
        "submitted_at": _now(),
        "resolved_at": None,
        "resolved_by": None,
        "resolution_notes": None,
    }
    return append_item("uat_feedback", entry, id_prefix="uat")


def list_uat_feedback(
    module: Optional[str] = None,
    feedback_type: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> dict:
    rows = _read_uat_feedback()
    if module:
        rows = [r for r in rows if r.get("module") == module]
    if feedback_type:
        rows = [r for r in rows if r.get("feedback_type") == feedback_type]
    if severity:
        rows = [r for r in rows if r.get("severity") == severity]
    if status:
        rows = [r for r in rows if r.get("status") == status]
    rows.sort(key=lambda r: r.get("submitted_at") or "", reverse=True)
    return {"count": len(rows), "feedback": rows}


def resolve_uat_feedback(admin: dict, feedback_id: str, resolution_notes: str) -> dict:
    rows = _read_uat_feedback()
    updated = []
    found = None
    for r in rows:
        if r.get("id") == feedback_id:
            r = {
                **r,
                "status": "resolved",
                "resolved_by": admin.get("id"),
                "resolved_by_name": admin.get("full_name"),
                "resolved_at": _now(),
                "resolution_notes": resolution_notes,
            }
            found = r
        updated.append(r)
    if not found:
        raise HTTPException(status_code=404, detail="UAT feedback not found")
    write_json("uat_feedback.json", updated)
    return found


_DEFAULT_CHECKLIST = [
    {"category": "Backend", "item": "All API endpoints return ApiResponse.ok()", "status": "pending"},
    {"category": "Backend", "item": "Audit logs wired to major actions", "status": "pending"},
    {"category": "Backend", "item": "role_permissions.json updated for all roles", "status": "pending"},
    {"category": "Backend", "item": "JSON storage files initialized (not null)", "status": "pending"},
    {"category": "Backend", "item": "CORS configured for production origins", "status": "pending"},
    {"category": "Auth", "item": "JWT secret changed from default", "status": "pending"},
    {"category": "Auth", "item": "OTP rate limiting configured", "status": "pending"},
    {"category": "Auth", "item": "Refresh token rotation working", "status": "pending"},
    {"category": "Mobile", "item": "API base URL set to production backend", "status": "pending"},
    {"category": "Mobile", "item": "EAS build profile configured", "status": "pending"},
    {"category": "Mobile", "item": "app.json version and package name set", "status": "pending"},
    {"category": "Mobile", "item": "Offline mode tested on low network", "status": "pending"},
    {"category": "Mobile", "item": "Geofence check-in tested at store", "status": "pending"},
    {"category": "Mobile", "item": "Push notifications tested", "status": "pending"},
    {"category": "Testing", "item": "All UAT test cases executed", "status": "pending"},
    {"category": "Testing", "item": "Critical path scenarios passed", "status": "pending"},
    {"category": "Testing", "item": "Manager approval flows tested", "status": "pending"},
    {"category": "Testing", "item": "Role-based access verified", "status": "pending"},
    {"category": "Infrastructure", "item": "Production server provisioned", "status": "pending"},
    {"category": "Infrastructure", "item": "Database backups configured", "status": "pending"},
    {"category": "Infrastructure", "item": "HTTPS / SSL certificate installed", "status": "pending"},
    {"category": "Infrastructure", "item": "Environment variables set in production", "status": "pending"},
    {"category": "Launch", "item": "Soft launch store selected", "status": "pending"},
    {"category": "Launch", "item": "Staff training completed", "status": "pending"},
    {"category": "Launch", "item": "Rollback plan documented", "status": "pending"},
]


def seed_deployment_checklist(admin: dict) -> dict:
    existing = _read_checklist()
    if existing:
        return {"message": "Checklist already seeded", "count": len(existing)}
    items = []
    for i, item in enumerate(_DEFAULT_CHECKLIST):
        items.append({
            "id": f"chk-{i + 1:03d}",
            "category": item["category"],
            "item": item["item"],
            "status": "pending",
            "notes": None,
            "completed_by": None,
            "completed_at": None,
            "seeded_by": admin.get("id"),
            "created_at": _now(),
        })
    _save_checklist(items)
    return {"message": "Deployment checklist seeded", "count": len(items), "items": items}


def update_deployment_item(admin: dict, item_id: str, payload) -> dict:
    items = _read_checklist()
    updated = []
    found = None
    for item in items:
        if item.get("id") == item_id:
            item = {
                **item,
                "status": payload.status,
                "notes": payload.notes or item.get("notes"),
                "completed_by": payload.completed_by or admin.get("full_name"),
                "completed_at": _now() if payload.status == "done" else item.get("completed_at"),
            }
            found = item
        updated.append(item)
    if not found:
        raise HTTPException(status_code=404, detail="Checklist item not found")
    _save_checklist(updated)
    return found


def get_production_summary() -> dict:
    test_cases = _read_test_cases()
    results = _read_test_results()
    feedback = _read_uat_feedback()
    checklist = _read_checklist()

    passed = sum(1 for t in test_cases if t.get("status") == "passed")
    failed = sum(1 for t in test_cases if t.get("status") == "failed")
    checklist_done = sum(1 for c in checklist if c.get("status") == "done")

    return {
        "test_cases": {
            "total": len(test_cases),
            "passed": passed,
            "failed": failed,
            "pending": sum(1 for t in test_cases if t.get("status") == "pending"),
            "blocked": sum(1 for t in test_cases if t.get("status") == "blocked"),
            "pass_rate": round(passed / len(test_cases) * 100, 1) if test_cases else 0,
        },
        "uat_feedback": {
            "total": len(feedback),
            "open": sum(1 for f in feedback if f.get("status") == "open"),
            "resolved": sum(1 for f in feedback if f.get("status") == "resolved"),
            "critical": sum(1 for f in feedback if f.get("severity") == "critical"),
            "bugs": sum(1 for f in feedback if f.get("feedback_type") == "bug"),
        },
        "deployment_checklist": {
            "total": len(checklist),
            "done": checklist_done,
            "pending": sum(1 for c in checklist if c.get("status") == "pending"),
            "blocked": sum(1 for c in checklist if c.get("status") == "blocked"),
            "completion_pct": round(checklist_done / len(checklist) * 100, 1) if checklist else 0,
        },
        "test_runs": len(results),
        "ready_for_production": (
            passed == len(test_cases)
            and len([f for f in feedback if f.get("status") == "open" and f.get("severity") == "critical"]) == 0
            and checklist_done == len(checklist)
        ) if test_cases and checklist else False,
    }
