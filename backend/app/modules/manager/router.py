from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pathlib import Path
import json as _json

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException, BadRequestException
from ...core.notifications import send_notification

from ..users.models import User
from ..assignments.models import Assignment, AssignmentSubmission
from ..documents.models import Document
from ..targets.models import Target
from ..attendance.models import Attendance
from ..courses.models import CourseProgress

from .models import Announcement, AnnouncementAcknowledgement, Ticket, TicketComment, Checklist
from .schemas import (
    StaffOut, StaffDetailOut, StaffStats,
    AssignmentCreateRequest, AssignmentOut, SubmissionOut, RejectRequest,
    AnnouncementCreateRequest, AnnouncementOut, AcknowledgementOut,
    DocumentOut, DocumentRejectRequest,
    TargetCreateRequest, TargetProgressOut,
    TicketOut, TicketStatusUpdate, TicketCommentRequest, TicketCommentOut,
    AttendanceReport, AttendanceSummaryItem, LowPerformerItem, PendingApprovalsReport,
    ChecklistCreateRequest, ChecklistOut,
)

router = APIRouter(prefix="/manager", tags=["manager"])

_MANAGER_ROLES = ("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN", "MANAGER")


_STORAGE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "storage"


def _read_storage(filename: str) -> list:
    path = _STORAGE_DIR / filename
    if not path.exists():
        return []
    try:
        return _json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return []


def _require_manager(
    current_user=Depends(get_current_active_user),
    _=Depends(require_roles(*_MANAGER_ROLES)),
):
    return current_user


# ── Dashboard ──────────────────────────────────────────────────────────────────

