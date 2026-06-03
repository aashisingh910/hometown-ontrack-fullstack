from __future__ import annotations

from collections import defaultdict
from datetime import date

from app.core.json_store import read_json


def today_iso() -> str:
    return date.today().isoformat()


def current_month() -> str:
    return date.today().strftime("%Y-%m")


def safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except Exception:
        return default


def safe_int(value, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(value)
    except Exception:
        return default


def format_rupees(value: float) -> str:
    value = safe_float(value)
    if value >= 10_000_000:
        return f"₹{round(value / 10_000_000, 2)}Cr"
    if value >= 100_000:
        return f"₹{round(value / 100_000, 2)}L"
    return f"₹{round(value):,}"


def get_staff_users(users: list[dict]) -> list[dict]:
    return [u for u in users if u.get("role") == "STAFF" and u.get("status") == "active"]


def get_manager_users(users: list[dict]) -> list[dict]:
    return [u for u in users if u.get("role") == "MANAGER" and u.get("status") == "active"]


def normalize_target_value(record: dict) -> float:
    for key in ("target_value_rupees", "monthly_target_rupees", "target_amount"):
        if record.get(key) is not None:
            return safe_float(record[key])
    for key in ("target_value", "monthly_target"):
        if record.get(key) is not None:
            v = safe_float(record[key])
            return v * 100_000 if v < 1000 else v
    return 0.0


def normalize_achievement_value(record: dict) -> float:
    for key in ("achieved_value_rupees", "achieved_rupees", "achievement_amount"):
        if record.get(key) is not None:
            return safe_float(record[key])
    if record.get("achieved_value") is not None:
        v = safe_float(record["achieved_value"])
        return v * 100_000 if v < 1000 else v
    return 0.0


def get_dashboard_data() -> dict:
    users = read_json("users.json")
    stores = read_json("stores.json")
    monthly_targets = read_json("monthly_targets.json")
    daily_targets = read_json("daily_targets.json")
    weekly_offs = read_json("weekly_offs.json")
    leave_requests = read_json("leave_requests.json")
    attendance_sessions = read_json("attendance_sessions.json")
    courses = read_json("courses.json")
    course_results = read_json("course_results.json")
    awards = read_json("awards.json")
    certificates = read_json("certificates.json")
    incentives = read_json("employee_incentives.json")
    audit_logs = read_json("audit_logs.json")

    today = today_iso()
    month = current_month()

    staff_users = get_staff_users(users)
    manager_users = get_manager_users(users)

    active_stores = [
        s for s in stores
        if s.get("status") in (None, "active", "needs_coordinate_verification")
    ]

    verified_geofence_stores = [
        s for s in active_stores
        if s.get("latitude") is not None
        and s.get("longitude") is not None
        and safe_int(s.get("geofence_radius_meters")) == 200
    ]

    # ── Attendance summary ────────────────────────────────────────────────────
    today_sessions = [
        s for s in attendance_sessions
        if str(s.get("attendance_date") or s.get("date") or "").startswith(today)
        or str(s.get("check_in_time") or "").startswith(today)
    ]

    checked_in_staff_ids = {
        s.get("staff_id") for s in today_sessions if s.get("check_in_time")
    }

    open_sessions = [
        s for s in today_sessions
        if s.get("check_in_time") and not s.get("check_out_time")
    ]

    weekly_off_staff_ids = {
        item.get("staff_id")
        for item in weekly_offs
        if item.get("off_date") == today
        or (item.get("target_date") == today and item.get("is_weekly_off"))
        if item.get("staff_id")
    }

    leave_staff_ids = {
        item.get("staff_id")
        for item in leave_requests
        if item.get("status") in ("approved", "pending", None)
        and (
            item.get("leave_date") == today
            or item.get("date") == today
            or (
                item.get("from_date")
                and item.get("to_date")
                and item.get("from_date") <= today <= item.get("to_date")
            )
        )
        if item.get("staff_id")
    }

    present_count = len(checked_in_staff_ids)
    weekly_off_count = len(weekly_off_staff_ids)
    leave_count = len(leave_staff_ids)
    absent_count = max(len(staff_users) - present_count - weekly_off_count - leave_count, 0)

    outside_geofence_count = len([
        s for s in today_sessions
        if s.get("is_inside_geofence") is False or s.get("geofence_status") == "outside"
    ])

    attendance_summary = {
        "date": today,
        "total_staff": len(staff_users),
        "present": present_count,
        "absent": absent_count,
        "weekly_off": weekly_off_count,
        "leave": leave_count,
        "open_sessions": len(open_sessions),
        "today_sessions": len(today_sessions),
        "outside_geofence_count": outside_geofence_count,
        "attendance_percentage": round((present_count / len(staff_users)) * 100, 2) if staff_users else 0,
    }

    # ── Target summary ────────────────────────────────────────────────────────
    current_month_targets = [
        t for t in monthly_targets
        if str(t.get("month") or "").startswith(month)
        or str(t.get("target_month") or "").startswith(month)
    ] or monthly_targets  # fall back to all if no current-month match

    total_target = sum(normalize_target_value(t) for t in current_month_targets)
    total_achieved = sum(normalize_achievement_value(t) for t in current_month_targets)
    shortfall = max(total_target - total_achieved, 0)
    achievement_percentage = round((total_achieved / total_target) * 100, 2) if total_target else 0

    today_targets = [t for t in daily_targets if t.get("target_date") == today]
    today_target_value = sum(normalize_target_value(t) for t in today_targets)
    today_achieved_value = sum(normalize_achievement_value(t) for t in today_targets)

    target_summary = {
        "month": month,
        "monthly_target": total_target,
        "monthly_target_display": format_rupees(total_target),
        "monthly_achieved": total_achieved,
        "monthly_achieved_display": format_rupees(total_achieved),
        "monthly_shortfall": shortfall,
        "monthly_shortfall_display": format_rupees(shortfall),
        "achievement_percentage": achievement_percentage,
        "today_target": today_target_value,
        "today_target_display": format_rupees(today_target_value),
        "today_achieved": today_achieved_value,
        "today_achieved_display": format_rupees(today_achieved_value),
        "target_records": len(current_month_targets),
        "daily_target_records": len(daily_targets),
    }

    # ── Store performance ─────────────────────────────────────────────────────
    store_target_map: dict[str, float] = defaultdict(float)
    store_achieved_map: dict[str, float] = defaultdict(float)
    store_staff_count: dict[str, int] = defaultdict(int)
    store_attendance_count: dict[str, int] = defaultdict(int)

    for staff in staff_users:
        store_staff_count[str(staff.get("store_code") or "UNKNOWN")] += 1

    for sid in checked_in_staff_ids:
        staff = next((s for s in staff_users if s.get("id") == sid), None)
        if staff:
            store_attendance_count[str(staff.get("store_code") or "UNKNOWN")] += 1

    for t in current_month_targets:
        sc = str(t.get("store_code") or "UNKNOWN")
        store_target_map[sc] += normalize_target_value(t)
        store_achieved_map[sc] += normalize_achievement_value(t)

    store_performance = []
    for store in active_stores:
        sc = str(store.get("store_code") or "UNKNOWN")
        tv = store_target_map.get(sc, 0)
        av = store_achieved_map.get(sc, 0)
        pct = round((av / tv) * 100, 2) if tv else 0
        mgr = next((m for m in manager_users if str(m.get("store_code")) == sc), None)
        sc_count = store_staff_count.get(sc, 0)
        present_sc = store_attendance_count.get(sc, 0)
        store_performance.append({
            "store_id": store.get("id"),
            "store_code": sc,
            "store_name": store.get("store_name"),
            "city": store.get("city"),
            "state": store.get("state"),
            "zone": store.get("zone"),
            "manager_id": mgr.get("id") if mgr else None,
            "manager_name": mgr.get("full_name") if mgr else None,
            "staff_count": sc_count,
            "present_today": present_sc,
            "attendance_percentage": round((present_sc / sc_count) * 100, 2) if sc_count else 0,
            "monthly_target": tv,
            "monthly_target_display": format_rupees(tv),
            "monthly_achieved": av,
            "monthly_achieved_display": format_rupees(av),
            "achievement_percentage": pct,
            "status": (
                "excellent" if pct >= 100
                else "good" if pct >= 80
                else "risk" if pct >= 60
                else "critical"
            ),
        })

    store_performance.sort(key=lambda x: x.get("achievement_percentage", 0), reverse=True)

    # ── Department performance ────────────────────────────────────────────────
    dept_staff_count: dict[str, int] = defaultdict(int)
    dept_target_map: dict[str, float] = defaultdict(float)
    dept_achieved_map: dict[str, float] = defaultdict(float)

    staff_dept_by_id = {s.get("id"): s.get("department") or "UNKNOWN" for s in staff_users}
    staff_dept_by_code = {
        str(s.get("employee_code")): s.get("department") or "UNKNOWN"
        for s in staff_users
    }

    for s in staff_users:
        dept_staff_count[s.get("department") or "UNKNOWN"] += 1

    for t in current_month_targets:
        dept = (
            t.get("department")
            or staff_dept_by_id.get(t.get("staff_id"))
            or staff_dept_by_code.get(str(t.get("employee_code")))
            or "UNKNOWN"
        )
        dept_target_map[dept] += normalize_target_value(t)
        dept_achieved_map[dept] += normalize_achievement_value(t)

    all_departments = set(dept_staff_count) | set(dept_target_map)
    department_performance = []
    for dept in sorted(all_departments):
        tv = dept_target_map.get(dept, 0)
        av = dept_achieved_map.get(dept, 0)
        department_performance.append({
            "department": dept,
            "staff_count": dept_staff_count.get(dept, 0),
            "monthly_target": tv,
            "monthly_target_display": format_rupees(tv),
            "monthly_achieved": av,
            "monthly_achieved_display": format_rupees(av),
            "achievement_percentage": round((av / tv) * 100, 2) if tv else 0,
        })

    # ── Manager summary ───────────────────────────────────────────────────────
    manager_summary = []
    for mgr in manager_users:
        sc = str(mgr.get("store_code") or "")
        tc = store_staff_count.get(sc, 0)
        pt = store_attendance_count.get(sc, 0)
        tv = store_target_map.get(sc, 0)
        av = store_achieved_map.get(sc, 0)
        manager_summary.append({
            "manager_id": mgr.get("id"),
            "manager_name": mgr.get("full_name"),
            "manager_email": mgr.get("email"),
            "store_code": sc,
            "store_name": mgr.get("store_name"),
            "team_count": tc,
            "present_today": pt,
            "attendance_percentage": round((pt / tc) * 100, 2) if tc else 0,
            "store_target": tv,
            "store_target_display": format_rupees(tv),
            "store_achieved": av,
            "store_achieved_display": format_rupees(av),
            "achievement_percentage": round((av / tv) * 100, 2) if tv else 0,
            "pending_actions": 0,
        })

    # ── Employee summary ──────────────────────────────────────────────────────
    dept_counts: dict[str, int] = defaultdict(int)
    role_counts: dict[str, int] = defaultdict(int)
    for s in staff_users:
        dept_counts[s.get("department") or "UNKNOWN"] += 1
        role_counts[s.get("role_key") or "unknown"] += 1

    mapped = [s for s in staff_users if s.get("store_code") and s.get("manager_id")]
    employee_summary = {
        "total_employees": len(staff_users),
        "department_counts": dict(dept_counts),
        "role_counts": dict(role_counts),
        "mapped_employees": len(mapped),
        "unmapped_employees": len(staff_users) - len(mapped),
    }

    # ── LMS summary ───────────────────────────────────────────────────────────
    passed = [r for r in course_results if str(r.get("status") or r.get("pass_fail") or "").lower() == "pass"]
    failed = [r for r in course_results if str(r.get("status") or r.get("pass_fail") or "").lower() == "fail"]
    total_attempts = len(course_results)
    lms_summary = {
        "total_courses": len(courses),
        "total_attempts": total_attempts,
        "passed": len(passed),
        "failed": len(failed),
        "pass_rate": round((len(passed) / total_attempts) * 100, 2) if total_attempts else 0,
        "certificates_issued": len(certificates),
        "badges_awarded": len(awards),
    }

    # ── Incentive summary ─────────────────────────────────────────────────────
    def _incentive_amount(item: dict) -> float:
        return safe_float(
            item.get("amount") or item.get("incentive_amount") or item.get("earned_amount")
        )

    total_incentive = sum(_incentive_amount(i) for i in incentives)
    approved_incentive = sum(_incentive_amount(i) for i in incentives if i.get("status") == "approved")
    pending_incentive = sum(_incentive_amount(i) for i in incentives if i.get("status") in ("pending", None))

    incentive_summary = {
        "total_records": len(incentives),
        "total_incentive": total_incentive,
        "total_incentive_display": format_rupees(total_incentive),
        "approved_incentive": approved_incentive,
        "approved_incentive_display": format_rupees(approved_incentive),
        "pending_incentive": pending_incentive,
        "pending_incentive_display": format_rupees(pending_incentive),
    }

    certificate_summary = {
        "total_certificates": len(certificates),
        "total_awards": len(awards),
        "latest_certificates": certificates[-5:],
        "latest_awards": awards[-5:],
    }

    # ── Alerts ────────────────────────────────────────────────────────────────
    pending_leaves = [lr for lr in leave_requests if lr.get("status") in ("pending", None)]
    alerts = []

    if employee_summary["unmapped_employees"] > 0:
        alerts.append({
            "id": "alert-unmapped-employees",
            "severity": "critical",
            "title": "Unmapped employees found",
            "description": f"{employee_summary['unmapped_employees']} employees are missing store or manager mapping.",
            "module": "employees",
            "action_route": "/admin/team-mapping",
        })

    if len(verified_geofence_stores) < len(active_stores):
        alerts.append({
            "id": "alert-store-geofence",
            "severity": "warning",
            "title": "Store coordinates need verification",
            "description": f"{len(active_stores) - len(verified_geofence_stores)} stores may be missing valid geofence coordinates.",
            "module": "stores",
            "action_route": "/admin/stores",
        })

    if attendance_summary["attendance_percentage"] < 70 and staff_users:
        alerts.append({
            "id": "alert-low-attendance",
            "severity": "warning",
            "title": "Low attendance today",
            "description": f"Attendance is {attendance_summary['attendance_percentage']}% today.",
            "module": "attendance",
            "action_route": "/admin/attendance",
        })

    if achievement_percentage < 60 and total_target > 0:
        alerts.append({
            "id": "alert-low-target",
            "severity": "critical",
            "title": "Monthly target achievement is low",
            "description": f"Current achievement is {achievement_percentage}% against monthly target.",
            "module": "targets",
            "action_route": "/admin/targets",
        })

    if pending_leaves:
        alerts.append({
            "id": "alert-pending-leaves",
            "severity": "info",
            "title": "Pending leave requests",
            "description": f"{len(pending_leaves)} leave requests are pending approval.",
            "module": "leave",
            "action_route": "/admin/leave-approvals",
        })

    # ── Charts ────────────────────────────────────────────────────────────────
    charts = {
        "store_target_bar": [
            {
                "store_code": s["store_code"],
                "store_name": s["store_name"],
                "target": s["monthly_target"],
                "achieved": s["monthly_achieved"],
                "achievement_percentage": s["achievement_percentage"],
            }
            for s in store_performance
        ],
        "department_donut": [
            {
                "department": d["department"],
                "staff_count": d["staff_count"],
                "target": d["monthly_target"],
                "achieved": d["monthly_achieved"],
            }
            for d in department_performance
        ],
        "attendance_cards": {
            "present": present_count,
            "absent": absent_count,
            "weekly_off": weekly_off_count,
            "leave": leave_count,
        },
        "top_stores": store_performance[:5],
        "bottom_stores": sorted(store_performance, key=lambda x: x.get("achievement_percentage", 0))[:5],
    }

    # ── Summary cards ─────────────────────────────────────────────────────────
    summary_cards = [
        {"key": "total_stores", "title": "Total Stores", "value": len(stores),
         "subtitle": f"{len(active_stores)} active", "status": "neutral"},
        {"key": "total_managers", "title": "Total Managers", "value": len(manager_users),
         "subtitle": "Active store managers", "status": "neutral"},
        {"key": "total_employees", "title": "Total Employees", "value": len(staff_users),
         "subtitle": f"{employee_summary['mapped_employees']} mapped",
         "status": "good" if employee_summary["unmapped_employees"] == 0 else "warning"},
        {"key": "present_today", "title": "Present Today", "value": present_count,
         "subtitle": f"{attendance_summary['attendance_percentage']}% attendance",
         "status": "good" if attendance_summary["attendance_percentage"] >= 80 else "warning"},
        {"key": "weekly_off_today", "title": "Weekly Off Today", "value": weekly_off_count,
         "subtitle": "On weekly off today", "status": "neutral"},
        {"key": "monthly_target", "title": "Monthly Target",
         "value": target_summary["monthly_target_display"],
         "subtitle": f"Achievement {achievement_percentage}%",
         "status": "good" if achievement_percentage >= 80 else "warning"},
        {"key": "monthly_shortfall", "title": "Monthly Shortfall",
         "value": target_summary["monthly_shortfall_display"],
         "subtitle": "Target gap",
         "status": "good" if shortfall <= 0 else "warning"},
        {"key": "pending_leaves", "title": "Pending Leaves", "value": len(pending_leaves),
         "subtitle": "Awaiting action",
         "status": "good" if not pending_leaves else "warning"},
        {"key": "courses", "title": "Courses", "value": len(courses),
         "subtitle": f"{total_attempts} attempts", "status": "neutral"},
        {"key": "certificates", "title": "Certificates", "value": len(certificates),
         "subtitle": "Issued certificates", "status": "neutral"},
        {"key": "incentives", "title": "Incentives",
         "value": incentive_summary["total_incentive_display"],
         "subtitle": "Total incentive value", "status": "neutral"},
        {"key": "alerts", "title": "Alerts", "value": len(alerts),
         "subtitle": "Actionable alerts",
         "status": "good" if not alerts else "warning"},
    ]

    return {
        "summary_cards": summary_cards,
        "attendance_summary": attendance_summary,
        "target_summary": target_summary,
        "store_performance": store_performance,
        "department_performance": department_performance,
        "manager_summary": manager_summary,
        "employee_summary": employee_summary,
        "lms_summary": lms_summary,
        "incentive_summary": incentive_summary,
        "certificate_summary": certificate_summary,
        "alerts": alerts,
        "charts": charts,
        "recent_activity": audit_logs[-10:] if audit_logs else [],
    }


# ── Ontrack-specific flat endpoints ───────────────────────────────────────────

def get_ontrack_kpis() -> dict:
    data = get_dashboard_data()
    att = data["attendance_summary"]
    lms = data["lms_summary"]

    # Real store-level targets (May 2026)
    store_targets = read_json("store_targets.json")
    may_targets = [t for t in store_targets if t.get("period_id") == "2026-05"]
    total_target = sum(safe_float(t.get("target_amount")) for t in may_targets)
    total_achieved = sum(safe_float(t.get("achieved_amount")) for t in may_targets)
    shortfall = max(total_target - total_achieved, 0)
    achievement_pct = round((total_achieved / total_target) * 100, 2) if total_target else 0
    high_risk = sum(1 for t in may_targets if safe_float(t.get("achievement_percentage")) < 70)

    # Real employee counts from profiles
    profiles = read_json("employee_profiles.json")
    cls_data = read_json("employee_role_classifications.json")
    manager_roles = {"store_manager", "assistant_store_manager", "regional_manager",
                     "department_manager", "head_cashier", "warehouse_manager"}
    total_managers = sum(1 for c in cls_data if c.get("role") in manager_roles)

    # Pending incentives for May 2026
    incentives = read_json("employee_incentives.json")
    pending_incentive = sum(
        safe_float(r.get("earned_amount")) for r in incentives
        if r.get("status") == "pending" and r.get("period_id") == "2026-05"
    )

    certs = read_json("course_certificates.json")
    stores = read_json("stores.json")
    active_stores = sum(1 for s in stores if s.get("status") == "active" or s.get("active_status"))

    # Open notices count (from announcements)
    announcements = read_json("announcements.json")
    open_notices = sum(
        1 for a in announcements
        if a.get("status") in ("active", "published", "sent") or a.get("published_at")
    )

    # Pending actions (open performance alerts)
    perf_alerts = read_json("performance_alerts.json")
    pending_actions = sum(1 for a in perf_alerts if a.get("status") == "open")

    return {
        "totalStores": len(stores),
        "activeStores": active_stores,
        "totalEmployees": len(profiles),
        "totalManagers": total_managers,
        "presentToday": att.get("present") or 0,
        "absentToday": att.get("absent") or 0,
        "weeklyOffToday": att.get("weekly_off") or 0,
        "leaveToday": att.get("leave") or 0,
        "monthlyTarget": total_target,
        "monthlyAchievement": total_achieved,
        "achievementPct": achievement_pct,
        "shortfall": shortfall,
        "pendingCourseReviews": lms.get("total_attempts") or 0,
        "certificatesIssued": len(certs),
        "incentivesPayable": pending_incentive,
        "highRiskStores": high_risk,
        "openNotices": open_notices,
        "pendingActions": pending_actions,
    }


def get_ontrack_attendance_trend() -> list[dict]:
    from collections import Counter
    sessions = read_json("attendance_sessions.json")
    users = read_json("users.json")
    total_staff = sum(1 for u in users if u.get("role") == "STAFF" and u.get("status") == "active")

    dates_with_sessions: Counter = Counter()
    for s in sessions:
        d = str(s.get("attendance_date") or "")[:10]
        if d:
            dates_with_sessions[d] += 1

    sorted_dates = sorted(dates_with_sessions.keys())[-14:]
    result = []
    for i, d in enumerate(sorted_dates):
        present = dates_with_sessions[d]
        absent = max(total_staff - present, 0)
        result.append({"day": f"D{i + 1}", "date": d, "present": present, "absent": absent})
    return result


def get_ontrack_dept_performance() -> list[dict]:
    # Use employee_targets.json which has department field (floor staff only)
    emp_targets = read_json("employee_targets.json")
    may_targets = [t for t in emp_targets if t.get("period_id") == "2026-05"]
    dept_target: dict = {}
    dept_achieved: dict = {}
    for r in may_targets:
        dept = r.get("department") or "Other"
        dept_target[dept] = dept_target.get(dept, 0) + safe_float(r.get("target_amount"))
        dept_achieved[dept] = dept_achieved.get(dept, 0) + safe_float(r.get("achieved_amount"))
    return [
        {
            "name": dept,
            "target": round(dept_target.get(dept, 0)),
            "value": round(val),
            "achievement_pct": round(val / dept_target[dept] * 100, 1) if dept_target.get(dept) else 0,
        }
        for dept, val in sorted(dept_achieved.items(), key=lambda x: -x[1])
    ]


def get_ontrack_store_performance() -> list[dict]:
    # Use store_targets.json (May 2026) — real store-level targets and achievement
    store_targets = read_json("store_targets.json")
    may_targets = [t for t in store_targets if t.get("period_id") == "2026-05"]
    return [
        {
            "name": t.get("city") or t.get("store_name", ""),
            "store_name": t.get("store_name", ""),
            "site_code": t.get("site_code", ""),
            "zone": t.get("zone", ""),
            "target": round(safe_float(t.get("target_amount")) / 100000, 1),
            "achievement": round(safe_float(t.get("achieved_amount")) / 100000, 1),
            "achievement_percentage": safe_float(t.get("achievement_percentage")),
            "status": t.get("status", ""),
        }
        for t in sorted(may_targets, key=lambda x: -safe_float(x.get("achievement_percentage")))
    ]


def get_ontrack_sales_trend() -> list[dict]:
    # Use monthly_targets.json for real historical data
    monthly = read_json("monthly_targets.json")
    period_label_map = {r["period_id"]: r for r in monthly}

    PERIOD_DISPLAY = {
        "2025-12": "Dec 25", "2026-01": "Jan 26", "2026-02": "Feb 26",
        "2026-03": "Mar 26", "2026-04": "Apr 26", "2026-05": "May 26",
    }
    result = []
    for pid, label in PERIOD_DISPLAY.items():
        row = period_label_map.get(pid, {})
        result.append({
            "month": label,
            "target": safe_int(row.get("total_store_target", 0)),
            "sales":  safe_int(row.get("total_achieved", 0)),
            "achievement_pct": safe_float(row.get("achievement_percentage", 0)),
        })
    return result


def get_ontrack_leads_trend() -> list[dict]:
    """Estimated leads from store conversion data."""
    from app.services.admin_store_conversion_service import list_store_conversions
    from datetime import date
    period_key = f"{date.today().year}-{date.today().month:02d}"
    stores = list_store_conversions(period_key=period_key)
    total_leads = sum(int(s.get("leads") or 0) for s in stores)
    total_orders = sum(int(s.get("orders_count") or 0) for s in stores)
    daily_leads = max(round(total_leads / 14), 1)
    daily_orders = max(round(total_orders / 14), 1)
    import math
    return [
        {
            "day": f"D{i + 1}",
            "leads": max(1, daily_leads + round(math.sin(i) * daily_leads * 0.2)),
            "converted": max(0, daily_orders + round(math.cos(i) * daily_orders * 0.2)),
        }
        for i in range(14)
    ]


def get_ontrack_zone_mix() -> list[dict]:
    # Use stores.json (zone field) + May 2026 targets for zone-wise achievement
    stores = read_json("stores.json")
    store_targets = read_json("store_targets.json")
    may_targets = {t["site_code"]: t for t in store_targets if t.get("period_id") == "2026-05"}

    zone_stores: dict = {}
    zone_target: dict = {}
    zone_achieved: dict = {}
    for s in stores:
        z = s.get("zone") or s.get("region") or "Unknown"
        sc = s.get("site_code", "")
        zone_stores[z] = zone_stores.get(z, 0) + 1
        t = may_targets.get(sc, {})
        zone_target[z]   = zone_target.get(z, 0)   + safe_float(t.get("target_amount", 0))
        zone_achieved[z] = zone_achieved.get(z, 0) + safe_float(t.get("achieved_amount", 0))

    return [
        {
            "name": z,
            "stores": zone_stores[z],
            "target": round(zone_target.get(z, 0)),
            "achieved": round(zone_achieved.get(z, 0)),
            "achievement_pct": round(zone_achieved[z] / zone_target[z] * 100, 1)
            if zone_target.get(z) else 0,
            "value": zone_stores[z],
        }
        for z in sorted(zone_stores.keys())
    ]


def get_ontrack_store_health() -> list[dict]:
    """Returns store-level health cards with staff, attendance, achievement, and open issues."""
    stores = read_json("stores.json")
    store_targets = read_json("store_targets.json")
    users = read_json("users.json")
    performance_alerts = read_json("performance_alerts.json")
    attendance_sessions = read_json("attendance_sessions.json")

    from app.services.admin_dashboard_service import today_iso, safe_float, safe_int
    today = today_iso()

    may_targets = {t.get("site_code", ""): t for t in store_targets if t.get("period_id") == "2026-05"}

    staff_by_store: dict = {}
    for u in users:
        if u.get("role") == "STAFF" and u.get("status") == "active":
            sc = str(u.get("store_code") or u.get("site_code") or "")
            staff_by_store[sc] = staff_by_store.get(sc, 0) + 1

    managers_by_store: dict = {}
    for u in users:
        if u.get("role") == "MANAGER" and u.get("status") == "active":
            sc = str(u.get("store_code") or u.get("site_code") or "")
            managers_by_store[sc] = u.get("full_name") or u.get("name") or ""

    today_present: dict = {}
    for s in attendance_sessions:
        d = str(s.get("attendance_date") or s.get("check_in_time") or "")[:10]
        if d == today and s.get("check_in_time"):
            sc = str(s.get("store_code") or s.get("site_code") or "")
            today_present[sc] = today_present.get(sc, 0) + 1

    open_issues_by_store: dict = {}
    for a in performance_alerts:
        if a.get("status") == "open":
            eid = str(a.get("entity_id") or "")
            open_issues_by_store[eid] = open_issues_by_store.get(eid, 0) + 1

    result = []
    for store in stores:
        sc = str(store.get("site_code") or store.get("store_code") or "")
        t = may_targets.get(sc, {})
        target_amt = safe_float(t.get("target_amount"))
        achieved_amt = safe_float(t.get("achieved_amount"))
        ach_pct = safe_float(t.get("achievement_percentage"))
        total_staff = staff_by_store.get(sc, 0)
        present = today_present.get(sc, 0)
        open_issues = open_issues_by_store.get(sc, 0) + open_issues_by_store.get(store.get("id", ""), 0)

        if ach_pct >= 90 and open_issues == 0:
            health = "green"
        elif ach_pct >= 70 or open_issues <= 2:
            health = "orange"
        else:
            health = "red"

        result.append({
            "store_id": store.get("id"),
            "site_code": sc,
            "store_name": store.get("store_name") or store.get("name", ""),
            "city": store.get("city", ""),
            "state": store.get("state", ""),
            "region": store.get("zone") or store.get("region", ""),
            "manager_name": managers_by_store.get(sc, ""),
            "total_staff": total_staff,
            "present_today": present,
            "monthly_achievement_pct": round(ach_pct, 1),
            "monthly_target": round(target_amt),
            "monthly_achieved": round(achieved_amt),
            "open_issues": open_issues,
            "health": health,
        })

    result.sort(key=lambda x: (x["health"] == "red", x["health"] == "orange", -x["monthly_achievement_pct"]))
    return result
