from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException, BadRequestException
from .models import Course, CourseModule, CourseLesson, LessonProgress, CourseAssignment, CourseProgress
from .schemas import (CourseOut, CourseCreate, AssignCourseRequest, UpdateProgressRequest,
                      ModuleOut, LessonOut, ModuleCreate, LessonCreate, CompleteLessonRequest)

router = APIRouter(tags=["courses"])


def _lesson_out(lesson: CourseLesson, completed: bool) -> LessonOut:
    return LessonOut(
        id=lesson.id, module_id=lesson.module_id, course_id=lesson.course_id,
        title=lesson.title, lesson_type=lesson.lesson_type, content=lesson.content,
        video_url=lesson.video_url, pdf_url=lesson.pdf_url,
        duration_minutes=lesson.duration_minutes, sort_order=lesson.sort_order,
        is_mandatory=lesson.is_mandatory, is_completed=completed,
    )


def _course_to_out(course: Course, progress: CourseProgress | None,
                   modules: list[ModuleOut] | None = None) -> CourseOut:
    return CourseOut(
        id=course.id, title=course.title, description=course.description,
        category=course.category, thumbnail_url=course.thumbnail_url,
        difficulty_level=course.difficulty_level,
        estimated_duration_minutes=course.estimated_duration_minutes,
        passing_score=course.passing_score, certificate_enabled=course.certificate_enabled,
        status=course.status,
        progress_percentage=progress.progress_percentage if progress else 0.0,
        progress_status=progress.status if progress else "not_started",
        modules=modules or [],
    )


def _get_modules_with_lessons(course_id: str, user_id: str, db: Session) -> list[ModuleOut]:
    modules = db.query(CourseModule).filter(
        CourseModule.course_id == course_id
    ).order_by(CourseModule.sort_order).all()

    completed_lesson_ids = {
        lp.lesson_id for lp in db.query(LessonProgress).filter(
            LessonProgress.user_id == user_id,
            LessonProgress.course_id == course_id,
            LessonProgress.completed == True,
        ).all()
    }

    result = []
    for mod in modules:
        lessons = db.query(CourseLesson).filter(
            CourseLesson.module_id == mod.id
        ).order_by(CourseLesson.sort_order).all()
        result.append(ModuleOut(
            id=mod.id, course_id=mod.course_id, title=mod.title,
            description=mod.description, sort_order=mod.sort_order,
            lessons=[_lesson_out(l, l.id in completed_lesson_ids) for l in lessons],
        ))
    return result


