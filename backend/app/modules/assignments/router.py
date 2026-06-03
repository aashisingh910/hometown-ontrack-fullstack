from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException
from ...core.notifications import send_notification, get_store_manager_id
from .models import Assignment, AssignmentSubmission
from .schemas import AssignmentOut, AssignmentCreate, SubmitAssignmentRequest, SubmissionOut

router = APIRouter(tags=["assignments"])


@router.get("/assignments/my")
def my_assignments(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    items = db.query(Assignment).filter(
        (Assignment.assigned_to_user_id == current_user.id) |
        (Assignment.assigned_to_store_id == current_user.store_id) |
        (Assignment.assigned_to_role == current_user.role)
    ).order_by(Assignment.created_at.desc()).all()
    return ApiResponse.ok([AssignmentOut.model_validate(a) for a in items])


@router.get("/assignments/{assignment_id}")
def get_assignment(assignment_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    a = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not a:
        raise NotFoundException("Assignment")
    return ApiResponse.ok(AssignmentOut.model_validate(a))


@router.post("/assignments/{assignment_id}/submit")
def submit_assignment(
    assignment_id: str,
    body: SubmitAssignmentRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    a = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not a:
        raise NotFoundException("Assignment")

    if body.idempotency_key:
        existing_sub = db.query(AssignmentSubmission).filter(
            AssignmentSubmission.idempotency_key == body.idempotency_key
        ).first()
        if existing_sub:
            return ApiResponse.ok(SubmissionOut.model_validate(existing_sub), "Assignment submitted")

    sub = AssignmentSubmission(
        assignment_id=assignment_id,
        user_id=current_user.id,
        comment=body.comment,
        file_url=body.file_url,
        idempotency_key=body.idempotency_key,
        status="submitted",
        form_status="SUBMITTED",
    )
    db.add(sub)
    a.status = "submitted"
    db.flush()

    mgr_id = get_store_manager_id(current_user.store_id, db)
    if mgr_id:
        send_notification(
            db, mgr_id,
            title=f"Assignment submitted by {current_user.full_name}",
            message=f"{current_user.full_name} submitted \"{a.title}\" for review.",
            notification_type="assignment",
            deep_link="manager/approvals",
        )

    db.commit()
    db.refresh(sub)
    return ApiResponse.ok(SubmissionOut.model_validate(sub), "Assignment submitted")


@router.post("/admin/assignments")
def create_assignment(
    body: AssignmentCreate,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
    _=Depends(require_roles("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN")),
):
    a = Assignment(
        **body.model_dump(),
        assigned_by_id=current_user.id,
        assigned_by_name=current_user.full_name,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return ApiResponse.ok(AssignmentOut.model_validate(a), "Assignment created")
