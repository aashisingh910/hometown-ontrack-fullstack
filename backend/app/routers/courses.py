from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.course import (
    CourseAssessmentSubmitPayload,
    CourseCreatePayload,
    CourseLessonCreatePayload,
    CourseLessonUpdatePayload,
    CourseMockQuestionsPayload,
    CourseQuestionCreatePayload,
    CourseQuestionUpdatePayload,
    CourseRoleAssignPayload,
    CourseUpdatePayload,
)
from app.services import course_service

router = APIRouter()


# ── Admin ─────────────────────────────────────────────────────────────────────
# NOTE: Fixed paths must appear BEFORE dynamic /{course_id} routes.

@router.post("/admin/courses", tags=["Course LMS"])
async def admin_create_course(
    payload: CourseCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.create_course(admin, payload.model_dump()))


@router.get("/admin/courses", tags=["Course LMS"])
async def admin_list_courses(admin: dict[str, Any] = Depends(get_current_admin)):
    return ApiResponse.ok(course_service.list_admin_courses_enriched())


# Fixed paths — must come before /{course_id}
@router.get("/admin/courses/dashboard/summary", tags=["Course LMS"])
async def admin_course_dashboard_summary(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return ApiResponse.ok(course_service.get_admin_course_dashboard_summary())


@router.get("/admin/courses/attempts", tags=["Course LMS"])
async def admin_list_course_attempts(
    course_id: str | None = None,
    store_code: str | None = None,
    staff_id: str | None = None,
    result: str | None = None,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.list_admin_attempts_enriched(
        course_id=course_id,
        store_code=store_code,
        staff_id=staff_id,
        result=result,
    ))


@router.get("/admin/courses/quiz-performance", tags=["Course LMS"])
async def admin_quiz_performance(
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.get_quiz_performance())


@router.get("/admin/courses/certificates", tags=["Course LMS"])
async def admin_list_certificates(
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.list_admin_certificates_enriched())


@router.put("/admin/courses/{course_id}", tags=["Course LMS"])
async def admin_update_course(
    course_id: str,
    payload: CourseUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.update_course(course_id, payload.model_dump(exclude_unset=True)))


@router.delete("/admin/courses/{course_id}", tags=["Course LMS"])
async def admin_delete_course(
    course_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.delete_course(course_id))


@router.get("/admin/courses/{course_id}", tags=["Course LMS"])
async def admin_get_course(
    course_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.get_admin_course_detail(course_id))


@router.get("/admin/courses/{course_id}/preview", tags=["Course LMS"])
async def admin_course_preview(
    course_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("courses:read")),
):
    return ApiResponse.ok(course_service.get_course_preview(course_id))


@router.post("/admin/courses/{course_id}/lessons", tags=["Course LMS"])
async def admin_create_lesson(
    course_id: str,
    payload: CourseLessonCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.create_course_lesson(course_id, payload.model_dump()))


@router.put("/admin/courses/{course_id}/lessons/{lesson_id}", tags=["Course LMS"])
async def admin_update_lesson(
    course_id: str,
    lesson_id: str,
    payload: CourseLessonUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(course_service.update_course_lesson(course_id, lesson_id, payload.model_dump(exclude_unset=True)))


@router.delete("/admin/courses/{course_id}/lessons/{lesson_id}", tags=["Course LMS"])
async def admin_delete_lesson(
    course_id: str,
    lesson_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(course_service.delete_course_lesson(course_id, lesson_id))


@router.post("/admin/courses/{course_id}/questions", tags=["Course LMS"])
async def admin_create_question(
    course_id: str,
    payload: CourseQuestionCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.create_course_question(course_id, payload.model_dump()))


@router.put("/admin/courses/{course_id}/questions/{question_id}", tags=["Course LMS"])
async def admin_update_question(
    course_id: str,
    question_id: str,
    payload: CourseQuestionUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(course_service.update_course_question(course_id, question_id, payload.model_dump(exclude_unset=True)))


@router.delete("/admin/courses/{course_id}/questions/{question_id}", tags=["Course LMS"])
async def admin_delete_question(
    course_id: str,
    question_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(course_service.delete_course_question(course_id, question_id))


@router.post("/admin/courses/{course_id}/mock-questions", tags=["Course LMS"])
async def admin_create_mock_questions(
    course_id: str,
    payload: CourseMockQuestionsPayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.create_mock_questions(course_id, payload.count))


@router.post("/admin/courses/{course_id}/assign", tags=["Course LMS"])
async def admin_assign_course_role(
    course_id: str,
    payload: CourseRoleAssignPayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.assign_course_role(course_id, payload.model_dump()))


@router.post("/admin/courses/{course_id}/publish", tags=["Course LMS"])
async def admin_publish_course(
    course_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.publish_course(course_id))


@router.get("/admin/courses/{course_id}/leaderboard", tags=["Course LMS"])
async def admin_course_leaderboard(
    course_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(course_service.get_course_leaderboard(course_id=course_id))


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/courses", tags=["Course LMS"])
async def manager_list_courses(manager: dict[str, Any] = Depends(get_current_manager)):
    return ApiResponse.ok(course_service.list_manager_courses(manager))


@router.get("/manager/courses/status", tags=["Course LMS"])
async def manager_course_status(manager: dict[str, Any] = Depends(get_current_manager)):
    return ApiResponse.ok(course_service.get_manager_course_status(manager))


@router.get("/manager/courses/team-progress", tags=["Course LMS"])
async def manager_team_progress(manager: dict[str, Any] = Depends(get_current_manager)):
    return ApiResponse.ok(course_service.get_manager_team_course_progress(manager))


@router.get("/manager/courses/{course_id}", tags=["Course LMS"])
async def manager_get_course(
    course_id: str,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    return ApiResponse.ok(course_service.get_manager_course_detail(manager, course_id))


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/courses/my", tags=["Course LMS"])
async def staff_list_courses(staff: dict[str, Any] = Depends(get_current_staff)):
    return ApiResponse.ok(course_service.list_staff_courses(staff))


@router.get("/staff/courses/{course_id}", tags=["Course LMS"])
async def staff_get_course(
    course_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(course_service.get_staff_course_detail(staff, course_id))


@router.post("/staff/courses/{course_id}/start", tags=["Course LMS"])
async def staff_start_course(
    course_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(course_service.start_course(staff, course_id))


@router.post("/staff/courses/{course_id}/lesson/{lesson_id}/complete", tags=["Course LMS"])
async def staff_complete_lesson(
    course_id: str,
    lesson_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(course_service.complete_lesson(staff, course_id, lesson_id))


@router.post("/staff/courses/{course_id}/submit-assessment", tags=["Course LMS"])
async def staff_submit_assessment(
    course_id: str,
    payload: CourseAssessmentSubmitPayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(course_service.submit_course_assessment(staff, course_id, payload.model_dump()))


@router.get("/staff/courses/{course_id}/result", tags=["Course LMS"])
async def staff_course_result(
    course_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    from fastapi import HTTPException
    result = course_service.get_staff_course_result(staff, course_id)
    if result is None:
        raise HTTPException(status_code=404, detail="No assessment result found for this course.")
    return ApiResponse.ok(result)


@router.get("/staff/courses/{course_id}/certificate", tags=["Course LMS"])
async def staff_course_certificate(
    course_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(course_service.get_staff_course_certificate(staff, course_id))
