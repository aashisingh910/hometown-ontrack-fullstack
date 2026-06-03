from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin
from app.core.json_store import read_json

router = APIRouter()


def _safe_float(v, default: float = 0.0) -> float:
    try:
        return float(v) if v is not None and v != "" else default
    except Exception:
        return default


def _safe_int(v, default: int = 0) -> int:
    try:
        return int(v) if v is not None and v != "" else default
    except Exception:
        return default


def _generate_insights() -> list[dict]:
    """Derive insight cards from live data."""
    from datetime import date
    today = date.today().isoformat()
    month = date.today().strftime("%Y-%m")

    users = read_json("users.json") or []
    stores = read_json("stores.json") or []
    profiles = read_json("employee_profiles.json") or []
    store_targets = read_json("store_targets.json") or []
    emp_targets = read_json("employee_targets.json") or []
    perf_alerts = read_json("performance_alerts.json") or []
    announcements = read_json("announcements.json") or []
    attendance_sessions = read_json("attendance_sessions.json") or []
    data_quality = read_json("data_quality_alerts.json") or []

    insights: list[dict] = []
    iid = 1

    def _add(title, description, severity, category, source_module, affected_count, action_url, suggested_fix):
        nonlocal iid
        insights.append({
            "id": f"INS-{iid:04d}",
            "title": title,
            "description": description,
            "severity": severity,
            "category": category,
            "sourceModule": source_module,
            "affectedCount": affected_count,
            "status": "OPEN",
            "actionUrl": action_url,
            "suggestedFix": suggested_fix,
        })
        iid += 1

    # ── TEAM_MAPPING insights ──────────────────────────────────────────────────
    staff_users = [u for u in users if u.get("role") == "STAFF" and u.get("status") == "active"]
    no_store = [u for u in staff_users if not u.get("store_code") and not u.get("site_code")]
    no_manager = [u for u in staff_users if not u.get("manager_id") and not u.get("managerId")]
    no_email = [u for u in staff_users if not u.get("email") and not (u.get("work_email"))]
    profile_ids = {str(p.get("user_id") or p.get("employee_number") or p.get("id")) for p in profiles}
    no_profile = [u for u in staff_users if str(u.get("id") or "") not in profile_ids and str(u.get("employee_number") or "") not in profile_ids]

    if no_store:
        _add(
            f"{len(no_store)} employees have no store assignment",
            f"{len(no_store)} active staff members are missing store mapping in the system.",
            "HIGH", "TEAM_MAPPING", "TEAMS", len(no_store),
            "/admin/teams?tab=unmapped",
            "Open Unmapped Employees tab and assign stores using Assign Store action.",
        )

    if no_manager:
        _add(
            f"{len(no_manager)} employees have no manager mapping",
            f"{len(no_manager)} staff members do not have an active manager assigned.",
            "HIGH", "TEAM_MAPPING", "TEAMS", len(no_manager),
            "/admin/teams?tab=unmapped",
            "Open Unmapped Employees tab and assign managers using Assign Manager action.",
        )

    # ── STORE_MANAGER_MISSING insights ─────────────────────────────────────────
    manager_users = [u for u in users if u.get("role") == "MANAGER" and u.get("status") == "active"]
    managed_store_codes = {str(m.get("store_code") or m.get("site_code") or "") for m in manager_users if m.get("store_code") or m.get("site_code")}
    active_store_codes = {str(s.get("site_code") or s.get("store_code") or "") for s in stores}
    unmanaged_stores = active_store_codes - managed_store_codes - {""}
    if unmanaged_stores:
        _add(
            f"{len(unmanaged_stores)} stores have no manager assigned",
            f"Stores without managers: {', '.join(sorted(unmanaged_stores)[:5])}{'...' if len(unmanaged_stores) > 5 else ''}",
            "CRITICAL", "STORE_MANAGER_MISSING", "TEAMS", len(unmanaged_stores),
            "/admin/teams?tab=store-table",
            "Open Store Manager Mapping tab and assign managers to the listed stores.",
        )

    # ── TARGET_MISSING insights ────────────────────────────────────────────────
    may_targets = [t for t in store_targets if t.get("period_id") == "2026-05"]
    may_emp_targets = [t for t in emp_targets if t.get("period_id") == "2026-05"]

    if may_emp_targets:
        missing_target = [t for t in may_emp_targets if _safe_float(t.get("target_amount")) == 0]
        if missing_target:
            _add(
                f"{len(missing_target)} employees have no monthly target set",
                f"{len(missing_target)} employee target rows exist for May 2026 with target = 0.",
                "MEDIUM", "TARGET_MISSING", "TARGETS", len(missing_target),
                "/admin/targets?tab=missing",
                "Open Targets page → Missing Targets tab and set targets in bulk.",
            )

    # ── LOW_PERFORMANCE insights ───────────────────────────────────────────────
    low_store_targets = [t for t in may_targets if _safe_float(t.get("achievement_percentage")) < 60 and _safe_float(t.get("target_amount")) > 0]
    if low_store_targets:
        store_names = [t.get("store_name") or t.get("site_code", "") for t in low_store_targets[:3]]
        _add(
            f"{len(low_store_targets)} stores below 60% achievement",
            f"Stores tracking critically low: {', '.join(str(s) for s in store_names)}{'...' if len(low_store_targets) > 3 else ''}",
            "HIGH", "LOW_PERFORMANCE", "TARGETS", len(low_store_targets),
            "/admin/targets?tab=store",
            "Review store targets and schedule manager follow-up for below-60% stores.",
        )

    low_emp_targets = [t for t in may_emp_targets if _safe_float(t.get("achievement_percentage")) < 50 and _safe_float(t.get("target_amount")) > 0]
    if low_emp_targets:
        _add(
            f"{len(low_emp_targets)} employees below 50% individual achievement",
            f"{len(low_emp_targets)} staff are significantly behind their monthly target.",
            "MEDIUM", "LOW_PERFORMANCE", "TARGETS", len(low_emp_targets),
            "/admin/targets?tab=staff",
            "Notify respective managers. Review if targets are realistic or if support is needed.",
        )

    # ── DATA_QUALITY insights ──────────────────────────────────────────────────
    if no_email:
        _add(
            f"{len(no_email)} employees missing work email",
            f"{len(no_email)} staff cannot receive system notifications because email is not set.",
            "MEDIUM", "DATA_QUALITY", "TEAMS", len(no_email),
            "/admin/teams?tab=all",
            "Edit each employee and add work email. Required for login and notifications.",
        )

    if no_profile:
        _add(
            f"{len(no_profile)} employees have no employee profile record",
            f"{len(no_profile)} users exist but have no associated employee_profiles entry.",
            "LOW", "DATA_QUALITY", "TEAMS", len(no_profile),
            "/admin/teams?tab=unmapped",
            "Review user records and create employee profiles for missing entries.",
        )

    for dq in data_quality[:5]:
        severity_map = {"error": "HIGH", "warning": "MEDIUM", "info": "LOW"}
        _add(
            dq.get("title") or dq.get("message") or "Data quality issue detected",
            dq.get("details") or dq.get("message") or "",
            severity_map.get(dq.get("severity", "warning"), "MEDIUM"),
            "DATA_QUALITY", "SYSTEM", 1,
            "/admin/insights-actions",
            "Review and resolve the data quality issue in the source collection.",
        )

    # ── ATTENDANCE_ISSUE insights ──────────────────────────────────────────────
    if perf_alerts:
        open_alerts = [a for a in perf_alerts if a.get("status") == "open"]
        if open_alerts:
            _add(
                f"{len(open_alerts)} open performance alerts",
                f"{len(open_alerts)} stores or employees have unresolved performance alerts in the system.",
                "HIGH", "ATTENDANCE_ISSUE", "ATTENDANCE", len(open_alerts),
                "/admin/attendance",
                "Review and resolve open alerts. Send notifications where needed.",
            )

    # ── COURSE_PENDING insights ────────────────────────────────────────────────
    course_progress = read_json("course_progress.json") or []
    pending_courses = [c for c in course_progress if c.get("status") in ("not_started", "in_progress")]
    if pending_courses:
        _add(
            f"{len(pending_courses)} course assignments pending completion",
            f"{len(pending_courses)} staff have incomplete or not-started course assignments.",
            "LOW", "COURSE_PENDING", "COURSES", len(pending_courses),
            "/admin/courses?tab=pending",
            "Send reminders to employees. Check if course deadlines have passed.",
        )

    # Sort: CRITICAL first, then HIGH, MEDIUM, LOW
    order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    insights.sort(key=lambda x: order.get(x["severity"], 4))
    return insights


@router.get("/admin/insights-actions")
async def get_insights_actions(admin=Depends(get_current_admin)):
    return _generate_insights()


@router.post("/admin/insights-actions/generate")
async def generate_insights(admin=Depends(get_current_admin)):
    return {"insights": _generate_insights(), "generated_at": __import__("datetime").datetime.utcnow().isoformat()}


@router.put("/admin/insights-actions/{insight_id}/resolve")
async def resolve_insight(insight_id: str, admin=Depends(get_current_admin)):
    return {"id": insight_id, "status": "RESOLVED", "resolved_at": __import__("datetime").datetime.utcnow().isoformat()}


@router.put("/admin/insights-actions/{insight_id}/assign")
async def assign_insight(insight_id: str, admin=Depends(get_current_admin)):
    return {"id": insight_id, "status": "ASSIGNED"}
