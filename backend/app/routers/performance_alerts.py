from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, read_json, write_json


router = APIRouter()


AlertType = Literal[
    "low_attendance",
    "late_check_in",
    "pending_assignment",
    "pending_course",
    "failed_quiz",
    "low_target",
    "urgent_ticket",
    "checklist_issue",
    "skill_gap",
    "document_issue",
    "general",
]

AlertSeverity = Literal["low", "medium", "high", "critical"]

AlertStatus = Literal["open", "resolved", "escalated"]


class AlertResolvePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    resolution_note: str = Field(..., min_length=3, max_length=1500)


class AlertEscalatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    escalation_note: str = Field(..., min_length=3, max_length=1500)
    escalated_to: Optional[str] = Field(default="Head Office", max_length=150)


def get_store_staff(manager: dict) -> list[dict]:
    users = read_json("users.json")
    return [
        user
        for user in users
        if user.get("role") == "STAFF"
        and user.get("store_code") == manager.get("store_code")
        and user.get("status", "active") == "active"
    ]


def alert_exists(alerts: list[dict], staff_id: str, alert_type: str, source_id: str | None):
    return any(
        item
        for item in alerts
        if item.get("staff_id") == staff_id
        and item.get("alert_type") == alert_type
        and item.get("source_id") == source_id
        and item.get("status") == "open"
    )


def create_alert_if_not_exists(
    existing_alerts: list[dict],
    *,
    staff: dict,
    manager: dict,
    alert_type: AlertType,
    severity: AlertSeverity,
    title: str,
    description: str,
    source_module: str,
    source_id: str | None = None,
    recommended_action: str,
):
    if alert_exists(existing_alerts, staff.get("id"), alert_type, source_id):
        return None

    alert = append_item(
        "performance_alerts.json",
        {
            "alert_type": alert_type,
            "severity": severity,
            "title": title,
            "description": description,
            "recommended_action": recommended_action,
            "source_module": source_module,
            "source_id": source_id,
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "store_id": staff.get("store_id"),
            "store_name": staff.get("store_name"),
            "manager_id": manager.get("id"),
            "manager_name": manager.get("full_name"),
            "status": "open",
            "resolution_note": None,
            "resolved_by": None,
            "resolved_by_name": None,
            "resolved_at": None,
            "escalation_note": None,
            "escalated_to": None,
            "escalated_by": None,
            "escalated_by_name": None,
            "escalated_at": None,
        },
        id_prefix="performance-alert",
    )

    existing_alerts.append(alert)
    return alert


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


