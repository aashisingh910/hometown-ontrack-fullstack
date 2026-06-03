from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException, BadRequestException
from .models import LearningPath, LearningPathCourse, LearningPathEnrollment
from .schemas import LearningPathOut, LearningPathCourseOut, CreateLearningPathRequest
from ..courses.models import Course, CourseProgress

router = APIRouter(tags=["learning_paths"])


def _build_path_out(path: LearningPath, enrollment: LearningPathEnrollment | None,
                    lp_courses: list, db: Session, user_id: str) -> LearningPathOut:
    course_outs = []
    completed_count = 0
    prev_completed = True  # first course always unlocked

    for lpc in sorted(lp_courses, key=lambda x: x.sort_order):
        course = db.query(Course).filter(Course.id == lpc.course_id).first()
        if not course:
            continue
        progress = db.query(CourseProgress).filter(
            CourseProgress.user_id == user_id,
            CourseProgress.course_id == lpc.course_id,
        ).first()
        is_completed = progress is not None and progress.status == "completed"
        if is_completed:
            completed_count += 1

        course_outs.append(LearningPathCourseOut(
            id=lpc.id,
            course_id=lpc.course_id,
            course_title=course.title,
            course_category=course.category,
            difficulty_level=course.difficulty_level,
            estimated_duration_minutes=course.estimated_duration_minutes,
            sort_order=lpc.sort_order,
            is_required=lpc.is_required,
            is_completed=is_completed,
            is_locked=not prev_completed,
            progress_percentage=progress.progress_percentage if progress else 0.0,
        ))
        prev_completed = is_completed

    total = len(course_outs)
    pct = round((completed_count / total * 100), 1) if total > 0 else 0.0

    return LearningPathOut(
        id=path.id,
        title=path.title,
        description=path.description,
        category=path.category,
        thumbnail_url=path.thumbnail_url,
        status=path.status,
        enrollment_status=enrollment.status if enrollment else "not_enrolled",
        progress_percentage=pct,
        total_courses=total,
        completed_courses=completed_count,
        courses=course_outs,
        enrolled_at=enrollment.enrolled_at if enrollment else None,
        completed_at=enrollment.completed_at if enrollment else None,
    )


@router.get("/learning-paths/my")
def my_learning_paths(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    enrollments = db.query(LearningPathEnrollment).filter(
        LearningPathEnrollment.user_id == current_user.id
    ).all()
    enrollment_map = {e.learning_path_id: e for e in enrollments}

    paths = db.query(LearningPath).filter(
        LearningPath.id.in_(list(enrollment_map.keys())),
        LearningPath.status == "active",
    ).all()

    result = []
    for path in paths:
        lp_courses = db.query(LearningPathCourse).filter(
            LearningPathCourse.learning_path_id == path.id
        ).all()
        result.append(_build_path_out(path, enrollment_map.get(path.id), lp_courses, db, current_user.id))

    return ApiResponse.ok(result)


@router.get("/learning-paths/{path_id}")
def get_learning_path(path_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    path = db.query(LearningPath).filter(LearningPath.id == path_id).first()
    if not path:
        raise NotFoundException("LearningPath")
    enrollment = db.query(LearningPathEnrollment).filter(
        LearningPathEnrollment.learning_path_id == path_id,
        LearningPathEnrollment.user_id == current_user.id,
    ).first()
    lp_courses = db.query(LearningPathCourse).filter(
        LearningPathCourse.learning_path_id == path_id
    ).all()
    return ApiResponse.ok(_build_path_out(path, enrollment, lp_courses, db, current_user.id))


@router.post("/learning-paths/{path_id}/enroll")
def enroll(path_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    path = db.query(LearningPath).filter(LearningPath.id == path_id).first()
    if not path:
        raise NotFoundException("LearningPath")
    existing = db.query(LearningPathEnrollment).filter(
        LearningPathEnrollment.learning_path_id == path_id,
        LearningPathEnrollment.user_id == current_user.id,
    ).first()
    if not existing:
        existing = LearningPathEnrollment(
            learning_path_id=path_id,
            user_id=current_user.id,
            status="in_progress",
        )
        db.add(existing)
        db.commit()
        db.refresh(existing)
    lp_courses = db.query(LearningPathCourse).filter(
        LearningPathCourse.learning_path_id == path_id
    ).all()
    return ApiResponse.ok(_build_path_out(path, existing, lp_courses, db, current_user.id), "Enrolled")


@router.post("/admin/learning-paths")
def create_learning_path(
    body: CreateLearningPathRequest,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "TRAINER")),
):
    path = LearningPath(
        title=body.title,
        description=body.description,
        category=body.category,
        thumbnail_url=body.thumbnail_url,
    )
    db.add(path)
    db.flush()
    for i, course_id in enumerate(body.course_ids):
        db.add(LearningPathCourse(
            learning_path_id=path.id,
            course_id=course_id,
            sort_order=i + 1,
        ))
    db.commit()
    db.refresh(path)
    lp_courses = db.query(LearningPathCourse).filter(
        LearningPathCourse.learning_path_id == path.id
    ).all()
    return ApiResponse.ok(_build_path_out(path, None, lp_courses, db, ""), "Learning path created")


@router.post("/admin/learning-paths/{path_id}/enroll-user")
def enroll_user(
    path_id: str,
    user_id: str,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "TRAINER", "STORE_MANAGER")),
):
    path = db.query(LearningPath).filter(LearningPath.id == path_id).first()
    if not path:
        raise NotFoundException("LearningPath")
    existing = db.query(LearningPathEnrollment).filter(
        LearningPathEnrollment.learning_path_id == path_id,
        LearningPathEnrollment.user_id == user_id,
    ).first()
    if not existing:
        db.add(LearningPathEnrollment(
            learning_path_id=path_id,
            user_id=user_id,
            status="enrolled",
        ))
        db.commit()
    return ApiResponse.ok(None, "User enrolled")
