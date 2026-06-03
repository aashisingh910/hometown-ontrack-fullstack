from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.json_store import read_json
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.report import ReportGeneratePayload
from app.services.report_service import (
    generate_report,
    get_download_logs,
    get_report_summary,
    get_report_types,
)


router = APIRouter()


# ── Admin routes (Step 79) ────────────────────────────────────────────────────

@router.get("/admin/reports/types", tags=["Reports and Downloads"])
async def admin_report_types(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("reports:read")),
):
    return ApiResponse.ok(get_report_types())


@router.post("/admin/reports/generate", tags=["Reports and Downloads"])
async def admin_generate_report(
    payload: ReportGeneratePayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("reports:read")),
):
    return ApiResponse.ok(generate_report(admin, payload.model_dump()))


@router.get("/admin/reports/downloads", tags=["Reports and Downloads"])
async def admin_report_downloads(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("reports:read")),
):
    return ApiResponse.ok(get_download_logs())


@router.get("/admin/reports/summary", tags=["Reports and Downloads"])
async def admin_report_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("reports:read")),
):
    return ApiResponse.ok(get_report_summary())


@router.get("/admin/reports/export/excel", tags=["Reports and Downloads"])
async def admin_export_excel(
    report_type: str = Query("attendance_report"),
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("reports:export")),
):
    payload = {"report_type": report_type, "period_key": period_key, "store_code": store_code, "format": "excel"}
    return ApiResponse.ok(generate_report(admin, payload))


@router.get("/admin/reports/export/pdf", tags=["Reports and Downloads"])
async def admin_export_pdf(
    report_type: str = Query("attendance_report"),
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("reports:export")),
):
    payload = {"report_type": report_type, "period_key": period_key, "store_code": store_code, "format": "pdf"}
    return ApiResponse.ok(generate_report(admin, payload))


# ── New manager routes (Step 79) ──────────────────────────────────────────────

@router.get("/manager/reports/types", tags=["Reports and Downloads"])
async def manager_report_types(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("reports:read")),
):
    return ApiResponse.ok(get_report_types())


@router.post("/manager/reports/generate", tags=["Reports and Downloads"])
async def manager_generate_report(
    payload: ReportGeneratePayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("reports:read")),
):
    data = payload.model_dump()
    data["store_code"] = manager.get("store_code")
    return ApiResponse.ok(generate_report(manager, data))


@router.get("/manager/reports/download-history", tags=["Reports and Downloads"])
async def manager_download_history(
    manager=Depends(get_current_manager),
    _=Depends(require_permission("reports:read")),
):
    return ApiResponse.ok(get_download_logs(manager))


@router.get("/manager/reports/export/excel", tags=["Reports and Downloads"])
async def manager_export_excel(
    report_type: str = Query("attendance_report"),
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("reports:export")),
):
    payload = {"report_type": report_type, "period_key": period_key, "store_code": manager.get("store_code"), "format": "excel"}
    return ApiResponse.ok(generate_report(manager, payload))


@router.get("/manager/reports/export/pdf", tags=["Reports and Downloads"])
async def manager_export_pdf(
    report_type: str = Query("attendance_report"),
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("reports:export")),
):
    payload = {"report_type": report_type, "period_key": period_key, "store_code": manager.get("store_code"), "format": "pdf"}
    return ApiResponse.ok(generate_report(manager, payload))


# ── New staff routes (Step 79) ────────────────────────────────────────────────

@router.get("/staff/reports/my", tags=["Reports and Downloads"])
async def staff_my_reports(
    staff=Depends(get_current_staff),
):
    return ApiResponse.ok(get_download_logs(staff))