@router.post("/manager/performance-alerts/generate")
async def generate_performance_alerts(manager=Depends(get_current_manager)):
    staff_members = get_store_staff(manager)
    alerts = read_json("performance_alerts.json")

    attendance = read_json("attendance.json")
    assignments = read_json("assignments.json")
    assignment_submissions = read_json("assignment_submissions.json")
    courses = read_json("courses.json")
    course_progress = read_json("course_progress.json")
    quiz_attempts = read_json("quiz_attempts.json")
    tickets = read_json("tickets.json")
    checklist_submissions = read_json("checklist_submissions.json")
    skill_ratings = read_json("skill_ratings.json")
    documents = read_json("documents.json")
    targets = read_json("targets.json")

    generated_alerts = []
    today = date.today()
    last_7_days = today - timedelta(days=7)

    for staff in staff_members:
        staff_id = staff.get("id")

        # 1. Attendance alerts
        recent_attendance = [
            item for item in attendance
            if item.get("staff_id") == staff_id
            and parse_date(item.get("attendance_date")) is not None
            and parse_date(item.get("attendance_date")) >= last_7_days
        ]

        late_count = len([
            item for item in recent_attendance
            if item.get("attendance_status") == "late"
        ])

        if len(recent_attendance) < 4:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="low_attendance",
                severity="high",
                title="Low attendance in last 7 days",
                description=f"{staff.get('full_name')} has only {len(recent_attendance)} attendance record(s) in the last 7 days.",
                source_module="attendance",
                source_id=f"{staff_id}-low-attendance-{today.isoformat()}",
                recommended_action="Check attendance reason and ask staff to regularize attendance.",
            )
            if alert:
                generated_alerts.append(alert)

        if late_count >= 2:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="late_check_in",
                severity="medium",
                title="Repeated late check-ins",
                description=f"{staff.get('full_name')} has {late_count} late check-in(s) in the last 7 days.",
                source_module="attendance",
                source_id=f"{staff_id}-late-{today.isoformat()}",
                recommended_action="Discuss punctuality and record late check-in reason.",
            )
            if alert:
                generated_alerts.append(alert)

        # 2. Pending assignments
        store_assignments = [
            item for item in assignments
            if item.get("store_code") == manager.get("store_code")
            and item.get("status", "active") == "active"
        ]
        staff_submitted_assignment_ids = {
            item.get("assignment_id")
            for item in assignment_submissions
            if item.get("staff_id") == staff_id
        }
        pending_assignments = [
            item for item in store_assignments
            if item.get("id") not in staff_submitted_assignment_ids
        ]
        if len(pending_assignments) >= 2:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="pending_assignment",
                severity="medium",
                title="Multiple pending assignments",
                description=f"{staff.get('full_name')} has {len(pending_assignments)} pending assignment(s).",
                source_module="assignments",
                source_id=f"{staff_id}-pending-assignments",
                recommended_action="Remind staff to complete pending assignments.",
            )
            if alert:
                generated_alerts.append(alert)

        # 3. Pending courses
        store_courses = [
            item for item in courses
            if item.get("store_code") == manager.get("store_code")
            and item.get("status", "active") == "active"
        ]
        completed_course_ids = {
            item.get("course_id")
            for item in course_progress
            if item.get("staff_id") == staff_id and item.get("status") == "completed"
        }
        pending_courses = [
            item for item in store_courses
            if item.get("id") not in completed_course_ids
        ]
        if len(pending_courses) >= 2:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="pending_course",
                severity="medium",
                title="Pending training courses",
                description=f"{staff.get('full_name')} has {len(pending_courses)} incomplete course(s).",
                source_module="courses",
                source_id=f"{staff_id}-pending-courses",
                recommended_action="Ask staff to complete assigned learning courses.",
            )
            if alert:
                generated_alerts.append(alert)

        # 4. Failed quizzes
        failed_quizzes = [
            item for item in quiz_attempts
            if item.get("staff_id") == staff_id and item.get("passed") is False
        ]
        for failed in failed_quizzes:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="failed_quiz",
                severity="high",
                title="Failed quiz attempt",
                description=f"{staff.get('full_name')} failed quiz: {failed.get('quiz_title')} with {failed.get('percentage')}%.",
                source_module="quizzes",
                source_id=failed.get("id"),
                recommended_action="Assign refresher course or one-to-one coaching.",
            )
            if alert:
                generated_alerts.append(alert)

        # 5. Urgent tickets
        urgent_tickets = [
            item for item in tickets
            if item.get("staff_id") == staff_id
            and item.get("priority") == "urgent"
            and item.get("status") in ["open", "in_progress", "escalated"]
        ]
        for ticket in urgent_tickets:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="urgent_ticket",
                severity="critical",
                title="Urgent ticket open",
                description=f"Urgent ticket open: {ticket.get('title')}",
                source_module="tickets",
                source_id=ticket.get("id"),
                recommended_action="Resolve or escalate the urgent ticket immediately.",
            )
            if alert:
                generated_alerts.append(alert)

        # 6. Checklist issues
        staff_checklist_issues = [
            item for item in checklist_submissions
            if item.get("staff_id") == staff_id
            and int(item.get("issue_count") or 0) > 0
        ]
        for submission in staff_checklist_issues:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="checklist_issue",
                severity="medium",
                title="Checklist submitted with issues",
                description=f"{submission.get('checklist_title')} has {submission.get('issue_count')} issue(s).",
                source_module="checklists",
                source_id=submission.get("id"),
                recommended_action="Review checklist remarks and assign corrective action.",
            )
            if alert:
                generated_alerts.append(alert)

        # 7. Skill gap
        low_skill_ratings = [
            item for item in skill_ratings
            if item.get("staff_id") == staff_id
            and item.get("competency_level") in ["critical", "needs_improvement"]
        ]
        for rating in low_skill_ratings:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="skill_gap",
                severity="high",
                title="Skill gap detected",
                description=f"{staff.get('full_name')} competency level is {rating.get('competency_level')} in {rating.get('matrix_title')}.",
                source_module="skills",
                source_id=rating.get("id"),
                recommended_action="Assign coaching, course, or focused skill improvement plan.",
            )
            if alert:
                generated_alerts.append(alert)

        # 8. Document issues
        rejected_docs = [
            item for item in documents
            if item.get("staff_id") == staff_id and item.get("status") == "rejected"
        ]
        for doc in rejected_docs:
            alert = create_alert_if_not_exists(
                alerts,
                staff=staff,
                manager=manager,
                alert_type="document_issue",
                severity="medium",
                title="Rejected document pending correction",
                description=f"{doc.get('document_type')} was rejected for {staff.get('full_name')}.",
                source_module="documents",
                source_id=doc.get("id"),
                recommended_action="Ask staff to resubmit the correct document.",
            )
            if alert:
                generated_alerts.append(alert)

        # 9. Target alerts
        staff_targets = [
            item for item in targets
            if item.get("staff_id") == staff_id or item.get("assigned_to") == staff_id
        ]
        for target in staff_targets:
            achievement = int(
                target.get("achievement_percentage") or target.get("progress_percentage") or 0
            )
            if achievement < 50:
                alert = create_alert_if_not_exists(
                    alerts,
                    staff=staff,
                    manager=manager,
                    alert_type="low_target",
                    severity="high",
                    title="Low target achievement",
                    description=f"{staff.get('full_name')} target achievement is only {achievement}%.",
                    source_module="targets",
                    source_id=target.get("id"),
                    recommended_action="Review target plan and provide sales support.",
                )
                if alert:
                    generated_alerts.append(alert)

    return {
        "generated_count": len(generated_alerts),
        "alerts": generated_alerts,
    }