@router.get("/courses/my")
def my_courses(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    assignments = db.query(CourseAssignment).filter(CourseAssignment.user_id == current_user.id).all()
    course_ids = [a.course_id for a in assignments]
    courses = db.query(Course).filter(Course.id.in_(course_ids), Course.status == "active").all()

    result = []
    for course in courses:
        progress = db.query(CourseProgress).filter(
            CourseProgress.user_id == current_user.id,
            CourseProgress.course_id == course.id,
        ).first()
        result.append(_course_to_out(course, progress))
    return ApiResponse.ok(result)


@router.get("/courses/{course_id}")
def get_course(course_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise NotFoundException("Course")
    progress = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id,
        CourseProgress.course_id == course_id,
    ).first()
    modules = _get_modules_with_lessons(course_id, current_user.id, db)
    return ApiResponse.ok(_course_to_out(course, progress, modules))


@router.post("/courses/{course_id}/start")
def start_course(course_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise NotFoundException("Course")
    progress = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id,
        CourseProgress.course_id == course_id,
    ).first()
    if not progress:
        progress = CourseProgress(
            user_id=current_user.id, course_id=course_id,
            status="in_progress", started_at=datetime.now(timezone.utc),
        )
        db.add(progress)
        db.commit()
    modules = _get_modules_with_lessons(course_id, current_user.id, db)
    return ApiResponse.ok(_course_to_out(course, progress, modules), "Course started")


@router.post("/courses/{course_id}/lessons/{lesson_id}/complete")
def complete_lesson(
    course_id: str,
    lesson_id: str,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    lesson = db.query(CourseLesson).filter(
        CourseLesson.id == lesson_id, CourseLesson.course_id == course_id
    ).first()
    if not lesson:
        raise NotFoundException("Lesson")

    existing = db.query(LessonProgress).filter(
        LessonProgress.user_id == current_user.id,
        LessonProgress.lesson_id == lesson_id,
    ).first()
    if not existing:
        db.add(LessonProgress(
            user_id=current_user.id, course_id=course_id, lesson_id=lesson_id,
            completed=True, completed_at=datetime.now(timezone.utc),
        ))

    # Recalculate course progress
    total_mandatory = db.query(CourseLesson).filter(
        CourseLesson.course_id == course_id, CourseLesson.is_mandatory == True
    ).count()
    completed_count = db.query(LessonProgress).filter(
        LessonProgress.user_id == current_user.id,
        LessonProgress.course_id == course_id,
        LessonProgress.completed == True,
    ).count()

    pct = round(min((completed_count / total_mandatory * 100), 100.0), 1) if total_mandatory > 0 else 100.0
    is_complete = pct >= 100.0

    progress = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id, CourseProgress.course_id == course_id
    ).first()
    if not progress:
        progress = CourseProgress(user_id=current_user.id, course_id=course_id,
                                  started_at=datetime.now(timezone.utc))
        db.add(progress)

    progress.progress_percentage = pct
    progress.status = "completed" if is_complete else "in_progress"
    if is_complete and not progress.completed_at:
        progress.completed_at = datetime.now(timezone.utc)

    db.commit()
    return ApiResponse.ok({
        "lesson_id": lesson_id,
        "progress_percentage": pct,
        "course_status": progress.status,
    }, "Lesson completed")


@router.post("/courses/{course_id}/progress")
def update_progress(
    course_id: str,
    body: UpdateProgressRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    progress = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id,
        CourseProgress.course_id == course_id,
    ).first()
    if not progress:
        raise BadRequestException("Course not started. Call /start first.")
    progress.progress_percentage = min(body.progress_percentage, 100.0)
    if body.status:
        progress.status = body.status
    if body.progress_percentage >= 100:
        progress.status = "completed"
        progress.completed_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse.ok({"progress_percentage": progress.progress_percentage, "status": progress.status})


@router.post("/admin/courses")
def create_course(
    body: CourseCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "TRAINER")),
):
    course = Course(**body.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return ApiResponse.ok(_course_to_out(course, None), "Course created")


@router.post("/admin/courses/{course_id}/modules")
def add_module(
    course_id: str,
    body: ModuleCreate,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "TRAINER")),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise NotFoundException("Course")
    module = CourseModule(
        course_id=course_id,
        title=body.title,
        description=body.description,
        sort_order=body.sort_order,
    )
    db.add(module)
    db.flush()
    for lesson_data in body.lessons:
        db.add(CourseLesson(module_id=module.id, course_id=course_id, **lesson_data.model_dump()))
    db.commit()
    return ApiResponse.ok(None, "Module added")


@router.post("/admin/courses/{course_id}/assign")
def assign_course(
    course_id: str,
    body: AssignCourseRequest,
    db: Session = Depends(get_db),
    _=Depends(require_roles("SUPER_ADMIN", "HEAD_OFFICE_ADMIN", "TRAINER", "STORE_MANAGER")),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise NotFoundException("Course")
    for uid in body.user_ids:
        existing = db.query(CourseAssignment).filter(
            CourseAssignment.course_id == course_id, CourseAssignment.user_id == uid
        ).first()
        if not existing:
            db.add(CourseAssignment(course_id=course_id, user_id=uid))
    db.commit()
    return ApiResponse.ok(None, f"Course assigned to {len(body.user_ids)} user(s)")
