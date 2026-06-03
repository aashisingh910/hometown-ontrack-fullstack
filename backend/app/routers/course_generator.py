from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.core.current_user import get_current_admin
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.course_generator import (
    CourseGenerateFromTextPayload,
    CourseGenerateQuestionsPayload,
    CourseSourceTextPayload,
)
from app.services.course_generator_service import (
    generate_and_attach_lessons,
    generate_and_attach_mcqs,
    generate_and_update_summary,
    generate_course_from_pdf_upload,
    generate_course_from_text,
    generate_full_learning_pack,
    upload_course_source_text,
)

router = APIRouter()


@router.post("/admin/courses/generate-from-pdf", tags=["Course Generator"])
async def admin_generate_course_from_pdf(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(...),
    role_keys: str = Form(""),
    departments: str = Form(""),
    skill_levels: str = Form(""),
    course_path: str | None = Form(None),
    checklist_group: str | None = Form(None),
    difficulty: str = Form("beginner"),
    duration_minutes: int = Form(45),
    pass_percentage: float = Form(70),
    max_attempts: int = Form(3),
    question_count: int = Form(10),
    status: str = Form("draft"),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:create")),
):
    payload = {
        "title": title,
        "description": description,
        "role_keys": [x.strip() for x in role_keys.split(",") if x.strip()],
        "departments": [x.strip() for x in departments.split(",") if x.strip()],
        "skill_levels": [x.strip() for x in skill_levels.split(",") if x.strip()],
        "course_path": course_path,
        "checklist_group": checklist_group,
        "difficulty": difficulty,
        "duration_minutes": duration_minutes,
        "pass_percentage": pass_percentage,
        "max_attempts": max_attempts,
        "question_count": question_count,
        "status": status,
    }
    return ApiResponse.ok(await generate_course_from_pdf_upload(admin=admin, file=file, payload=payload))


@router.post("/admin/courses/generate-from-text", tags=["Course Generator"])
async def admin_generate_course_from_text(
    payload: CourseGenerateFromTextPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:create")),
):
    return ApiResponse.ok(generate_course_from_text(admin=admin, payload=payload.model_dump()))


@router.post("/admin/courses/{course_id}/upload-source-text", tags=["Course Generator"])
async def admin_upload_course_source_text(
    course_id: str,
    payload: CourseSourceTextPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(upload_course_source_text(course_id=course_id, source_text=payload.source_text))


@router.post("/admin/courses/{course_id}/generate-summary", tags=["Course Generator"])
async def admin_generate_course_summary(
    course_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(generate_and_update_summary(course_id))


@router.post("/admin/courses/{course_id}/generate-lessons", tags=["Course Generator"])
async def admin_generate_course_lessons(
    course_id: str,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(generate_and_attach_lessons(course_id))


@router.post("/admin/courses/{course_id}/generate-mcqs", tags=["Course Generator"])
async def admin_generate_course_mcqs(
    course_id: str,
    payload: CourseGenerateQuestionsPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(generate_and_attach_mcqs(course_id=course_id, count=payload.count))


@router.post("/admin/courses/{course_id}/generate-full-learning-pack", tags=["Course Generator"])
async def admin_generate_full_learning_pack(
    course_id: str,
    payload: CourseGenerateQuestionsPayload,
    admin=Depends(get_current_admin),
    _=Depends(require_permission("courses:update")),
):
    return ApiResponse.ok(generate_full_learning_pack(course_id=course_id, count=payload.count))