@router.get("/manager/performance-alerts")
async def get_manager_performance_alerts(manager=Depends(get_current_manager)):
    alerts = read_json("performance_alerts.json")
    store_alerts = [
        item for item in alerts
        if item.get("store_code") == manager.get("store_code")
    ]

    severity_order = {"critical": 1, "high": 2, "medium": 3, "low": 4}
    status_order = {"open": 1, "escalated": 2, "resolved": 3}

    store_alerts.sort(
        key=lambda item: (
            status_order.get(item.get("status"), 99),
            severity_order.get(item.get("severity"), 99),
            item.get("created_at") or "",
        )
    )

    summary = {
        "total": len(store_alerts),
        "open": len([item for item in store_alerts if item.get("status") == "open"]),
        "escalated": len([item for item in store_alerts if item.get("status") == "escalated"]),
        "resolved": len([item for item in store_alerts if item.get("status") == "resolved"]),
        "critical": len([item for item in store_alerts if item.get("severity") == "critical"]),
        "high": len([item for item in store_alerts if item.get("severity") == "high"]),
    }

    return {"summary": summary, "alerts": store_alerts}


@router.post("/manager/performance-alerts/{alert_id}/resolve")
async def resolve_performance_alert(
    alert_id: str,
    payload: AlertResolvePayload,
    manager=Depends(get_current_manager),
):
    alerts = read_json("performance_alerts.json")
    alert_index = next(
        (index for index, item in enumerate(alerts) if item.get("id") == alert_id),
        None,
    )
    if alert_index is None:
        raise HTTPException(status_code=404, detail="Performance alert not found")

    alert = alerts[alert_index]
    if alert.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="This alert does not belong to your store")

    updated_alert = {
        **alert,
        "status": "resolved",
        "resolution_note": payload.resolution_note.strip(),
        "resolved_by": manager.get("id"),
        "resolved_by_name": manager.get("full_name"),
        "resolved_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    alerts[alert_index] = updated_alert
    write_json("performance_alerts.json", alerts)
    return updated_alert


@router.post("/manager/performance-alerts/{alert_id}/escalate")
async def escalate_performance_alert(
    alert_id: str,
    payload: AlertEscalatePayload,
    manager=Depends(get_current_manager),
):
    alerts = read_json("performance_alerts.json")
    alert_index = next(
        (index for index, item in enumerate(alerts) if item.get("id") == alert_id),
        None,
    )
    if alert_index is None:
        raise HTTPException(status_code=404, detail="Performance alert not found")

    alert = alerts[alert_index]
    if alert.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="This alert does not belong to your store")

    updated_alert = {
        **alert,
        "status": "escalated",
        "escalation_note": payload.escalation_note.strip(),
        "escalated_to": payload.escalated_to or "Head Office",
        "escalated_by": manager.get("id"),
        "escalated_by_name": manager.get("full_name"),
        "escalated_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    alerts[alert_index] = updated_alert
    write_json("performance_alerts.json", alerts)
    return updated_alert


@router.get("/staff/performance-alerts/my")
async def get_my_performance_alerts(staff=Depends(get_current_staff)):
    alerts = read_json("performance_alerts.json")
    my_alerts = [
        item for item in alerts if item.get("staff_id") == staff.get("id")
    ]
    my_alerts.sort(
        key=lambda item: (
            item.get("status") == "resolved",
            item.get("created_at") or "",
        )
    )
    return my_alerts
