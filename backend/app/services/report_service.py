from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


REPORT_TYPES = [
    {"report_type": "attendance_report", "title": "Attendance Report", "description": "Check-in, check-out, geofence attendance and monthly attendance summary."},
    {"report_type": "target_report", "title": "Target Report", "description": "Employee target, achievement, shortfall and target progress."},
    {"report_type": "course_report", "title": "Course Report", "description": "Course completion, pass/fail, leaderboard and certificates."},
    {"report_type": "assignment_report", "title": "Assignment Report", "description": "Role-based assignment status, submission and review."},
    {"report_type": "checklist_report", "title": "Checklist Report", "description": "Checklist compliance, submissions, corrections and reviews."},
    {"report_type": "task_report", "title": "Task Report", "description": "Manager tasks, staff updates, SLA and overdue status."},
    {"report_type": "skill_matrix_report", "title": "Skill Matrix Report", "description": "Employee skills, weak skills, coaching needs and improvement."},
    {"report_type": "coaching_report", "title": "Coaching Report", "description": "Coaching plans, sessions and outcomes."},
    {"report_type": "award_report", "title": "Awards Report", "description": "Awards, badges, points and leaderboard."},
    {"report_type": "certificate_report", "title": "Certificate Report", "description": "Issued, revoked and verified certificates."},
    {"report_type": "incentive_report", "title": "Incentive Report", "description": "Employee incentive, earnings and payout summary."},
    {"report_type": "store_performance_report", "title": "Store Performance Report", "description": "Store-level performance across attendance, targets, courses and operations."},
    {"report_type": "employee_performance_report", "title": "Employee Performance Report", "description": "Employee-level complete monthly performance."},
    {"report_type": "manager_action_report", "title": "Manager Action Report", "description": "Manager task creation, reviews, approvals, coaching and actions."},
    {"report_type": "festival_readiness_report", "title": "Festival Readiness Report", "description": "Festival preparation, checklist readiness and campaign actions."},
]

_STORE_SCOPED = {"attendance_report", "target_report", "course_report", "assignment_report", "checklist_report", "task_report", "skill_matrix_report", "coaching_report", "award_report", "certificate_report", "incentive_report", "store_performance_report", "employee_performance_report", "manager_action_report"}

_FILE_MAP: dict[str, list[str]] = {
    "attendance_report": ["attendance_sessions.json"],
    "target_report": ["daily_targets.json"],
    "course_report": ["course_progress.json", "course_results.json"],
    "assignment_report": ["assignment_instances.json", "assignment_submissions.json"],
    "checklist_report": ["checklist_assignments.json", "checklist_submissions.json"],
    "task_report": ["manager_tasks.json"],
    "skill_matrix_report": ["employee_skill_matrix.json"],
    "coaching_report": ["coaching_plans.json"],
    "award_report": ["employee_awards.json"],
    "certificate_report": ["certificates.json"],
    "incentive_report": ["employee_incentives.json"],
    "store_performance_report": ["insight_snapshots.json"],
    "employee_performance_report": ["insight_snapshots.json"],
    "manager_action_report": ["manager_actions.json"],
    "festival_readiness_report": ["festival_readiness_tasks.json"],
}


def _now() -> str:
    return datetime.utcnow().isoformat()


def _ts_id() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def _read_downloads() -> list[dict]:
    return read_json("report_downloads.json") or []


def _save_downloads(data: list[dict]) -> None:
    write_json("report_downloads.json", data)


def _filter_rows(rows: list[dict], payload: dict) -> list[dict]:
    period_key = payload.get("period_key")
    store_code = payload.get("store_code")
    staff_id = payload.get("staff_id")
    manager_id = payload.get("manager_id")
    department = payload.get("department")

    if period_key:
        date_fields = ["period_key", "target_date", "attendance_date", "issued_at", "created_at", "updated_at", "assigned_date"]
        rows = [r for r in rows if any(period_key in str(r.get(f) or "") for f in date_fields)]
    if store_code:
        rows = [r for r in rows if str(r.get("store_code") or "") == str(store_code)]
    if staff_id:
        rows = [r for r in rows if r.get("staff_id") == staff_id]
    if manager_id:
        rows = [r for r in rows if r.get("manager_id") == manager_id]
    if department:
        rows = [r for r in rows if r.get("department") == department]
    return rows


def get_report_types() -> dict:
    return {"count": len(REPORT_TYPES), "report_types": REPORT_TYPES}


def _load_rows(report_type: str) -> list[dict]:
    files = _FILE_MAP.get(report_type, [])
    rows: list[dict] = []
    for f in files:
        try:
            rows.extend(read_json(f) or [])
        except Exception:
            pass
    return rows


def _log_download(user: dict, payload: dict, record_count: int) -> dict:
    downloads = _read_downloads()
    report_type = payload.get("report_type", "")
    title = next((t["title"] for t in REPORT_TYPES if t["report_type"] == report_type), report_type)
    entry = {
        "id": f"report-download-{report_type}-{_ts_id()}",
        "report_type": report_type,
        "report_title": title,
        "period_key": payload.get("period_key"),
        "store_code": payload.get("store_code"),
        "staff_id": payload.get("staff_id"),
        "manager_id": payload.get("manager_id"),
        "format": payload.get("format") or "json",
        "downloaded_by": user.get("id"),
        "downloaded_by_name": user.get("full_name"),
        "downloaded_by_role": user.get("role"),
        "downloaded_at": _now(),
        "record_count": record_count,
    }
    downloads.append(entry)
    _save_downloads(downloads)
    return entry


def generate_report(user: dict, payload: dict) -> dict:
    report_type = payload.get("report_type", "")
    if not any(t["report_type"] == report_type for t in REPORT_TYPES):
        raise HTTPException(status_code=400, detail=f"Unknown report type: {report_type}")

    rows = _filter_rows(_load_rows(report_type), payload)
    log = _log_download(user, payload, len(rows))

    stores = len({str(r.get("store_code")) for r in rows if r.get("store_code")})
    employees = len({str(r.get("staff_id") or r.get("employee_code")) for r in rows if (r.get("staff_id") or r.get("employee_code"))})

    return {
        "report_type": report_type,
        "filters": payload,
        "summary": {"record_count": len(rows), "stores": stores, "employees": employees},
        "download_log": log,
        "rows": rows,
    }


def get_download_logs(user: Optional[dict] = None) -> dict:
    rows = _read_downloads()
    if user and user.get("role") not in ("ADMIN", None):
        rows = [r for r in rows if r.get("downloaded_by") == user.get("id")]
    rows.sort(key=lambda r: r.get("downloaded_at") or "", reverse=True)
    return {"count": len(rows), "downloads": rows}


def get_report_summary() -> dict:
    downloads = _read_downloads()

    def _count_by(key: str) -> dict:
        out: dict[str, int] = {}
        for d in downloads:
            v = str(d.get(key) or "unknown")
            out[v] = out.get(v, 0) + 1
        return out

    return {
        "total_downloads": len(downloads),
        "by_report_type": _count_by("report_type"),
        "by_format": _count_by("format"),
        "by_role": _count_by("downloaded_by_role"),
    }


# needed for type hint in get_download_logs above
from typing import Optional  # noqa: E402
