from __future__ import annotations

from datetime import date
from fastapi import APIRouter, Depends

from app.core.current_user import get_current_manager
from app.core.json_store import read_json


router = APIRouter()


def today_str() -> str:
    return date.today().isoformat()


def safe_percentage(value: int, total: int) -> int:
    if total <= 0:
        return 0
    return round((value / total) * 100)


def get_store_staff(manager: dict, users: list[dict]) -> list[dict]:
    store_code = manager.get("store_code")
    return [
        user
        for user in users
        if user.get("role") == "STAFF"
        and user.get("store_code") == store_code
        and user.get("status", "active") == "active"
    ]


def avg_number(items: list[dict], key: str) -> int:
    if not items:
        return 0
    values = [int(item.get(key) or 0) for item in items]
    if not values:
        return 0
    return round(sum(values) / len(values))


@router.get("/manager/dashboard")
async def manager_dashboard(manager=Depends(get_current_manager)):
    store_code = manager.get("store_code")

    users = read_json("users.json")
    assignments = read_json("assignments.json")
    assignment_submissions = read_json("assignment_submissions.json")
    quizzes = read_json("quizzes.json")
    quiz_attempts = read_json("quiz_attempts.json")
    targets = read_json("targets.json")
    attendance = read_json("attendance.json")
    attendance_corrections = read_json("attendance_corrections.json")
    documents = read_json("documents.json")
    tickets = read_json("tickets.json")
    checklists = read_json("checklists.json")
    checklist_responses = read_json("checklist_responses.json")
    announcements = read_json("announcements.json")
    reminders = read_json("reminders.json")
    notifications = read_json("notifications.json")
    performance_alerts = read_json("performance_alerts.json")

    staff_list = get_store_staff(manager, users)
    staff_ids = [staff.get("id") for staff in staff_list]
    team_size = len(staff_list)

    today = today_str()

    # ── Attendance ──────────────────────────────────────────────────────────────
    today_attendance = [
        item for item in attendance
        if item.get("store_code") == store_code and item.get("date") == today
    ]
    present_today = len([
        item for item in today_attendance
        if item.get("status") in ("present", "checked_in", "checked_out")
    ])
    late_today = len([
        item for item in today_attendance
        if item.get("status") == "late" or item.get("is_late") is True
    ])
    absent_today = max(team_size - present_today, 0)
    attendance_percentage = safe_percentage(present_today, team_size)

    # ── Assignments ────────────────────────────────────────────────────────────
    store_assignments = [
        item for item in assignments
        if item.get("store_code") == store_code
    ]
    active_assignments = [
        item for item in store_assignments
        if item.get("status") in ("assigned", "active", "in_progress") or item.get("status") is None
    ]
    overdue_assignments = [
        item for item in store_assignments if item.get("status") == "overdue"
    ]
    store_subs = [
        item for item in assignment_submissions
        if item.get("store_code") == store_code or item.get("staff_id") in staff_ids
    ]
    pending_subs = [item for item in store_subs if item.get("status") in ("submitted", "pending_review")]
    approved_subs = [item for item in store_subs if item.get("status") == "approved"]
    rejected_subs = [item for item in store_subs if item.get("status") == "rejected"]

    # ── Quizzes ────────────────────────────────────────────────────────────────
    store_quizzes = [item for item in quizzes if item.get("store_code") == store_code]
    active_quizzes = [item for item in store_quizzes if item.get("status", "active") == "active"]
    store_attempts = [
        item for item in quiz_attempts
        if item.get("store_code") == store_code or item.get("staff_id") in staff_ids
    ]
    today_attempts = [
        item for item in store_attempts
        if str(item.get("created_at", "")).startswith(today)
    ]
    avg_quiz_score = avg_number(store_attempts, "percentage")

    # ── Targets ────────────────────────────────────────────────────────────────
    store_targets = [
        item for item in targets
        if item.get("store_code") == store_code or item.get("staff_id") in staff_ids
    ]
    avg_target_pct = avg_number(store_targets, "achievement_percentage")
    low_performers = [
        item for item in store_targets if int(item.get("achievement_percentage") or 0) < 50
    ]
    top_performers = [
        item for item in store_targets if int(item.get("achievement_percentage") or 0) >= 90
    ]
    # Fallback: use seeded staff stats when no target records exist yet
    if not store_targets and staff_list:
        avg_target_pct = round(
            sum(int(s.get("target_percentage") or 0) for s in staff_list) / len(staff_list)
        )
        low_performers = [s for s in staff_list if int(s.get("target_percentage") or 0) < 50]
        top_performers = [s for s in staff_list if int(s.get("target_percentage") or 0) >= 90]

    # ── Documents ──────────────────────────────────────────────────────────────
    store_docs = [
        item for item in documents
        if item.get("store_code") == store_code or item.get("staff_id") in staff_ids
    ]
    pending_docs = [item for item in store_docs if item.get("status") == "pending"]
    approved_docs = [item for item in store_docs if item.get("status") == "approved"]
    rejected_docs = [item for item in store_docs if item.get("status") == "rejected"]

    # ── Attendance corrections ──────────────────────────────────────────────────
    store_corrections = [
        item for item in attendance_corrections
        if item.get("store_code") == store_code or item.get("staff_id") in staff_ids
    ]
    pending_corrections = [item for item in store_corrections if item.get("status") == "pending"]

    # ── Tickets ────────────────────────────────────────────────────────────────
    store_tickets = [
        item for item in tickets
        if item.get("store_code") == store_code or item.get("staff_id") in staff_ids
    ]
    open_tickets = [
        item for item in store_tickets
        if item.get("status") in ("open", "in_progress", "escalated")
    ]
    urgent_tickets = [
        item for item in store_tickets
        if item.get("priority") == "urgent" and item.get("status") in ("open", "in_progress", "escalated")
    ]

    # ── Checklists ──────────────────────────────────────────────────────────────
    store_checklists = [item for item in checklists if item.get("store_code") == store_code]
    active_checklists = [item for item in store_checklists if item.get("status", "active") == "active"]
    store_cl_responses = [
        item for item in checklist_responses
        if item.get("store_code") == store_code or item.get("staff_id") in staff_ids
    ]
    today_cl_responses = [
        item for item in store_cl_responses
        if str(item.get("created_at", "")).startswith(today)
    ]

    # ── Announcements ───────────────────────────────────────────────────────────
    store_announcements = [item for item in announcements if item.get("store_code") == store_code]
    active_announcements = [
        item for item in store_announcements if item.get("status", "active") == "active"
    ]
    pending_acks = 0
    for ann in active_announcements:
        if ann.get("requires_acknowledgement") is True:
            acked = ann.get("acknowledged_by") or []
            pending_acks += max(team_size - len(acked), 0)

    # ── Reminders ───────────────────────────────────────────────────────────────
    store_reminders = [item for item in reminders if item.get("store_code") == store_code]
    active_reminders = [
        item for item in store_reminders
        if item.get("status") in ("scheduled", "active") or item.get("status") is None
    ]

    # ── Notifications ───────────────────────────────────────────────────────────
    mgr_notifications = [item for item in notifications if item.get("user_id") == manager.get("id")]
    unread_notifications = [item for item in mgr_notifications if item.get("is_read") is False]

    # ── Approvals rollup ────────────────────────────────────────────────────────
    total_pending = len(pending_subs) + len(pending_docs) + len(pending_corrections)

    # ── Staff preview (sanitised) ────────────────────────────────────────────────
    staff_preview = [
        {
            "id": s.get("id"),
            "full_name": s.get("full_name"),
            "email": s.get("email"),
            "employee_code": s.get("employee_code"),
            "department": s.get("department"),
            "designation": s.get("designation"),
            "status": s.get("status", "active"),
            "attendance_percentage": s.get("attendance_percentage", 0),
            "target_percentage": s.get("target_percentage", 0),
            "courses_completed": s.get("courses_completed", 0),
            "courses_total": s.get("courses_total", 0),
            "assignments_pending": s.get("assignments_pending", 0),
            "certificates_count": s.get("certificates_count", 0),
        }
        for s in staff_list[:5]
    ]

    return {
        "manager": {
            "id": manager.get("id"),
            "full_name": manager.get("full_name"),
            "email": manager.get("email"),
            "employee_code": manager.get("employee_code"),
            "designation": manager.get("designation"),
            "department": manager.get("department"),
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "city": manager.get("city"),
            "state": manager.get("state"),
            "region": manager.get("region"),
        },
        "team": {
            "team_size": team_size,
            "active_staff": team_size,
            "staff_preview": staff_preview,
        },
        "attendance": {
            "present_today": present_today,
            "absent_today": absent_today,
            "late_today": late_today,
            "attendance_percentage": attendance_percentage,
            "latest": today_attendance[:5],
        },
        "approvals": {
            "total_pending": total_pending,
            "assignment_submissions": len(pending_subs),
            "documents": len(pending_docs),
            "attendance_corrections": len(pending_corrections),
            "leave_requests": 0,
            "latest_assignment_submissions": pending_subs[:5],
            "latest_documents": pending_docs[:5],
            "latest_attendance_corrections": pending_corrections[:5],
        },
        "targets": {
            "average_percentage": avg_target_pct,
            "low_performers": len(low_performers),
            "top_performers": len(top_performers),
            "latest": store_targets[:5],
        },
        "assignments": {
            "active": len(active_assignments),
            "total": len(store_assignments),
            "submitted_pending_review": len(pending_subs),
            "approved_submissions": len(approved_subs),
            "rejected_submissions": len(rejected_subs),
            "overdue": len(overdue_assignments),
            "latest": store_assignments[:5],
        },
        "quizzes": {
            "active": len(active_quizzes),
            "total": len(store_quizzes),
            "attempts_today": len(today_attempts),
            "total_attempts": len(store_attempts),
            "average_score": avg_quiz_score,
            "latest": store_quizzes[:5],
            "latest_attempts": store_attempts[:5],
        },
        "tickets": {
            "total": len(store_tickets),
            "open": len(open_tickets),
            "urgent": len(urgent_tickets),
            "latest": store_tickets[:5],
        },
        "checklists": {
            "active": len(active_checklists),
            "total": len(store_checklists),
            "responses_today": len(today_cl_responses),
            "total_responses": len(store_cl_responses),
            "latest": store_checklists[:5],
            "latest_responses": store_cl_responses[:5],
        },
        "announcements": {
            "active": len(active_announcements),
            "total": len(store_announcements),
            "pending_acknowledgements": pending_acks,
            "latest": active_announcements[:5],
        },
        "reminders": {
            "active": len(active_reminders),
            "total": len(store_reminders),
            "latest": active_reminders[:5],
        },
        "alerts": {
            "unread": len(unread_notifications),
            "latest": unread_notifications[:5],
        },
        "performance_alerts": {
            "open": len([
                item for item in performance_alerts
                if item.get("store_code") == store_code and item.get("status") == "open"
            ]),
            "critical": len([
                item for item in performance_alerts
                if item.get("store_code") == store_code
                and item.get("severity") == "critical"
                and item.get("status") != "resolved"
            ]),
        },
    }
