from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json
from app.services.admin_store_conversion_service import _build_from_incentives

REPORT_TYPES = [
    {"report_type": "attendance_report", "title": "Attendance Report", "description": "Employee check-in, check-out, geofence and attendance sessions."},
    {"report_type": "target_report", "title": "Target Report", "description": "Employee and store-wise target achievement."},
    {"report_type": "course_report", "title": "Course Report", "description": "Courses, attempts, pass/fail and learning progress."},
    {"report_type": "checklist_report", "title": "Checklist Report", "description": "Checklist templates, submissions and compliance."},
    {"report_type": "incentive_report", "title": "Incentive Report", "description": "Employee incentives, approvals and payouts."},
    {"report_type": "store_conversion_report", "title": "Store Conversion Report", "description": "Store conversion, sales, orders, leads and target achievement."},
    {"report_type": "employee_report", "title": "Employee Report", "description": "Employees, managers, departments and store mapping."},
    {"report_type": "store_report", "title": "Store Report", "description": "Store master data, location and geofence radius."},
]

_VALID_TYPES = {r["report_type"] for r in REPORT_TYPES}


def _now_iso() -> str:
    return datetime.utcnow().isoformat()


def _current_period() -> str:
    today = date.today()
    return f"{today.year}-{today.month:02d}"


def _ts_id() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def _pct(num: float, den: float) -> float:
    return round(num / den * 100, 2) if den else 0.0


def _filter(rows: list[dict], payload: dict) -> list[dict]:
    period_key = payload.get("period_key")
    date_val = payload.get("date")
    month = payload.get("month")
    store_code = payload.get("store_code")
    staff_id = payload.get("staff_id")
    employee_code = payload.get("employee_code")
    department = payload.get("department")

    def _date_str(row: dict) -> str:
        return str(
            row.get("period_key") or row.get("attendance_date") or
            row.get("assigned_date") or row.get("submitted_at") or
            row.get("created_at") or ""
        )

    if period_key:
        rows = [r for r in rows if str(r.get("period_key") or "").startswith(period_key)]
    if date_val:
        rows = [r for r in rows if date_val in _date_str(r)]
    if month:
        rows = [r for r in rows if _date_str(r).startswith(month)]
    if store_code:
        rows = [r for r in rows if str(r.get("store_code") or "") == str(store_code)]
    if staff_id:
        rows = [r for r in rows if r.get("staff_id") == staff_id]
    if employee_code:
        rows = [r for r in rows if str(r.get("employee_code") or "") == str(employee_code)]
    if department:
        rows = [r for r in rows if r.get("department") == department]

    return rows


def _safe_user(user: dict) -> dict:
    d = dict(user)
    d.pop("password", None)
    return d


def _get_rows(payload: dict) -> list[dict]:
    report_type = payload.get("report_type")
    if report_type not in _VALID_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid report_type. Valid: {sorted(_VALID_TYPES)}")

    period_key = payload.get("period_key") or payload.get("month") or _current_period()

    if report_type == "attendance_report":
        rows = read_json("attendance_sessions.json")
        return _filter(rows, payload)

    if report_type == "target_report":
        # employee_targets.json may be empty — fall back to incentives which have computed achieved amounts
        rows = read_json("employee_targets.json")
        if not rows:
            rows = read_json("employee_incentives.json")
        return _filter(rows, payload)

    if report_type == "course_report":
        courses = read_json("courses.json")
        attempts = read_json("course_attempts.json")
        attempt_map: dict = {}
        for a in attempts:
            cid = a.get("course_id")
            attempt_map.setdefault(cid, []).append(a)
        result = []
        for c in courses:
            cid = c.get("id")
            related = attempt_map.get(cid, [])
            completed = [a for a in related if a.get("status") == "completed"]
            passed = [a for a in completed if a.get("result") == "pass"]
            avg = round(sum(float(a.get("percentage") or 0) for a in completed) / len(completed), 2) if completed else 0
            result.append({**c, "attempt_count": len(related), "completed_count": len(completed),
                           "passed_count": len(passed), "pass_rate": _pct(len(passed), len(completed)), "average_score": avg})
        return _filter(result, payload)

    if report_type == "checklist_report":
        rows = read_json("checklist_assignments.json")
        return _filter(rows, payload)

    if report_type == "incentive_report":
        rows = read_json("employee_incentives.json")
        return _filter(rows, payload)

    if report_type == "store_conversion_report":
        stored = [r for r in read_json("store_conversions.json") if r.get("period_key") == period_key]
        rows = stored if stored else _build_from_incentives(period_key)
        return _filter(rows, payload)

    if report_type == "employee_report":
        users = [_safe_user(u) for u in read_json("users.json") if u.get("role") in ("STAFF", "MANAGER")]
        return _filter(users, payload)

    if report_type == "store_report":
        return read_json("stores.json")

    return []


def _summary(rows: list[dict]) -> dict:
    total_sales = sum(float(r.get("sales_amount") or r.get("achieved_amount") or 0) for r in rows)
    total_target = sum(float(r.get("target_amount") or 0) for r in rows)
    total_incentive = sum(float(r.get("total_incentive") or 0) for r in rows)
    return {
        "record_count": len(rows),
        "store_count": len({str(r.get("store_code")) for r in rows if r.get("store_code")}),
        "employee_count": len({str(r.get("staff_id")) for r in rows if r.get("staff_id")}),
        "total_sales_amount": round(total_sales, 2),
        "total_target_amount": round(total_target, 2),
        "achievement_percentage": _pct(total_sales, total_target),
        "total_incentive_amount": round(total_incentive, 2),
    }


def get_report_types() -> dict:
    return {"count": len(REPORT_TYPES), "report_types": REPORT_TYPES}


def generate_report(admin: dict, payload: dict) -> dict:
    rows = _get_rows(payload)
    summary = _summary(rows)

    report_type = payload.get("report_type")
    title = next((r["title"] for r in REPORT_TYPES if r["report_type"] == report_type), report_type)

    log = {
        "id": f"report-download-{report_type}-{_ts_id()}",
        "report_type": report_type,
        "report_title": title,
        "period_key": payload.get("period_key"),
        "month": payload.get("month"),
        "store_code": payload.get("store_code"),
        "department": payload.get("department"),
        "format": payload.get("format") or "json",
        "downloaded_by": admin.get("id"),
        "downloaded_by_name": admin.get("full_name"),
        "downloaded_at": _now_iso(),
        "record_count": len(rows),
    }
    downloads = read_json("report_downloads.json")
    downloads.append(log)
    write_json("report_downloads.json", downloads)

    return {"report_type": report_type, "filters": payload, "summary": summary, "download_log": log, "rows": rows}


def get_download_logs() -> dict:
    rows = read_json("report_downloads.json")
    rows.sort(key=lambda r: r.get("downloaded_at") or "", reverse=True)
    return {"count": len(rows), "downloads": rows}


def get_report_summary() -> dict:
    downloads = read_json("report_downloads.json")

    def _count_by(key: str) -> dict:
        out: dict = {}
        for d in downloads:
            v = d.get(key) or "Unknown"
            out[v] = out.get(v, 0) + 1
        return out

    return {
        "total_downloads": len(downloads),
        "by_report_type": _count_by("report_type"),
        "by_format": _count_by("format"),
        "latest_download": downloads[0] if downloads else None,
    }