@router.get("/staff/reports/export/excel", tags=["Reports and Downloads"])
async def staff_export_excel(
    report_type: str = Query("attendance_report"),
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    payload = {"report_type": report_type, "period_key": period_key, "staff_id": staff.get("id"), "format": "excel"}
    return ApiResponse.ok(generate_report(staff, payload))


@router.get("/staff/reports/export/pdf", tags=["Reports and Downloads"])
async def staff_export_pdf(
    report_type: str = Query("attendance_report"),
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    payload = {"report_type": report_type, "period_key": period_key, "staff_id": staff.get("id"), "format": "pdf"}
    return ApiResponse.ok(generate_report(staff, payload))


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


def in_date_range(item: dict, start_date: date | None, end_date: date | None) -> bool:
    possible_fields = [
        "created_at", "submitted_at", "awarded_at", "issued_at",
        "rated_at", "reviewed_at", "attendance_date", "completed_at", "updated_at",
    ]
    item_date = None
    for field in possible_fields:
        item_date = parse_date(item.get(field))
        if item_date:
            break
    if not item_date:
        return True
    if start_date and item_date < start_date:
        return False
    if end_date and item_date > end_date:
        return False
    return True


def filter_by_range(items: list[dict], start_date: date | None, end_date: date | None):
    return [item for item in items if in_date_range(item, start_date, end_date)]


def get_store_staff(store_code: str) -> list[dict]:
    users = read_json("users.json")
    return [
        user for user in users
        if user.get("role") == "STAFF"
        and user.get("store_code") == store_code
        and user.get("status", "active") == "active"
    ]


def get_staff_by_id(staff_id: str):
    users = read_json("users.json")
    return next(
        (user for user in users if user.get("id") == staff_id and user.get("role") == "STAFF"),
        None,
    )


def percentage(part: int, total: int) -> int:
    if not total:
        return 0
    return round((part / total) * 100)


def build_staff_report(
    staff: dict,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    staff_id = staff.get("id")

    attendance = filter_by_range(read_json("attendance.json"), start_date, end_date)
    assignments = filter_by_range(read_json("assignments.json"), start_date, end_date)
    assignment_submissions = filter_by_range(read_json("assignment_submissions.json"), start_date, end_date)
    courses = filter_by_range(read_json("courses.json"), start_date, end_date)
    course_progress = filter_by_range(read_json("course_progress.json"), start_date, end_date)
    quizzes = filter_by_range(read_json("quizzes.json"), start_date, end_date)
    quiz_attempts = filter_by_range(read_json("quiz_attempts.json"), start_date, end_date)
    checklist_submissions = filter_by_range(read_json("checklist_submissions.json"), start_date, end_date)
    tickets = filter_by_range(read_json("tickets.json"), start_date, end_date)
    skill_ratings = filter_by_range(read_json("skill_ratings.json"), start_date, end_date)
    targets = filter_by_range(read_json("targets.json"), start_date, end_date)
    documents = filter_by_range(read_json("documents.json"), start_date, end_date)
    leave_requests = filter_by_range(read_json("leave_requests.json"), start_date, end_date)
    attendance_corrections = filter_by_range(read_json("attendance_corrections.json"), start_date, end_date)
    performance_alerts = filter_by_range(read_json("performance_alerts.json"), start_date, end_date)
    coaching_plans = filter_by_range(read_json("coaching_plans.json"), start_date, end_date)
    rewards = filter_by_range(read_json("rewards.json"), start_date, end_date)
    certificates = filter_by_range(read_json("certificates.json"), start_date, end_date)

    staff_attendance = [item for item in attendance if item.get("staff_id") == staff_id]
    present_days = len([
        item for item in staff_attendance
        if item.get("attendance_status") in ["present", "on_time"]
        or item.get("status") in ["present", "on_time"]
    ])
    late_days = len([
        item for item in staff_attendance
        if item.get("attendance_status") == "late" or item.get("status") == "late"
    ])

    store_assignments = [item for item in assignments if item.get("store_code") == staff.get("store_code")]
    staff_assignment_submissions = [item for item in assignment_submissions if item.get("staff_id") == staff_id]
    assignment_completion = percentage(len(staff_assignment_submissions), len(store_assignments))

    store_courses = [item for item in courses if item.get("store_code") == staff.get("store_code")]
    staff_course_progress = [item for item in course_progress if item.get("staff_id") == staff_id]
    completed_courses = [item for item in staff_course_progress if item.get("status") == "completed"]
    course_completion = percentage(len(completed_courses), len(store_courses))

    store_quizzes = [item for item in quizzes if item.get("store_code") == staff.get("store_code")]
    staff_quiz_attempts = [item for item in quiz_attempts if item.get("staff_id") == staff_id]
    passed_quizzes = [item for item in staff_quiz_attempts if item.get("passed") is True]
    quiz_pass_rate = percentage(len(passed_quizzes), len(staff_quiz_attempts))
    average_quiz_score = (
        round(sum(int(item.get("percentage") or 0) for item in staff_quiz_attempts) / len(staff_quiz_attempts))
        if staff_quiz_attempts else 0
    )

    staff_checklists = [item for item in checklist_submissions if item.get("staff_id") == staff_id]
    checklist_issue_count = sum(int(item.get("issue_count") or 0) for item in staff_checklists)

    staff_tickets = [item for item in tickets if item.get("staff_id") == staff_id]
    open_tickets = [item for item in staff_tickets if item.get("status") in ["open", "in_progress", "escalated"]]

    staff_skill_ratings = [item for item in skill_ratings if item.get("staff_id") == staff_id]
    average_skill_score = (
        round(sum(int(item.get("score_percentage") or 0) for item in staff_skill_ratings) / len(staff_skill_ratings))
        if staff_skill_ratings else 0
    )
    low_skill_count = len([
        item for item in staff_skill_ratings
        if item.get("competency_level") in ["critical", "needs_improvement"]
    ])

    staff_targets = [
        item for item in targets
        if item.get("staff_id") == staff_id or item.get("assigned_to") == staff_id
    ]
    average_target_progress = (
        round(
            sum(int(item.get("achievement_percentage") or item.get("progress_percentage") or 0) for item in staff_targets)
            / len(staff_targets)
        )
        if staff_targets else 0
    )

    staff_documents = [item for item in documents if item.get("staff_id") == staff_id]
    rejected_documents = [item for item in staff_documents if item.get("status") == "rejected"]

    staff_leave_requests = [item for item in leave_requests if item.get("staff_id") == staff_id]
    approved_leave_days = sum(
        float(item.get("total_days") or 0)
        for item in staff_leave_requests if item.get("status") == "approved"
    )

    staff_attendance_corrections = [item for item in attendance_corrections if item.get("staff_id") == staff_id]
    pending_approvals = len([
        item for item in staff_leave_requests + staff_attendance_corrections
        if item.get("status") == "pending"
    ])

    staff_alerts = [item for item in performance_alerts if item.get("staff_id") == staff_id]
    open_alerts = [item for item in staff_alerts if item.get("status") in ["open", "escalated"]]

    staff_coaching_plans = [item for item in coaching_plans if item.get("staff_id") == staff_id]
    open_coaching_plans = [
        item for item in staff_coaching_plans
        if item.get("status") in ["assigned", "in_progress", "staff_completed"]
    ]

    staff_rewards = [item for item in rewards if item.get("staff_id") == staff_id]
    staff_certificates = [item for item in certificates if item.get("staff_id") == staff_id]
    reward_points = sum(int(item.get("points") or 0) for item in staff_rewards)

    health_score = round(
        (
            assignment_completion + course_completion + quiz_pass_rate
            + average_skill_score + average_target_progress + min(present_days * 5, 100)
        ) / 6
    )

    risk_level = "low"
    if health_score < 40 or len(open_alerts) >= 3:
        risk_level = "critical"
    elif health_score < 60 or len(open_alerts) >= 2:
        risk_level = "high"
    elif health_score < 75 or len(open_alerts) >= 1:
        risk_level = "medium"

    return {
        "staff": {
            "id": staff.get("id"),
            "full_name": staff.get("full_name"),
            "email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "role": staff.get("role"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
        },
        "period": {
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
        },
        "attendance": {
            "records": len(staff_attendance),
            "present_days": present_days,
            "late_days": late_days,
            "approved_leave_days": approved_leave_days,
        },
        "assignments": {
            "assigned": len(store_assignments),
            "submitted": len(staff_assignment_submissions),
            "completion_percentage": assignment_completion,
        },
        "courses": {
            "assigned": len(store_courses),
            "completed": len(completed_courses),
            "completion_percentage": course_completion,
        },
        "quizzes": {
            "assigned": len(store_quizzes),
            "attempted": len(staff_quiz_attempts),
            "passed": len(passed_quizzes),
            "pass_rate": quiz_pass_rate,
            "average_score": average_quiz_score,
        },
        "checklists": {"submitted": len(staff_checklists), "issue_count": checklist_issue_count},
        "tickets": {"total": len(staff_tickets), "open": len(open_tickets)},
        "skills": {
            "ratings": len(staff_skill_ratings),
            "average_score": average_skill_score,
            "low_skill_count": low_skill_count,
        },
        "targets": {"assigned": len(staff_targets), "average_progress": average_target_progress},
        "documents": {"submitted": len(staff_documents), "rejected": len(rejected_documents)},
        "approvals": {
            "leave_requests": len(staff_leave_requests),
            "attendance_corrections": len(staff_attendance_corrections),
            "pending": pending_approvals,
        },
        "performance_alerts": {"total": len(staff_alerts), "open": len(open_alerts)},
        "coaching": {"total": len(staff_coaching_plans), "open": len(open_coaching_plans)},
        "rewards": {
            "total": len(staff_rewards),
            "points": reward_points,
            "certificates": len(staff_certificates),
        },
        "overall": {"health_score": health_score, "risk_level": risk_level},
    }


@router.get("/manager/reports/store-summary")
async def get_store_summary_report(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    manager=Depends(get_current_manager),
):
    start = parse_date(start_date)
    end = parse_date(end_date)

    staff_members = get_store_staff(manager.get("store_code"))
    staff_reports = [build_staff_report(staff, start, end) for staff in staff_members]
    total_staff = len(staff_reports)

    avg_health_score = (
        round(sum(item["overall"]["health_score"] for item in staff_reports) / total_staff)
        if total_staff else 0
    )
    high_risk_staff = [item for item in staff_reports if item["overall"]["risk_level"] in ["high", "critical"]]
    total_open_alerts = sum(item["performance_alerts"]["open"] for item in staff_reports)
    total_reward_points = sum(item["rewards"]["points"] for item in staff_reports)

    avg_assignment_completion = (
        round(sum(item["assignments"]["completion_percentage"] for item in staff_reports) / total_staff)
        if total_staff else 0
    )
    avg_course_completion = (
        round(sum(item["courses"]["completion_percentage"] for item in staff_reports) / total_staff)
        if total_staff else 0
    )
    avg_quiz_score = (
        round(sum(item["quizzes"]["average_score"] for item in staff_reports) / total_staff)
        if total_staff else 0
    )
    avg_target_progress = (
        round(sum(item["targets"]["average_progress"] for item in staff_reports) / total_staff)
        if total_staff else 0
    )

    return {
        "store": {
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "manager_name": manager.get("full_name"),
        },
        "period": {
            "start_date": start.isoformat() if start else None,
            "end_date": end.isoformat() if end else None,
        },
        "summary": {
            "total_staff": total_staff,
            "average_health_score": avg_health_score,
            "high_risk_staff": len(high_risk_staff),
            "open_performance_alerts": total_open_alerts,
            "total_reward_points": total_reward_points,
            "assignment_completion": avg_assignment_completion,
            "course_completion": avg_course_completion,
            "average_quiz_score": avg_quiz_score,
            "target_progress": avg_target_progress,
        },
        "risk_staff": high_risk_staff,
        "staff_reports": staff_reports,
    }


@router.get("/manager/reports/staff-summary")
async def get_staff_summary_report(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    manager=Depends(get_current_manager),
):
    start = parse_date(start_date)
    end = parse_date(end_date)
    staff_members = get_store_staff(manager.get("store_code"))
    staff_reports = [build_staff_report(staff, start, end) for staff in staff_members]
    staff_reports.sort(key=lambda item: item["overall"]["health_score"], reverse=True)
    return staff_reports


@router.get("/manager/reports/staff/{staff_id}")
async def get_single_staff_report(
    staff_id: str,
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    manager=Depends(get_current_manager),
):
    start = parse_date(start_date)
    end = parse_date(end_date)
    staff = get_staff_by_id(staff_id)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    if staff.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="This staff member does not belong to your store")
    return build_staff_report(staff, start, end)


@router.get("/manager/reports/export")
async def export_store_report(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    manager=Depends(get_current_manager),
):
    start = parse_date(start_date)
    end = parse_date(end_date)
    staff_members = get_store_staff(manager.get("store_code"))
    staff_reports = [build_staff_report(staff, start, end) for staff in staff_members]

    csv_rows = []
    for report in staff_reports:
        csv_rows.append({
            "employee_code": report["staff"]["employee_code"],
            "staff_name": report["staff"]["full_name"],
            "health_score": report["overall"]["health_score"],
            "risk_level": report["overall"]["risk_level"],
            "present_days": report["attendance"]["present_days"],
            "late_days": report["attendance"]["late_days"],
            "assignment_completion": report["assignments"]["completion_percentage"],
            "course_completion": report["courses"]["completion_percentage"],
            "quiz_average_score": report["quizzes"]["average_score"],
            "target_progress": report["targets"]["average_progress"],
            "open_alerts": report["performance_alerts"]["open"],
            "reward_points": report["rewards"]["points"],
            "certificates": report["rewards"]["certificates"],
        })

    return {
        "file_type": "csv_ready_json",
        "store_code": manager.get("store_code"),
        "generated_at": datetime.utcnow().isoformat(),
        "rows": csv_rows,
    }


@router.get("/staff/reports/my-summary")
async def get_my_staff_report(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    staff=Depends(get_current_staff),
):
    start = parse_date(start_date)
    end = parse_date(end_date)
    return build_staff_report(staff, start, end)
