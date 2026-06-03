from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.json_store import read_json
from app.core.responses import ApiResponse
from app.core.dependencies import get_current_active_user
from app.core.exceptions import ForbiddenException

router = APIRouter(tags=["Staff Dashboard"])


@router.get("/staff/dashboard")
def staff_dashboard(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_active_user),
):
    role = getattr(current_user, "role", "")
    if role not in ("STAFF", "STORE_STAFF"):
        raise ForbiddenException("Only staff can access this dashboard")

    staff_id = current_user.id
    store_id = getattr(current_user, "store_id", None)
    store_code = getattr(current_user, "store_code", None)

    # ── Attendance ──────────────────────────────────────────────────────────────
    today_status, check_in, check_out = "not_checked_in", None, None
    try:
        from app.modules.attendance.models import Attendance
        today = date.today()
        today_att = db.query(Attendance).filter(
            Attendance.user_id == staff_id,
            Attendance.attendance_date == today,
        ).first()
        today_status = today_att.status if today_att else "not_checked_in"
        check_in = str(today_att.check_in_time) if today_att and today_att.check_in_time else None
        check_out = str(today_att.check_out_time) if today_att and today_att.check_out_time else None
    except Exception:
        # JSON fallback
        try:
            today_str = date.today().isoformat()
            att_records = [
                r for r in read_json("attendance")
                if r.get("user_id") == staff_id and r.get("date", "").startswith(today_str)
            ]
            if att_records:
                rec = att_records[0]
                today_status = rec.get("status", "checked_in")
                check_in = rec.get("check_in_time") or rec.get("check_in")
                check_out = rec.get("check_out_time") or rec.get("check_out")
        except Exception:
            pass

    monthly_pct = getattr(current_user, "attendance_percentage", 0)

    # ── Assignments ────────────────────────────────────────────────────────────
    pending_assignments = 0
    submitted_assignments = 0
    approved_assignments = 0
    overdue_assignments = 0
    try:
        from app.modules.assignments.models import Assignment, AssignmentSubmission
        my_assigns = db.query(Assignment).filter(
            (Assignment.assigned_to_user_id == staff_id) |
            (Assignment.assigned_to_store_id == store_id)
        ).all()
        submitted_ids = {
            s.assignment_id
            for s in db.query(AssignmentSubmission).filter(
                AssignmentSubmission.user_id == staff_id
            ).all()
        }
        pending_assignments = len([a for a in my_assigns if a.id not in submitted_ids])
        overdue_assignments = len([
            a for a in my_assigns
            if a.id not in submitted_ids and getattr(a, "status", "") == "overdue"
        ])
        my_subs = db.query(AssignmentSubmission).filter(
            AssignmentSubmission.user_id == staff_id
        ).all()
        submitted_assignments = len(my_subs)
        approved_assignments = len([s for s in my_subs if s.status == "approved"])
    except Exception:
        try:
            all_assigns = [
                a for a in read_json("assignments")
                if a.get("assigned_to_user_id") == staff_id
                or a.get("assigned_to_store_id") == store_id
            ]
            sub_ids = {
                s.get("assignment_id")
                for s in read_json("assignment_submissions")
                if s.get("user_id") == staff_id
            }
            pending_assignments = getattr(current_user, "assignments_pending", len(
                [a for a in all_assigns if a.get("id") not in sub_ids]
            ))
            my_subs_j = [
                s for s in read_json("assignment_submissions")
                if s.get("user_id") == staff_id
            ]
            submitted_assignments = len(my_subs_j)
            approved_assignments = len([s for s in my_subs_j if s.get("status") == "approved"])
            overdue_assignments = len([
                a for a in all_assigns
                if a.get("id") not in sub_ids and a.get("status") == "overdue"
            ])
        except Exception:
            pending_assignments = getattr(current_user, "assignments_pending", 0)

    # ── Targets ────────────────────────────────────────────────────────────────
    active_targets = 0
    avg_target_pct = getattr(current_user, "target_percentage", 0)
    try:
        from app.modules.targets.models import Target
        my_targets = db.query(Target).filter(Target.user_id == staff_id).all()
        active_targets = len(my_targets)
        if my_targets:
            total = sum(
                round((t.achieved_value / t.target_value * 100), 1) if t.target_value else 0
                for t in my_targets
            )
            avg_target_pct = round(total / len(my_targets))
    except Exception:
        try:
            my_targets_j = [t for t in read_json("targets") if t.get("user_id") == staff_id]
            active_targets = len(my_targets_j)
            if my_targets_j:
                pcts = [
                    round((t.get("achieved_value", 0) / t.get("target_value", 1)) * 100, 1)
                    for t in my_targets_j if t.get("target_value")
                ]
                avg_target_pct = round(sum(pcts) / len(pcts)) if pcts else avg_target_pct
        except Exception:
            pass

    # ── Quizzes ────────────────────────────────────────────────────────────────
    pending_quizzes = 0
    completed_quizzes = 0
    average_quiz_score = 0.0
    try:
        from app.modules.quizzes.models import Quiz, QuizAttempt
        attempted_quiz_ids = {
            a.quiz_id
            for a in db.query(QuizAttempt).filter(
                QuizAttempt.user_id == staff_id,
                QuizAttempt.passed == True,  # noqa: E712
            ).all()
        }
        all_quizzes = db.query(Quiz).filter(Quiz.status == "active").all()
        completed_quizzes = len(attempted_quiz_ids)
        pending_quizzes = len([q for q in all_quizzes if q.id not in attempted_quiz_ids])
        attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == staff_id).all()
        if attempts:
            average_quiz_score = round(sum(a.score or 0 for a in attempts) / len(attempts), 1)
    except Exception:
        try:
            my_attempts = [a for a in read_json("quiz_attempts") if a.get("user_id") == staff_id]
            completed_quizzes = len([a for a in my_attempts if a.get("passed")])
            pending_quizzes = max(0, len(read_json("quizzes")) - completed_quizzes)
            if my_attempts:
                scores = [a.get("score", 0) or 0 for a in my_attempts]
                average_quiz_score = round(sum(scores) / len(scores), 1)
        except Exception:
            pass

    # ── Documents ──────────────────────────────────────────────────────────────
    pending_docs = 0
    approved_docs = 0
    rejected_docs = 0
    try:
        from app.modules.documents.models import StaffDocument
        my_docs = db.query(StaffDocument).filter(StaffDocument.user_id == staff_id).all()
        pending_docs = len([d for d in my_docs if d.approval_status in ("pending", "under_review")])
        approved_docs = len([d for d in my_docs if d.approval_status == "approved"])
        rejected_docs = len([d for d in my_docs if d.approval_status == "rejected"])
    except Exception:
        try:
            my_docs_j = [d for d in read_json("documents") if d.get("user_id") == staff_id]
            pending_docs = len([d for d in my_docs_j if d.get("approval_status") in ("pending", "under_review", None)])
            approved_docs = len([d for d in my_docs_j if d.get("approval_status") == "approved"])
            rejected_docs = len([d for d in my_docs_j if d.get("approval_status") == "rejected"])
        except Exception:
            pass

    # ── Todos ──────────────────────────────────────────────────────────────────
    pending_todos = 0
    try:
        from app.modules.todos.models import Todo
        pending_todos = db.query(Todo).filter(
            Todo.user_id == staff_id,
            Todo.status != "completed",
        ).count()
    except Exception:
        try:
            pending_todos = len([
                t for t in read_json("todos")
                if t.get("user_id") == staff_id and t.get("status") != "completed"
            ])
        except Exception:
            pass

    # ── Tickets ────────────────────────────────────────────────────────────────
    open_tickets = 0
    try:
        open_tickets = len([
            t for t in read_json("tickets")
            if t.get("user_id") == staff_id and t.get("status") not in ("closed", "resolved")
        ])
    except Exception:
        pass

    # ── Alerts / Unread notifications ──────────────────────────────────────────
    unread_alerts = 0
    try:
        unread_alerts = len([
            n for n in read_json("notifications")
            if n.get("user_id") == staff_id and not n.get("read_status", False)
        ])
    except Exception:
        pass

    # ── Announcements ──────────────────────────────────────────────────────────
    recent_announcements: list = []
    try:
        all_ann = read_json("announcements")
        store_ann = [
            a for a in all_ann
            if (
                a.get("store_id") == store_id
                or a.get("store_code") == store_code
                or a.get("scope") in ("all", "store", None)
            )
            and not a.get("is_deleted", False)
        ]
        recent_announcements = [
            {
                "id": a.get("id", ""),
                "title": a.get("title", ""),
                "description": a.get("description") or a.get("content"),
                "priority": a.get("priority"),
                "type": a.get("announcement_type") or a.get("type"),
            }
            for a in store_ann[:5]
        ]
    except Exception:
        pass

    # ── Reminders ──────────────────────────────────────────────────────────────
    upcoming_reminders: list = []
    try:
        all_rem = read_json("reminders")
        my_rem = [
            r for r in all_rem
            if r.get("user_id") == staff_id and not r.get("is_dismissed", False)
        ]
        upcoming_reminders = [
            {
                "id": r.get("id", ""),
                "title": r.get("title", ""),
                "message": r.get("message"),
                "scheduled_at": r.get("scheduled_at") or r.get("remind_at"),
            }
            for r in my_rem[:5]
        ]
    except Exception:
        pass

    return ApiResponse.ok(
        {
            "user": {
                "id": current_user.id,
                "full_name": current_user.full_name,
                "email": getattr(current_user, "email", None),
                "designation": getattr(current_user, "designation", None),
                "department": getattr(current_user, "department", None),
                "employee_code": getattr(current_user, "employee_code", None),
                "store_code": store_code,
                "store_name": getattr(current_user, "store_name", None),
                "city": getattr(current_user, "city", None),
                "region": getattr(current_user, "region", None),
                "reporting_manager_id": getattr(current_user, "reporting_manager_id", None),
                "reporting_manager": getattr(current_user, "reporting_manager", None),
                "reporting_manager_email": getattr(current_user, "reporting_manager_email", None),
            },
            "attendance": {
                "today_status": today_status,
                "check_in": check_in,
                "check_out": check_out,
                "monthly_percentage": monthly_pct,
            },
            "assignments": {
                "pending": pending_assignments,
                "submitted": submitted_assignments,
                "approved": approved_assignments,
                "overdue": overdue_assignments,
            },
            "targets": {
                "active": active_targets,
                "average_percentage": avg_target_pct,
            },
            "courses": {
                "completed": getattr(current_user, "courses_completed", 0),
                "total": getattr(current_user, "courses_total", 0),
                "percentage": (
                    round(
                        getattr(current_user, "courses_completed", 0)
                        / getattr(current_user, "courses_total", 1)
                        * 100
                    )
                    if getattr(current_user, "courses_total", 0) > 0
                    else 0
                ),
            },
            "quizzes": {
                "pending": pending_quizzes,
                "completed": completed_quizzes,
                "average_score": average_quiz_score,
            },
            "documents": {
                "pending": pending_docs,
                "approved": approved_docs,
                "rejected": rejected_docs,
            },
            "todos": {
                "pending": pending_todos,
            },
            "tickets": {
                "open": open_tickets,
            },
            "alerts": {
                "unread": unread_alerts,
            },
            "announcements": recent_announcements,
            "reminders": upcoming_reminders,
        },
        "Staff dashboard fetched",
    )