@router.get("/dashboard")
def manager_dashboard(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    store_code = getattr(current_user, "store_code", None)
    store_id = getattr(current_user, "store_id", None)

    # Team: prefer JSON storage (seeded data), fall back to PostgreSQL
    json_users = _read_storage("users.json")
    json_staff = [
        u for u in json_users
        if u.get("role") == "STAFF" and u.get("store_code") == store_code
    ]

    if json_staff:
        team_size = len(json_staff)
        staff_ids = [u["id"] for u in json_staff]
    else:
        sql_staff = (
            db.query(User)
            .filter(User.store_id == store_id, User.status == "active")
            .all()
        )
        team_size = len(sql_staff)
        staff_ids = [s.id for s in sql_staff]

    # Counts from PostgreSQL (zero when using JSON-only dev setup)
    pending_docs = db.query(Document).filter(
        Document.user_id.in_(staff_ids),
        Document.approval_status == "pending",
    ).count() if staff_ids else 0

    manager_assignment_ids = [
        a.id
        for a in db.query(Assignment.id)
        .filter(Assignment.assigned_by_id == current_user.id)
        .all()
    ]
    pending_subs = db.query(AssignmentSubmission).filter(
        AssignmentSubmission.assignment_id.in_(manager_assignment_ids),
        AssignmentSubmission.status == "submitted",
    ).count() if manager_assignment_ids else 0

    today = date.today()
    present_today = db.query(Attendance).filter(
        Attendance.store_id == store_id,
        Attendance.attendance_date == today,
    ).count() if store_id else 0

    targets = db.query(Target).filter(Target.store_id == store_id).all() if store_id else []
    avg_target = 0
    if targets:
        avg_target = round(
            sum(
                round((t.achieved_value / t.target_value * 100), 1) if t.target_value else 0
                for t in targets
            ) / len(targets)
        )

    total_pending = pending_docs + pending_subs
    attendance_pct = round((present_today / team_size) * 100) if team_size else 0

    return ApiResponse.ok(
        {
            "manager": {
                "id": current_user.id,
                "full_name": current_user.full_name,
                "email": getattr(current_user, "email", None),
                "store_code": store_code,
                "store_name": getattr(current_user, "store_name", None),
                "region": getattr(current_user, "region", None),
            },
            "team": {
                "team_size": team_size,
                "staff": [
                    {
                        "id": u["id"],
                        "full_name": u["full_name"],
                        "email": u.get("email"),
                        "employee_code": u.get("employee_code"),
                        "department": u.get("department"),
                        "designation": u.get("designation"),
                        "status": u.get("status"),
                    }
                    for u in json_staff
                ],
            },
            "attendance": {
                "present_today": present_today,
                "absent_today": max(team_size - present_today, 0),
                "attendance_percentage": attendance_pct,
            },
            "approvals": {
                "total_pending": total_pending,
                "pending_documents": pending_docs,
                "pending_submissions": pending_subs,
            },
            "targets": {
                "average_percentage": avg_target,
            },
        },
        "Dashboard fetched",
    )


# ── Team ───────────────────────────────────────────────────────────────────────

@router.get("/team")
def list_team(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    store_code = getattr(current_user, "store_code", None)
    store_id = getattr(current_user, "store_id", None)

    def _sanitize(u: dict) -> dict:
        s = dict(u)
        s.pop("password", None)
        s.pop("password_hash", None)
        return s

    # Prefer JSON storage team (seeded dev data)
    json_users = _read_storage("users.json")
    json_staff = [
        _sanitize(u) for u in json_users
        if u.get("role") == "STAFF" and u.get("store_code") == store_code
    ]

    manager_data = {
        "id": getattr(current_user, "id", None),
        "full_name": getattr(current_user, "full_name", ""),
        "email": getattr(current_user, "email", None),
        "store_code": store_code,
        "store_name": getattr(current_user, "store_name", None),
        "region": getattr(current_user, "region", None),
    }
    store_data = {
        "store_code": store_code,
        "store_name": getattr(current_user, "store_name", None),
        "region": getattr(current_user, "region", None),
        "city": getattr(current_user, "city", None),
        "state": getattr(current_user, "state", None),
    }

    if json_staff:
        return ApiResponse.ok(
            {"manager": manager_data, "store": store_data, "total": len(json_staff), "staff": json_staff},
            "Team fetched",
        )

    # Fall back to PostgreSQL
    staff = (
        db.query(User)
        .filter(User.store_id == store_id, User.status == "active")
        .all()
    )
    staff_out = [StaffOut.model_validate(s).model_dump() for s in staff]
    return ApiResponse.ok(
        {"manager": manager_data, "store": store_data, "total": len(staff_out), "staff": staff_out},
        "Team fetched",
    )


@router.get("/team/grouped")
def list_team_grouped(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    """Return the team structured as: store → managers → staff grouped by department."""
    store_code = getattr(current_user, "store_code", None)
    store_id = getattr(current_user, "store_id", None)
    role = getattr(current_user, "role", "MANAGER")

    def _sanitize(u: dict) -> dict:
        s = dict(u)
        s.pop("password", None)
        s.pop("password_hash", None)
        return s

    json_users = _read_storage("users.json")

    # Admins and regional managers can see all stores; store managers see their own store
    is_multi_store = role in ("ADMIN", "SUPER_ADMIN", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN")

    if is_multi_store:
        relevant = [_sanitize(u) for u in json_users if u.get("store_code")]
    else:
        relevant = [_sanitize(u) for u in json_users if u.get("store_code") == store_code]

    if not relevant:
        # Fall back to PostgreSQL
        query = db.query(User).filter(User.status == "active")
        if not is_multi_store:
            query = query.filter(User.store_id == store_id)
        relevant = [StaffOut.model_validate(u).model_dump() for u in query.all()]

    # Build grouped structure: store_code → {store info, managers[], departments{dept → staff[]}}
    stores_map: dict = {}
    for u in relevant:
        sc = u.get("store_code") or "UNASSIGNED"
        if sc not in stores_map:
            stores_map[sc] = {
                "store_code": sc,
                "store_name": u.get("store_name") or "",
                "city": u.get("city") or "",
                "state": u.get("state") or "",
                "zone": u.get("zone") or "",
                "managers": [],
                "departments": {},
                "staff_count": 0,
            }
        entry = stores_map[sc]
        u_role = (u.get("role") or "").upper()
        if u_role in ("MANAGER", "STORE_MANAGER"):
            entry["managers"].append(u)
        else:
            dept = (u.get("department") or "Other").strip()
            entry["departments"].setdefault(dept, []).append(u)
            entry["staff_count"] += 1

    # Convert departments dict → sorted list
    result_stores = []
    for sc, entry in sorted(stores_map.items()):
        dept_list = [
            {"department": dept, "staff": staff}
            for dept, staff in sorted(entry["departments"].items())
        ]
        result_stores.append({
            "store_code": entry["store_code"],
            "store_name": entry["store_name"],
            "city": entry["city"],
            "state": entry["state"],
            "zone": entry["zone"],
            "managers": entry["managers"],
            "departments": dept_list,
            "staff_count": entry["staff_count"],
        })

    return ApiResponse.ok(
        {
            "stores": result_stores,
            "total_stores": len(result_stores),
            "total_staff": sum(s["staff_count"] for s in result_stores),
            "total_managers": sum(len(s["managers"]) for s in result_stores),
        },
        "Grouped team fetched",
    )


@router.get("/team/{staff_id}")
def get_team_member(
    staff_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    store_code = getattr(current_user, "store_code", None)

    # Try JSON storage first
    json_users = _read_storage("users.json")
    json_staff = next(
        (u for u in json_users if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )
    if json_staff:
        if json_staff.get("store_code") != store_code:
            raise NotFoundException("Staff member")
        safe = dict(json_staff)
        safe.pop("password", None)
        safe.pop("password_hash", None)
        manager_data = {
            "id": getattr(current_user, "id", None),
            "full_name": getattr(current_user, "full_name", ""),
            "email": getattr(current_user, "email", None),
            "store_code": store_code,
            "store_name": getattr(current_user, "store_name", None),
            "region": getattr(current_user, "region", None),
        }
        return ApiResponse.ok({"staff": safe, "manager": manager_data}, "Staff detail fetched")

    staff = db.query(User).filter(
        User.id == staff_id,
        User.store_id == current_user.store_id,
        User.status == "active",
    ).first()
    if not staff:
        raise NotFoundException("Staff member")

    # Assignments stats
    total_assignments = db.query(Assignment).filter(
        Assignment.assigned_to_user_id == staff_id
    ).count()
    pending_assignments = db.query(Assignment).filter(
        Assignment.assigned_to_user_id == staff_id,
        Assignment.status.in_(["assigned", "in_progress"]),
    ).count()

    # Course stats
    total_courses = db.query(CourseProgress).filter(
        CourseProgress.user_id == staff_id
    ).count()
    completed_courses = db.query(CourseProgress).filter(
        CourseProgress.user_id == staff_id,
        CourseProgress.status == "completed",
    ).count()

    # Target stats
    total_targets = db.query(Target).filter(Target.user_id == staff_id).count()
    achieved_targets = db.query(Target).filter(
        Target.user_id == staff_id,
        Target.status == "achieved",
    ).count()

    stats = StaffStats(
        assignments_pending=pending_assignments,
        assignments_total=total_assignments,
        courses_completed=completed_courses,
        courses_total=total_courses,
        targets_total=total_targets,
        targets_achieved=achieved_targets,
    )
    return ApiResponse.ok(
        StaffDetailOut(staff=StaffOut.model_validate(staff), stats=stats),
        "Staff detail fetched",
    )


# ── Assignments ────────────────────────────────────────────────────────────────

@router.post("/assignments")
def create_assignment(
    body: AssignmentCreateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    assignment = Assignment(
        title=body.title,
        description=body.description,
        priority=body.priority,
        due_date=body.due_date,
        assignment_type=body.assignment_type,
        assigned_by_id=current_user.id,
        assigned_by_name=current_user.full_name,
        assigned_to_user_id=body.assigned_to_user_id,
        assigned_to_store_id=body.assigned_to_store_id or current_user.store_id,
        assigned_to_role=body.assigned_to_role,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return ApiResponse.ok(AssignmentOut.model_validate(assignment), "Assignment created")


@router.get("/assignments")
def list_assignments(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    items = (
        db.query(Assignment)
        .filter(Assignment.assigned_by_id == current_user.id)
        .order_by(Assignment.created_at.desc())
        .all()
    )
    return ApiResponse.ok([AssignmentOut.model_validate(a) for a in items], "Assignments fetched")


@router.get("/assignment-submissions")
def list_submissions(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    # Get all assignments created by this manager
    manager_assignment_ids = [
        a.id
        for a in db.query(Assignment.id)
        .filter(Assignment.assigned_by_id == current_user.id)
        .all()
    ]
    submissions = (
        db.query(AssignmentSubmission)
        .filter(AssignmentSubmission.assignment_id.in_(manager_assignment_ids))
        .order_by(AssignmentSubmission.submitted_at.desc())
        .all()
    )
    return ApiResponse.ok([SubmissionOut.model_validate(s) for s in submissions], "Submissions fetched")


@router.post("/assignment-submissions/{submission_id}/approve")
def approve_submission(
    submission_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    sub = db.query(AssignmentSubmission).filter(AssignmentSubmission.id == submission_id).first()
    if not sub:
        raise NotFoundException("Submission")
    sub.status = "approved"
    sub.form_status = "APPROVED"
    sub.reviewed_by_id = current_user.id
    sub.reviewed_at = datetime.now(timezone.utc)
    db.query(Assignment).filter(Assignment.id == sub.assignment_id).update({"status": "approved"})
    assignment = db.query(Assignment).filter(Assignment.id == sub.assignment_id).first()
    send_notification(
        db, sub.user_id,
        title="Assignment submission approved",
        message=f"Your submission for \"{assignment.title if assignment else 'assignment'}\" was approved by your manager.",
        notification_type="assignment",
        deep_link="staff/assignments",
    )
    db.commit()
    return ApiResponse.ok(SubmissionOut.model_validate(sub), "Submission approved")


@router.post("/assignment-submissions/{submission_id}/reject")
def reject_submission(
    submission_id: str,
    body: RejectRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    sub = db.query(AssignmentSubmission).filter(AssignmentSubmission.id == submission_id).first()
    if not sub:
        raise NotFoundException("Submission")
    sub.status = "rejected"
    sub.form_status = "REJECTED"
    sub.reviewed_by_id = current_user.id
    sub.review_remarks = body.remarks
    sub.reviewed_at = datetime.now(timezone.utc)
    db.query(Assignment).filter(Assignment.id == sub.assignment_id).update({"status": "rejected"})
    assignment = db.query(Assignment).filter(Assignment.id == sub.assignment_id).first()
    send_notification(
        db, sub.user_id,
        title="Assignment submission rejected",
        message=f"Your submission for \"{assignment.title if assignment else 'assignment'}\" was rejected. Reason: {body.remarks or 'See remarks.'}",
        notification_type="assignment",
        deep_link="staff/assignments",
    )
    db.commit()
    return ApiResponse.ok(SubmissionOut.model_validate(sub), "Submission rejected")


# ── Announcements ──────────────────────────────────────────────────────────────

@router.post("/announcements")
def create_announcement(
    body: AnnouncementCreateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    announcement = Announcement(
        title=body.title,
        description=body.description,
        announcement_type=body.announcement_type,
        priority=body.priority,
        expiry_date=body.expiry_date,
        require_acknowledgement=body.require_acknowledgement,
        created_by_id=current_user.id,
        target_store_id=body.target_store_id or current_user.store_id,
        target_role=body.target_role,
    )
    db.add(announcement)
    db.commit()
    db.refresh(announcement)
    return ApiResponse.ok(AnnouncementOut.model_validate(announcement), "Announcement created")


@router.get("/announcements")
def list_announcements(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    items = (
        db.query(Announcement)
        .filter(Announcement.created_by_id == current_user.id)
        .order_by(Announcement.created_at.desc())
        .all()
    )
    return ApiResponse.ok([AnnouncementOut.model_validate(a) for a in items], "Announcements fetched")


@router.get("/announcements/{announcement_id}/acknowledgements")
def list_acknowledgements(
    announcement_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    ann = db.query(Announcement).filter(
        Announcement.id == announcement_id,
        Announcement.created_by_id == current_user.id,
    ).first()
    if not ann:
        raise NotFoundException("Announcement")
    acks = (
        db.query(AnnouncementAcknowledgement)
        .filter(AnnouncementAcknowledgement.announcement_id == announcement_id)
        .all()
    )
    return ApiResponse.ok([AcknowledgementOut.model_validate(a) for a in acks], "Acknowledgements fetched")


# ── Documents ──────────────────────────────────────────────────────────────────

@router.get("/documents/pending")
def list_pending_documents(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    # Get all staff user_ids in manager's store
    store_user_ids = [
        u.id
        for u in db.query(User.id)
        .filter(User.store_id == current_user.store_id, User.status == "active")
        .all()
    ]
    docs = (
        db.query(Document)
        .filter(
            Document.user_id.in_(store_user_ids),
            Document.approval_status == "pending",
        )
        .order_by(Document.created_at.desc())
        .all()
    )
    return ApiResponse.ok([DocumentOut.model_validate(d) for d in docs], "Pending documents fetched")


@router.post("/documents/{document_id}/approve")
def approve_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise NotFoundException("Document")
    doc.approval_status = "approved"
    doc.form_status = "APPROVED"
    doc.approved_by_id = current_user.id
    doc.approved_at = datetime.now(timezone.utc)
    send_notification(
        db, doc.user_id,
        title="Document approved",
        message=f"Your document \"{doc.file_name}\" has been approved by your manager.",
        notification_type="document",
        deep_link="staff/documents",
    )
    db.commit()
    return ApiResponse.ok(DocumentOut.model_validate(doc), "Document approved")


@router.post("/documents/{document_id}/reject")
def reject_document(
    document_id: str,
    body: DocumentRejectRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise NotFoundException("Document")
    doc.approval_status = "rejected"
    doc.form_status = "REJECTED"
    doc.approved_by_id = current_user.id
    doc.approved_at = datetime.now(timezone.utc)
    doc.rejection_reason = body.reason
    send_notification(
        db, doc.user_id,
        title="Document rejected",
        message=f"Your document \"{doc.file_name}\" was rejected. Reason: {body.reason or 'See remarks.'}",
        notification_type="document",
        deep_link="staff/documents",
    )
    db.commit()
    return ApiResponse.ok(DocumentOut.model_validate(doc), "Document rejected")


# ── Targets ────────────────────────────────────────────────────────────────────

@router.post("/targets")
def create_target(
    body: TargetCreateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    target = Target(
        user_id=body.user_id,
        store_id=current_user.store_id,
        target_type=body.target_type,
        metric_type=body.metric_type,
        category=body.category,
        period_type=body.period_type,
        period_start=body.period_start,
        period_end=body.period_end,
        target_value=body.target_value,
        unit=body.unit,
        created_by_id=current_user.id,
    )
    db.add(target)
    db.commit()
    db.refresh(target)
    return ApiResponse.ok(_target_progress_out(target), "Target created")


@router.get("/targets")
def list_targets(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    targets = (
        db.query(Target)
        .filter(Target.store_id == current_user.store_id)
        .order_by(Target.created_at.desc())
        .all()
    )
    return ApiResponse.ok([_target_progress_out(t) for t in targets], "Targets fetched")


@router.get("/targets/progress")
def targets_progress(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    targets = (
        db.query(Target)
        .filter(Target.store_id == current_user.store_id)
        .all()
    )
    return ApiResponse.ok([_target_progress_out(t) for t in targets], "Target progress fetched")


def _target_progress_out(t: Target) -> TargetProgressOut:
    pct = round((t.achieved_value / t.target_value * 100), 1) if t.target_value else 0.0
    return TargetProgressOut(
        id=t.id,
        user_id=t.user_id,
        target_type=t.target_type,
        metric_type=t.metric_type,
        category=t.category,
        period_type=t.period_type,
        period_start=t.period_start,
        period_end=t.period_end,
        target_value=t.target_value,
        achieved_value=t.achieved_value,
        achievement_percentage=pct,
        unit=t.unit,
        status=t.status,
    )


# ── Tickets ────────────────────────────────────────────────────────────────────

@router.get("/tickets")
def list_tickets(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    tickets = (
        db.query(Ticket)
        .filter(Ticket.store_id == current_user.store_id)
        .order_by(Ticket.created_at.desc())
        .all()
    )
    return ApiResponse.ok([TicketOut.model_validate(t) for t in tickets], "Tickets fetched")


@router.put("/tickets/{ticket_id}/status")
def update_ticket_status(
    ticket_id: str,
    body: TicketStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    ticket = db.query(Ticket).filter(
        Ticket.id == ticket_id,
        Ticket.store_id == current_user.store_id,
    ).first()
    if not ticket:
        raise NotFoundException("Ticket")
    ticket.status = body.status
    db.commit()
    return ApiResponse.ok(TicketOut.model_validate(ticket), "Ticket status updated")


@router.post("/tickets/{ticket_id}/comments")
def add_ticket_comment(
    ticket_id: str,
    body: TicketCommentRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundException("Ticket")
    comment = TicketComment(
        ticket_id=ticket_id,
        user_id=current_user.id,
        comment=body.comment,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return ApiResponse.ok(TicketCommentOut.model_validate(comment), "Comment added")


# ── Reports ────────────────────────────────────────────────────────────────────

@router.get("/reports/team-attendance")
def team_attendance_report(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    today = date.today()
    store_staff = (
        db.query(User)
        .filter(User.store_id == current_user.store_id, User.status == "active")
        .all()
    )
    staff_ids = {s.id: s for s in store_staff}

    attendance_records = (
        db.query(Attendance)
        .filter(
            Attendance.store_id == current_user.store_id,
            Attendance.attendance_date == today,
        )
        .all()
    )
    attended_ids = {r.user_id for r in attendance_records}

    records = []
    for att in attendance_records:
        staff = staff_ids.get(att.user_id)
        records.append(
            AttendanceSummaryItem(
                user_id=att.user_id,
                full_name=staff.full_name if staff else "Unknown",
                status=att.status,
                check_in_time=att.check_in_time,
                check_out_time=att.check_out_time,
            )
        )
    # Add absent entries for staff with no record today
    for uid, s in staff_ids.items():
        if uid not in attended_ids:
            records.append(
                AttendanceSummaryItem(
                    user_id=uid,
                    full_name=s.full_name,
                    status="absent",
                )
            )

    report = AttendanceReport(
        date=today.isoformat(),
        total_staff=len(store_staff),
        present=len(attended_ids),
        absent=len(store_staff) - len(attended_ids),
        records=records,
    )
    return ApiResponse.ok(report, "Attendance report fetched")


@router.get("/reports/low-performers")
def low_performers_report(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    targets = (
        db.query(Target)
        .filter(Target.store_id == current_user.store_id)
        .all()
    )
    low_performers = []
    seen = set()
    for t in targets:
        pct = round((t.achieved_value / t.target_value * 100), 1) if t.target_value else 0.0
        if pct < 50 and t.user_id not in seen:
            user = db.query(User).filter(User.id == t.user_id).first()
            if user:
                low_performers.append(
                    LowPerformerItem(
                        user_id=t.user_id,
                        full_name=user.full_name,
                        achievement_percentage=pct,
                        target_category=t.category,
                    )
                )
                seen.add(t.user_id)
    return ApiResponse.ok(low_performers, "Low performers fetched")


# ── Checklists ─────────────────────────────────────────────────────────────────

@router.get("/checklists")
def list_checklists(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    items = (
        db.query(Checklist)
        .filter(Checklist.store_id == current_user.store_id)
        .order_by(Checklist.created_at.desc())
        .all()
    )
    return ApiResponse.ok([ChecklistOut.model_validate(c) for c in items], "Checklists fetched")


@router.post("/checklists")
def create_checklist(
    body: ChecklistCreateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    checklist = Checklist(
        title=body.title,
        description=body.description,
        items=[item.model_dump() for item in body.items],
        created_by_id=current_user.id,
        store_id=current_user.store_id,
    )
    db.add(checklist)
    db.commit()
    db.refresh(checklist)
    return ApiResponse.ok(ChecklistOut.model_validate(checklist), "Checklist created")


@router.get("/reports/pending-approvals")
def pending_approvals_report(
    db: Session = Depends(get_db),
    current_user=Depends(_require_manager),
):
    store_user_ids = [
        u.id
        for u in db.query(User.id)
        .filter(User.store_id == current_user.store_id, User.status == "active")
        .all()
    ]
    pending_docs = db.query(Document).filter(
        Document.user_id.in_(store_user_ids),
        Document.approval_status == "pending",
    ).count()

    manager_assignment_ids = [
        a.id
        for a in db.query(Assignment.id)
        .filter(Assignment.assigned_by_id == current_user.id)
        .all()
    ]
    pending_subs = db.query(AssignmentSubmission).filter(
        AssignmentSubmission.assignment_id.in_(manager_assignment_ids),
        AssignmentSubmission.status == "submitted",
    ).count()

    report = PendingApprovalsReport(
        pending_documents=pending_docs,
        pending_submissions=pending_subs,
        total=pending_docs + pending_subs,
    )
    return ApiResponse.ok(report, "Pending approvals fetched")
