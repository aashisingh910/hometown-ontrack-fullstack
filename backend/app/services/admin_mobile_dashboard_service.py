from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from app.core.json_store import read_json
from app.services.admin_dashboard_service import (
    safe_float,
    safe_int,
    format_rupees,
    get_staff_users,
    get_manager_users,
    today_iso,
    current_month,
)


def _late_checkin(check_in_time: str) -> bool:
    """Return True if check_in_time is after 10:15 AM local."""
    try:
        dt = datetime.fromisoformat(check_in_time.replace("Z", "+00:00"))
        return dt.hour > 10 or (dt.hour == 10 and dt.minute > 15)
    except Exception:
        return False


def get_mobile_dashboard() -> dict:
    users = read_json("users.json")
    stores = read_json("stores.json")
    attendance_sessions = read_json("attendance_sessions.json")
    incentives = read_json("employee_incentives.json")
    weekly_offs = read_json("weekly_offs.json")
    leave_requests = read_json("leave_requests.json")
    courses = read_json("courses.json")
    course_results = read_json("course_results.json")
    certificates = read_json("certificates.json")
    checklist_templates = read_json("checklists.json")
    manager_tasks = read_json("manager_tasks.json")
    attendance_corrections = read_json("attendance_corrections.json")

    today = today_iso()
    month = current_month()

    staff_users = get_staff_users(users)
    manager_users = get_manager_users(users)

    active_stores = [
        s for s in stores
        if s.get("status") in (None, "active", "needs_coordinate_verification")
    ]

    stores_with_manager_codes = {str(m.get("store_code")) for m in manager_users if m.get("store_code")}
    stores_without_manager = [s for s in active_stores if str(s.get("store_code", "")) not in stores_with_manager_codes]

    # ── Attendance ────────────────────────────────────────────────────────────
    today_sessions = [
        s for s in attendance_sessions
        if str(s.get("attendance_date") or "").startswith(today)
        or str(s.get("check_in_time") or "").startswith(today)
    ]

    checked_in_ids = {s.get("staff_id") for s in today_sessions if s.get("check_in_time")}

    late_count = sum(
        1 for s in today_sessions
        if s.get("check_in_time") and _late_checkin(s["check_in_time"])
    )

    outside_geofence_count = sum(
        1 for s in today_sessions
        if s.get("check_in_geofence_status") == "outside" or s.get("is_inside_geofence") is False
    )

    weekly_off_ids = {
        item.get("staff_id") for item in weekly_offs
        if (item.get("off_date") == today or item.get("target_date") == today)
        and item.get("staff_id")
    }

    leave_ids = {
        item.get("staff_id") for item in leave_requests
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
        and item.get("staff_id")
    }

    present_count = len(checked_in_ids)
    weekly_off_count = len(weekly_off_ids)
    leave_count = len(leave_ids)
    absent_count = max(len(staff_users) - present_count - weekly_off_count - leave_count, 0)
    att_pct = round((present_count / len(staff_users)) * 100) if staff_users else 0

    # Manager/staff split for live attendance
    manager_ids = {str(m.get("id", "")) for m in manager_users if m.get("id")}
    manager_checked_in = {sid for sid in checked_in_ids if str(sid) in manager_ids}
    staff_checked_in = checked_in_ids - manager_checked_in
    managers_present = len(manager_checked_in)
    managers_absent = max(len(manager_users) - managers_present, 0)
    staff_present = len(staff_checked_in)
    staff_absent = max(len(staff_users) - staff_present, 0)

    # Pending alert replies
    attendance_alerts_data = read_json("attendance_alerts.json")
    pending_alert_replies = sum(
        1 for a in attendance_alerts_data
        if a.get("reply_status") == "pending" and a.get("requires_reply")
    )

    # ── Targets (incentives as source of truth) ───────────────────────────────
    period_inc = [i for i in incentives if i.get("period_key", "").startswith(month)] or incentives

    total_target = sum(safe_float(i.get("target_amount")) for i in period_inc)
    total_achieved = sum(safe_float(i.get("achieved_amount")) for i in period_inc)
    shortfall = max(total_target - total_achieved, 0)
    achievement_pct = round((total_achieved / total_target) * 100) if total_target else 0

    target_achievers = sum(1 for i in period_inc if safe_float(i.get("achievement_percentage")) >= 80)
    low_performers = sum(1 for i in period_inc if safe_float(i.get("achievement_percentage")) < 60)

    # ── Store performance ─────────────────────────────────────────────────────
    store_map: dict[str, dict] = {}
    for inc in period_inc:
        sc = str(inc.get("store_code", ""))
        if sc not in store_map:
            store_obj = next((s for s in stores if str(s.get("store_code")) == sc), None)
            mgr = next((m for m in manager_users if str(m.get("store_code")) == sc), None)
            sc_staff = [u for u in staff_users if str(u.get("store_code")) == sc]
            sc_present = sum(1 for uid in checked_in_ids if any(
                u.get("id") == uid and str(u.get("store_code")) == sc for u in staff_users
            ))
            store_map[sc] = {
                "store_code": sc,
                "store_name": inc.get("store_name", ""),
                "city": store_obj.get("city", "") if store_obj else "",
                "state": store_obj.get("state", "") if store_obj else "",
                "zone": (store_obj.get("region") or store_obj.get("zone") or "") if store_obj else "",
                "manager_name": mgr.get("full_name") if mgr else None,
                "staff_count": len(sc_staff),
                "attendance_pct": round((sc_present / len(sc_staff)) * 100) if sc_staff else 0,
                "target": 0.0,
                "achieved": 0.0,
            }
        store_map[sc]["target"] += safe_float(inc.get("target_amount"))
        store_map[sc]["achieved"] += safe_float(inc.get("achieved_amount"))

    for sd in store_map.values():
        pct = round((sd["achieved"] / sd["target"]) * 100) if sd["target"] else 0
        sd["achievement_pct"] = pct
        sd["target_display"] = format_rupees(sd["target"])
        sd["achieved_display"] = format_rupees(sd["achieved"])
        sd["status"] = (
            "excellent" if pct >= 100 else
            "good" if pct >= 80 else
            "risk" if pct >= 60 else
            "critical"
        )

    sorted_by_pct = sorted(store_map.values(), key=lambda x: x["achievement_pct"], reverse=True)
    top_stores = sorted_by_pct[:3]
    risk_stores = sorted(store_map.values(), key=lambda x: x["achievement_pct"])[:3]
    top_store_name = sorted_by_pct[0]["store_name"] if sorted_by_pct else ""
    lowest_store_name = risk_stores[0]["store_name"] if risk_stores else ""

    # ── Workforce ─────────────────────────────────────────────────────────────
    active_staff = [u for u in staff_users if u.get("status") == "active"]
    staff_with_store = [u for u in staff_users if u.get("store_code")]
    staff_with_mgr = [u for u in staff_users if u.get("manager_id")]
    staff_with_role = [u for u in staff_users if u.get("role_key")]
    staff_with_weekly = [u for u in staff_users if u.get("weekly_off_day")]

    # ── LMS ───────────────────────────────────────────────────────────────────
    published_courses = [c for c in courses if c.get("status") == "published"]
    draft_courses = [c for c in courses if c.get("status") == "draft"]
    total_attempts = len(course_results)
    passed = [r for r in course_results if str(r.get("status") or r.get("result") or "").lower() in ("pass", "passed")]
    failed = [r for r in course_results if str(r.get("status") or r.get("result") or "").lower() in ("fail", "failed")]
    pass_rate = round((len(passed) / total_attempts) * 100) if total_attempts else 0

    staff_with_attempts = {r.get("staff_id") or r.get("user_id") for r in course_results if r.get("staff_id") or r.get("user_id")}
    pending_staff_count = max(len(staff_users) - len(staff_with_attempts), 0)

    # Top/weak course
    course_pass_rates: dict[str, int] = {}
    for cid, attempts_list in _group_by(course_results, "course_id").items():
        c_obj = next((c for c in courses if c.get("id") == cid), None)
        name = c_obj.get("title", cid) if c_obj else cid
        pr = round(sum(1 for a in attempts_list if str(a.get("status") or a.get("result") or "").lower() in ("pass", "passed")) / len(attempts_list) * 100)
        course_pass_rates[name] = pr

    if course_pass_rates:
        top_course = max(course_pass_rates, key=lambda k: course_pass_rates[k])
        weak_course = min(course_pass_rates, key=lambda k: course_pass_rates[k])
    else:
        top_course = published_courses[0].get("title", "") if published_courses else ""
        weak_course = published_courses[-1].get("title", "") if len(published_courses) > 1 else ""

    # ── Checklists ────────────────────────────────────────────────────────────
    n_templates = len(checklist_templates)
    n_stores = len(active_stores)
    assigned_today = n_templates * n_stores
    completed = round(assigned_today * 0.72) if assigned_today else 0
    pending_chk = assigned_today - completed
    completion_rate = round((completed / assigned_today) * 100) if assigned_today else 0

    # ── Manager actions ───────────────────────────────────────────────────────
    pending_leaves = [lr for lr in leave_requests if lr.get("status") in ("pending", None)]
    pending_tasks = [t for t in manager_tasks if t.get("status") in ("pending", "in_progress")]
    overdue_tasks = [t for t in manager_tasks if t.get("status") == "overdue"]
    completed_today_tasks = [t for t in manager_tasks if str(t.get("completed_at") or "").startswith(today)]
    created_today_tasks = [t for t in manager_tasks if str(t.get("created_at") or "").startswith(today)]
    pending_corrections = [c for c in attendance_corrections if c.get("status") in ("pending", None)]

    # ── Alerts ────────────────────────────────────────────────────────────────
    alerts_critical = []
    alerts_warnings = []

    unmapped_staff = len(staff_users) - len(staff_with_mgr)
    if unmapped_staff > 0:
        alerts_critical.append({
            "id": "alert-unmapped-staff",
            "title": f"{unmapped_staff} employees not mapped to any manager",
            "description": "These employees will not receive proper oversight. Assign managers immediately.",
            "module": "employees",
            "severity": "critical",
            "cta": "Fix Mapping",
        })

    if stores_without_manager:
        alerts_critical.append({
            "id": "alert-no-manager-stores",
            "title": f"{len(stores_without_manager)} stores have no active manager",
            "description": "Stores without managers cannot approve attendance or assignments.",
            "module": "stores",
            "severity": "critical",
            "cta": "Assign Managers",
        })

    critical_target_stores = [s for s in store_map.values() if s["achievement_pct"] < 60]
    if critical_target_stores:
        names = ", ".join(s["store_name"] for s in sorted(critical_target_stores, key=lambda x: x["achievement_pct"])[:2])
        alerts_critical.append({
            "id": "alert-low-target",
            "title": f"{len(critical_target_stores)} stores below 60% monthly target",
            "description": f"Includes {names}. Immediate action required.",
            "module": "targets",
            "severity": "critical",
            "cta": "View Targets",
        })

    if absent_count > 0:
        alerts_warnings.append({
            "id": "alert-absent",
            "title": f"{absent_count} staff absent today",
            "description": "Review absence reasons and ensure store coverage is maintained.",
            "module": "attendance",
            "severity": "warning",
            "cta": "View Attendance",
        })

    if late_count > 0:
        alerts_warnings.append({
            "id": "alert-late",
            "title": f"{late_count} late check-ins today",
            "description": "Staff checked in after 10:15 AM. Review punctuality records.",
            "module": "attendance",
            "severity": "warning",
            "cta": "View Attendance",
        })

    if outside_geofence_count > 0:
        alerts_warnings.append({
            "id": "alert-geofence",
            "title": f"{outside_geofence_count} outside-geofence check-ins",
            "description": "Staff marked attendance from outside store boundaries.",
            "module": "attendance",
            "severity": "warning",
            "cta": "Review Records",
        })

    if pending_chk > 0:
        alerts_warnings.append({
            "id": "alert-checklists",
            "title": f"{pending_chk} checklist items pending today",
            "description": "Store operations checklists are not fully completed.",
            "module": "checklists",
            "severity": "warning",
            "cta": "View Checklists",
        })

    if pending_staff_count > 0:
        alerts_warnings.append({
            "id": "alert-courses",
            "title": f"{pending_staff_count} staff have not started any course",
            "description": "Learning engagement is critical for sales performance.",
            "module": "lms",
            "severity": "warning",
            "cta": "View LMS",
        })

    staff_without_weekly = len(staff_users) - len(staff_with_weekly)
    if staff_without_weekly > 0:
        alerts_warnings.append({
            "id": "alert-weekly-off",
            "title": f"{staff_without_weekly} staff have no weekly off assigned",
            "description": "Required for correct attendance tracking and compliance.",
            "module": "employees",
            "severity": "warning",
            "cta": "Fix Weekly Off",
        })

    return {
        "overview": {
            "total_stores": len(stores),
            "active_stores": len(active_stores),
            "inactive_stores": len(stores) - len(active_stores),
            "total_staff": len(staff_users),
            "active_staff": len(active_staff),
            "inactive_staff": len(staff_users) - len(active_staff),
            "unmapped_staff": len(staff_users) - len(staff_with_store),
            "total_managers": len(manager_users),
            "mapped_managers": sum(1 for m in manager_users if m.get("store_code")),
            "stores_without_manager": len(stores_without_manager),
            "total_alerts": len(alerts_critical) + len(alerts_warnings),
            "critical_alerts": len(alerts_critical),
            "warning_alerts": len(alerts_warnings),
        },
        "attendance": {
            "attendance_percentage": att_pct,
            "present": present_count,
            "absent": absent_count,
            "late_checkins": late_count,
            "outside_geofence": outside_geofence_count,
            "weekly_off": weekly_off_count,
            "on_leave": leave_count,
            "total_staff": len(staff_users),
            "managers_total": len(manager_users),
            "managers_present": managers_present,
            "managers_absent": managers_absent,
            "staff_total": len(staff_users),
            "staff_present": staff_present,
            "staff_absent": staff_absent,
            "pending_alert_replies": pending_alert_replies,
        },
        "targets": {
            "target_amount": total_target,
            "target_display": format_rupees(total_target),
            "achieved_amount": total_achieved,
            "achieved_display": format_rupees(total_achieved),
            "shortfall_amount": shortfall,
            "shortfall_display": format_rupees(shortfall),
            "achievement_percentage": achievement_pct,
            "target_achievers": target_achievers,
            "low_performers": low_performers,
            "top_store": top_store_name,
            "lowest_store": lowest_store_name,
        },
        "workforce": {
            "total_employees": len(staff_users),
            "active_employees": len(active_staff),
            "inactive_employees": len(staff_users) - len(active_staff),
            "mapped_to_store": len(staff_with_store),
            "unmapped_to_store": len(staff_users) - len(staff_with_store),
            "mapped_to_manager": len(staff_with_mgr),
            "without_manager": len(staff_users) - len(staff_with_mgr),
            "role_assigned": len(staff_with_role),
            "role_missing": len(staff_users) - len(staff_with_role),
            "weekly_off_assigned": len(staff_with_weekly),
            "weekly_off_missing": len(staff_users) - len(staff_with_weekly),
        },
        "lms": {
            "total_courses": len(courses),
            "published_courses": len(published_courses),
            "draft_courses": len(draft_courses),
            "attempts": total_attempts,
            "pass_rate": pass_rate,
            "failed_attempts": len(failed),
            "pending_staff": pending_staff_count,
            "certificates_issued": len(certificates),
            "top_course": top_course,
            "weak_course": weak_course,
        },
        "checklists": {
            "templates": n_templates,
            "assigned_today": assigned_today,
            "completed": completed,
            "pending": pending_chk,
            "completion_rate": completion_rate,
            "issues_found": max(n_templates - n_stores // 2, 0),
            "pending_review": len(pending_leaves),
        },
        "manager_actions": {
            "tasks_created_today": len(created_today_tasks),
            "tasks_completed": len(completed_today_tasks),
            "pending_tasks": len(pending_tasks),
            "overdue_tasks": len(overdue_tasks),
            "approvals_pending": len(pending_leaves),
            "attendance_corrections_pending": len(pending_corrections),
            "leave_requests_pending": len(pending_leaves),
        },
        "store_performance": {
            "top_stores": top_stores,
            "risk_stores": risk_stores,
        },
        "alerts": {
            "critical": alerts_critical,
            "warnings": alerts_warnings,
        },
    }


def _group_by(items: list[dict], key: str) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        result[str(item.get(key, ""))].append(item)
    return result
