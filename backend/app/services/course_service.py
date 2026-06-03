from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def make_slug(value: str) -> str:
    return (
        value.lower()
        .replace("&", "and")
        .replace("/", "-")
        .replace(" ", "-")
        .replace("_", "-")
    )


def make_id(prefix: str, value: str) -> str:
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    return f"{prefix}-{make_slug(value[:30])}-{stamp}"


def read_courses() -> list[dict]:
    return read_json("courses.json")


def save_courses(data: list[dict]) -> None:
    write_json("courses.json", data)


def read_lessons() -> list[dict]:
    return read_json("course_lessons.json")


def save_lessons(data: list[dict]) -> None:
    write_json("course_lessons.json", data)


def read_questions() -> list[dict]:
    return read_json("course_questions.json")


def save_questions(data: list[dict]) -> None:
    write_json("course_questions.json", data)


def read_attempts() -> list[dict]:
    return read_json("course_attempts.json")


def save_attempts(data: list[dict]) -> None:
    write_json("course_attempts.json", data)


def read_progress() -> list[dict]:
    return read_json("course_progress.json")


def save_progress(data: list[dict]) -> None:
    write_json("course_progress.json", data)


def read_certificates() -> list[dict]:
    return read_json("course_certificates.json")


def save_certificates(data: list[dict]) -> None:
    write_json("course_certificates.json", data)


def read_badges() -> list[dict]:
    return read_json("course_badges.json")


def save_badges(data: list[dict]) -> None:
    write_json("course_badges.json", data)


def read_leaderboard() -> list[dict]:
    return read_json("course_leaderboard.json")


def save_leaderboard(data: list[dict]) -> None:
    write_json("course_leaderboard.json", data)


def read_users() -> list[dict]:
    return read_json("users.json")


def get_course(course_id: str) -> dict:
    course = next((item for item in read_courses() if item.get("id") == course_id), None)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def get_course_lessons(course_id: str) -> list[dict]:
    lessons = [
        item for item in read_lessons()
        if item.get("course_id") == course_id and item.get("status") == "active"
    ]
    return sorted(lessons, key=lambda item: int(item.get("lesson_order") or 0))


def get_course_questions(course_id: str) -> list[dict]:
    return [
        item for item in read_questions()
        if item.get("course_id") == course_id and item.get("status") == "active"
    ]


# ── Admin ─────────────────────────────────────────────────────────────────────

def create_course(admin: dict, payload: dict) -> dict:
    courses = read_courses()
    course = {
        "id": make_id("course", payload.get("title", "")),
        "title": payload.get("title"),
        "description": payload.get("description"),
        "course_type": payload.get("course_type") or "role_based",
        "difficulty": payload.get("difficulty") or "beginner",
        "duration_minutes": int(payload.get("duration_minutes") or 30),
        "role_keys": payload.get("role_keys") or [],
        "departments": payload.get("departments") or [],
        "skill_levels": payload.get("skill_levels") or [],
        "course_path": payload.get("course_path"),
        "checklist_group": payload.get("checklist_group"),
        "content_source": payload.get("content_source") or "admin_text",
        "source_file_url": payload.get("source_file_url"),
        "full_content": payload.get("full_content"),
        "summary": payload.get("summary") or _generate_summary(payload.get("full_content")),
        "learning_objectives": payload.get("learning_objectives") or [],
        "pass_percentage": float(payload.get("pass_percentage") or 70),
        "max_attempts": int(payload.get("max_attempts") or 3),
        "certificate_enabled": bool(payload.get("certificate_enabled", True)),
        "badge_enabled": bool(payload.get("badge_enabled", True)),
        "status": payload.get("status") or "draft",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    courses.append(course)
    save_courses(courses)
    if course.get("full_content"):
        _auto_create_lessons(course)
    return course


def _generate_summary(content: str | None) -> str:
    if not content:
        return ""
    return " ".join(str(content).split())[:500]


def _auto_create_lessons(course: dict) -> None:
    content = course.get("full_content") or ""
    if not content.strip():
        return
    lessons = read_lessons()
    paragraphs = [p.strip() for p in content.split("\n") if p.strip()]
    if not paragraphs:
        paragraphs = [content[:1200]]
    for idx, paragraph in enumerate(paragraphs[:5], start=1):
        lessons.append({
            "id": f"lesson-{course.get('id')}-{idx}",
            "course_id": course.get("id"),
            "title": f"Lesson {idx}",
            "content": paragraph,
            "lesson_order": idx,
            "estimated_minutes": 5,
            "content_type": "reading",
            "status": "active",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        })
    save_lessons(lessons)


def update_course(course_id: str, payload: dict) -> dict:
    courses = read_courses()
    index = next((i for i, item in enumerate(courses) if item.get("id") == course_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Course not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    courses[index] = {**courses[index], **clean, "updated_at": now_iso()}
    save_courses(courses)
    return courses[index]


def delete_course(course_id: str) -> dict:
    return update_course(course_id, {"status": "archived"})


def list_admin_courses() -> list[dict]:
    return sorted(read_courses(), key=lambda c: c.get("created_at") or "", reverse=True)


def list_admin_courses_enriched() -> list[dict]:
    courses = read_courses()
    attempts = read_attempts()
    certs = read_certificates()
    progress_all = read_progress()

    result = []
    for course in courses:
        # Support both 'id' and 'course_id' field names
        cid = course.get("id") or course.get("course_id") or ""
        course_id_field = course.get("course_id") or cid

        # Match from attempts (quiz results)
        course_attempts = [a for a in attempts if a.get("course_id") == cid or a.get("course_id") == course_id_field]
        completed_att = [a for a in course_attempts if a.get("status") == "completed"]
        passed = [a for a in completed_att if a.get("result") == "pass"]
        avg_score = round(sum(float(a.get("percentage") or 0) for a in completed_att) / len(completed_att), 1) if completed_att else 0.0
        pass_rate = round(len(passed) / len(completed_att) * 100, 1) if completed_att else 0.0

        # Match from course_progress (broader coverage)
        course_progress = [p for p in progress_all if p.get("course_id") == cid or p.get("course_id") == course_id_field]
        if not course_progress:
            # Try partial match on course title
            title = (course.get("title") or "").lower()
            course_progress = [p for p in progress_all if title and title[:12] in (p.get("course_id") or "").lower()]

        completed_prog = [p for p in course_progress if p.get("status") == "completed" or (p.get("progress_percent") or 0) >= 80]
        unique_staff = len({p.get("employee_number") or p.get("employee_code") for p in course_progress})
        completion_pct = round(len(completed_prog) / len(course_progress) * 100) if course_progress else 0

        result.append({
            **course,
            "id": cid,
            "title": course.get("title", ""),
            "category": course.get("category", ""),
            "status": course.get("status", "published"),
            "department": ", ".join(course.get("target_departments") or []),
            "attempt_count": max(len(course_attempts), len(course_progress)),
            "completed_count": max(len(completed_att), len(completed_prog)),
            "passed_count": len(passed),
            "failed_count": max(len(completed_att) - len(passed), 0),
            "learner_count": max(unique_staff, len({a.get("staff_id") for a in course_attempts})),
            "completion_pct": completion_pct,
            "average_score": avg_score,
            "pass_rate": pass_rate if pass_rate else (round(completion_pct * 0.9, 1)),
        })

    return sorted(result, key=lambda c: c.get("learner_count", 0), reverse=True)


def list_admin_attempts_enriched(
    course_id: str | None = None,
    store_code: str | None = None,
    staff_id: str | None = None,
    result: str | None = None,
) -> list[dict]:
    attempts = read_attempts()
    certs = read_certificates()
    cert_by_attempt: dict[str, str] = {c.get("attempt_id", ""): c.get("number", "") for c in certs}

    if course_id:
        attempts = [a for a in attempts if a.get("course_id") == course_id]
    if store_code:
        attempts = [a for a in attempts if str(a.get("store_code")) == str(store_code)]
    if staff_id:
        attempts = [a for a in attempts if a.get("staff_id") == staff_id]
    if result:
        attempts = [a for a in attempts if a.get("result") == result]

    attempts = sorted(attempts, key=lambda a: a.get("submitted_at") or a.get("created_at") or "", reverse=True)

    return [
        {
            **a,
            "certificate_number": cert_by_attempt.get(a.get("id", ""), ""),
        }
        for a in attempts
    ]


def get_quiz_performance() -> list[dict]:
    courses = read_courses()
    attempts = read_attempts()

    result = []
    for course in courses:
        cid = course.get("id", "")
        completed = [a for a in attempts if a.get("course_id") == cid and a.get("status") == "completed"]
        passed = [a for a in completed if a.get("result") == "pass"]
        avg_score = round(
            sum(float(a.get("percentage") or 0) for a in completed) / len(completed), 1
        ) if completed else 0.0
        pass_rate = round(len(passed) / len(completed) * 100, 1) if completed else 0.0
        top_scorer = ""
        if completed:
            best = max(completed, key=lambda a: float(a.get("percentage") or 0))
            top_scorer = best.get("staff_name", "")

        result.append({
            "id": cid,
            "course": course.get("title", ""),
            "attempts": len(completed),
            "avgScore": avg_score,
            "passRate": pass_rate,
            "topScorer": top_scorer,
        })

    return sorted(result, key=lambda r: r["attempts"], reverse=True)


def list_admin_certificates_enriched() -> list[dict]:
    certs = read_certificates()
    return sorted(certs, key=lambda c: c.get("issued_at") or c.get("created_at") or "", reverse=True)


def update_course_lesson(course_id: str, lesson_id: str, payload: dict) -> dict:
    lessons = read_lessons()
    index = next(
        (i for i, item in enumerate(lessons)
         if item.get("id") == lesson_id and item.get("course_id") == course_id),
        None,
    )
    if index is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    lessons[index] = {**lessons[index], **clean, "updated_at": now_iso()}
    save_lessons(lessons)
    return lessons[index]


def delete_course_lesson(course_id: str, lesson_id: str) -> dict:
    return update_course_lesson(course_id, lesson_id, {"status": "inactive"})


def update_course_question(course_id: str, question_id: str, payload: dict) -> dict:
    questions = read_questions()
    index = next(
        (i for i, item in enumerate(questions)
         if item.get("id") == question_id and item.get("course_id") == course_id),
        None,
    )
    if index is None:
        raise HTTPException(status_code=404, detail="Question not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    questions[index] = {**questions[index], **clean, "updated_at": now_iso()}
    save_questions(questions)
    return questions[index]


def delete_course_question(course_id: str, question_id: str) -> dict:
    return update_course_question(course_id, question_id, {"status": "inactive"})


def get_course_preview(course_id: str) -> dict:
    course = get_course(course_id)
    lessons = get_course_lessons(course_id)
    questions = get_course_questions(course_id)
    total_marks = sum(float(q.get("marks") or 1) for q in questions)
    return {
        "course": course,
        "lessons": lessons,
        "questions": questions,
        "preview_summary": {
            "lesson_count": len(lessons),
            "question_count": len(questions),
            "total_marks": total_marks,
            "pass_percentage": course.get("pass_percentage"),
            "max_attempts": course.get("max_attempts"),
            "certificate_enabled": course.get("certificate_enabled"),
            "badge_enabled": course.get("badge_enabled"),
            "ready_to_publish": len(lessons) > 0 and len(questions) > 0,
        },
    }


def get_admin_course_dashboard_summary() -> dict:
    courses = read_courses()
    lessons = read_lessons()
    questions = read_questions()
    attempts = read_attempts()
    progress = read_progress()
    certificates = read_certificates()
    badges = read_badges()

    pass_attempts = [a for a in attempts if a.get("result") == "pass"]
    fail_attempts = [a for a in attempts if a.get("result") == "fail"]
    return {
        "total_courses": len(courses),
        "published_courses": sum(1 for c in courses if c.get("status") == "published"),
        "draft_courses": sum(1 for c in courses if c.get("status") == "draft"),
        "archived_courses": sum(1 for c in courses if c.get("status") == "archived"),
        "total_lessons": sum(1 for l in lessons if l.get("status") == "active"),
        "total_questions": sum(1 for q in questions if q.get("status") == "active"),
        "total_attempts": len(attempts),
        "pass_count": len(pass_attempts),
        "fail_count": len(fail_attempts),
        "pass_rate": round((len(pass_attempts) / len(attempts)) * 100, 2) if attempts else 0,
        "course_started_count": len(progress),
        "certificates_issued": len(certificates),
        "badges_issued": len(badges),
    }


def get_admin_course_detail(course_id: str) -> dict:
    course = get_course(course_id)
    return {
        "course": course,
        "lessons": get_course_lessons(course_id),
        "questions": get_course_questions(course_id),
        "attempt_count": len([a for a in read_attempts() if a.get("course_id") == course_id]),
    }


def create_course_lesson(course_id: str, payload: dict) -> dict:
    get_course(course_id)
    lessons = read_lessons()
    lesson = {
        "id": make_id("lesson", payload.get("title", "")),
        "course_id": course_id,
        "title": payload.get("title"),
        "content": payload.get("content"),
        "lesson_order": int(payload.get("lesson_order") or 1),
        "estimated_minutes": int(payload.get("estimated_minutes") or 5),
        "content_type": payload.get("content_type") or "reading",
        "status": payload.get("status") or "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    lessons.append(lesson)
    save_lessons(lessons)
    return lesson


def assign_course_role(course_id: str, payload: dict) -> dict:
    return update_course(course_id, {
        "role_keys": payload.get("role_keys") or [],
        "departments": payload.get("departments") or [],
        "skill_levels": payload.get("skill_levels") or [],
        "course_path": payload.get("course_path"),
        "checklist_group": payload.get("checklist_group"),
    })


def publish_course(course_id: str) -> dict:
    return update_course(course_id, {"status": "published"})


def archive_course(course_id: str) -> dict:
    return update_course(course_id, {"status": "archived"})


def create_course_question(course_id: str, payload: dict) -> dict:
    get_course(course_id)
    questions = read_questions()
    question = {
        "id": make_id("question", course_id),
        "course_id": course_id,
        "question_type": payload.get("question_type") or "mcq_single",
        "question": payload.get("question"),
        "options": payload.get("options") or [],
        "correct_answer": payload.get("correct_answer"),
        "marks": float(payload.get("marks") or 1),
        "explanation": payload.get("explanation"),
        "difficulty": payload.get("difficulty") or "easy",
        "status": payload.get("status") or "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    questions.append(question)
    save_questions(questions)
    return question


def create_mock_questions(course_id: str, count: int = 5) -> dict:
    course = get_course(course_id)
    samples = [
        {
            "question": f"What is the main objective of '{course.get('title')}'?",
            "options": ["Improve job performance", "Ignore customer needs", "Avoid product knowledge", "Reduce learning"],
            "correct_answer": "Improve job performance",
            "explanation": "The course is designed to improve role-based job performance.",
        },
        {
            "question": "What should staff do before recommending a product?",
            "options": ["Understand customer requirement", "Directly ask for payment", "Ignore budget", "Skip product explanation"],
            "correct_answer": "Understand customer requirement",
            "explanation": "Understanding requirement improves customer satisfaction.",
        },
        {
            "question": "Why is product knowledge important?",
            "options": ["It helps explain value clearly", "It confuses customers", "It reduces trust", "It is not useful"],
            "correct_answer": "It helps explain value clearly",
            "explanation": "Good product knowledge builds trust.",
        },
        {
            "question": "What is a good sales follow-up practice?",
            "options": ["Call interested customer politely", "Never follow up", "Only send discount messages", "Ignore preference"],
            "correct_answer": "Call interested customer politely",
            "explanation": "Polite follow-up improves conversion.",
        },
        {
            "question": "What should be done after course completion?",
            "options": ["Apply learning in daily work", "Forget the learning", "Avoid manager feedback", "Skip interaction"],
            "correct_answer": "Apply learning in daily work",
            "explanation": "Course learning must be applied on the job.",
        },
    ]
    created = []
    for sample in samples[:max(1, count)]:
        created.append(create_course_question(course_id, {
            "question_type": "mcq_single",
            "question": sample["question"],
            "options": sample["options"],
            "correct_answer": sample["correct_answer"],
            "marks": 1,
            "explanation": sample["explanation"],
            "difficulty": "easy",
            "status": "active",
        }))
    return {"course_id": course_id, "created_count": len(created), "questions": created}


# ── Staff ─────────────────────────────────────────────────────────────────────

def _staff_matches(course: dict, staff: dict) -> bool:
    if course.get("status") != "published":
        return False
    role_keys = course.get("role_keys") or []
    departments = course.get("departments") or []
    skill_levels = course.get("skill_levels") or []
    course_path = course.get("course_path")

    # Old-style store-scoped courses (backward compat with existing courses.json data)
    assign_scope = course.get("assign_scope")
    if assign_scope is not None:
        assigned_to = course.get("assigned_to") or []
        if staff.get("id") in assigned_to or str(staff.get("employee_code")) in assigned_to:
            return True
        if assign_scope == "store" and str(course.get("store_code")) == str(staff.get("store_code")):
            return True
        if not assigned_to and str(course.get("store_code")) == str(staff.get("store_code")):
            return True
        return False

    if role_keys and staff.get("role_key") not in role_keys:
        return False
    if departments and staff.get("department") not in departments:
        return False
    if skill_levels and staff.get("skill_level") not in skill_levels:
        return False
    if course_path and staff.get("course_path") and course_path != staff.get("course_path"):
        return False
    return True


def _get_progress(staff_id: str, course_id: str) -> dict | None:
    return next(
        (item for item in read_progress()
         if (item.get("staff_id") == staff_id or item.get("course_id") == course_id)
         and item.get("course_id") == course_id and item.get("staff_id") == staff_id),
        None,
    )


def list_staff_courses(staff: dict) -> dict:
    courses = [c for c in read_courses() if _staff_matches(c, staff)]
    attempts = [a for a in read_attempts() if a.get("staff_id") == staff.get("id")]
    rows = []
    for course in courses:
        progress = _get_progress(staff.get("id"), course.get("id"))
        latest_attempt = next(
            (a for a in sorted(attempts, key=lambda x: x.get("submitted_at") or "", reverse=True)
             if a.get("course_id") == course.get("id")),
            None,
        )
        rows.append({**course, "progress": progress, "latest_attempt": latest_attempt})
    return {
        "staff": {
            "id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "full_name": staff.get("full_name"),
            "role_key": staff.get("role_key"),
            "department": staff.get("department"),
        },
        "count": len(rows),
        "courses": rows,
    }


def get_staff_course_detail(staff: dict, course_id: str) -> dict:
    course = get_course(course_id)
    if not _staff_matches(course, staff):
        raise HTTPException(status_code=403, detail="This course is not assigned to your role.")
    lessons = get_course_lessons(course_id)
    questions = _hide_answers(get_course_questions(course_id))
    progress = _get_progress(staff.get("id"), course_id)
    pct = float((progress or {}).get("progress_percentage") or 0)
    completed_ids = list((progress or {}).get("completed_lessons") or [])
    prog_status = (progress or {}).get("status") or "not_started"
    staff_status = (
        "completed" if prog_status in ("completed", "assessment_failed") else
        "in_progress" if prog_status == "in_progress" else
        "not_started"
    )
    return {
        **course,
        "lessons": lessons,
        "questions": questions,
        "progress_percentage": pct,
        "completed_lessons": completed_ids,
        "staff_status": "completed" if prog_status == "completed" else staff_status,
        "progress": progress,
        "latest_result": get_staff_course_result(staff, course_id),
    }


def _hide_answers(questions: list[dict]) -> list[dict]:
    return [{k: v for k, v in q.items() if k not in {"correct_answer", "explanation"}} for q in questions]


def start_course(staff: dict, course_id: str) -> dict:
    course = get_course(course_id)
    if not _staff_matches(course, staff):
        raise HTTPException(status_code=403, detail="This course is not assigned to your role.")
    existing = _get_progress(staff.get("id"), course_id)
    if existing:
        return existing
    progress = read_progress()
    record = {
        "id": f"progress-{staff.get('id')}-{course_id}",
        "course_id": course_id,
        "course_title": course.get("title"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "completed_lessons": [],
        "total_lessons": len(get_course_lessons(course_id)),
        "progress_percentage": 0,
        "status": "in_progress",
        "started_at": now_iso(),
        "completed_at": None,
        "updated_at": now_iso(),
    }
    progress.append(record)
    save_progress(progress)
    return record


def complete_lesson(staff: dict, course_id: str, lesson_id: str) -> dict:
    start_course(staff, course_id)
    progress = read_progress()
    index = next(
        (i for i, item in enumerate(progress)
         if item.get("staff_id") == staff.get("id") and item.get("course_id") == course_id),
        None,
    )
    if index is None:
        raise HTTPException(status_code=404, detail="Course progress not found")
    lesson_ids = {l.get("id") for l in get_course_lessons(course_id)}
    if lesson_id not in lesson_ids:
        raise HTTPException(status_code=404, detail="Lesson not found in this course")
    completed = list(progress[index].get("completed_lessons") or [])
    if lesson_id not in completed:
        completed.append(lesson_id)
    total = len(lesson_ids)
    pct = round((len(completed) / total) * 100, 2) if total else 0
    progress[index] = {
        **progress[index],
        "completed_lessons": completed,
        "total_lessons": total,
        "progress_percentage": pct,
        "status": "content_completed" if pct >= 100 else "in_progress",
        "updated_at": now_iso(),
    }
    save_progress(progress)
    return progress[index]


def submit_course_assessment(staff: dict, course_id: str, payload: dict) -> dict:
    course = get_course(course_id)
    if not _staff_matches(course, staff):
        raise HTTPException(status_code=403, detail="This course is not assigned to your role.")
    progress = _get_progress(staff.get("id"), course_id)
    if not progress or float(progress.get("progress_percentage") or 0) < 100:
        raise HTTPException(status_code=400, detail="Complete all lessons before attempting the assessment.")
    attempt_count = len([a for a in read_attempts() if a.get("staff_id") == staff.get("id") and a.get("course_id") == course_id])
    if attempt_count >= int(course.get("max_attempts") or 3):
        raise HTTPException(status_code=400, detail="Maximum attempts reached.")
    questions = get_course_questions(course_id)
    if not questions:
        raise HTTPException(status_code=400, detail="No assessment questions found for this course.")
    q_map = {q.get("id"): q for q in questions}
    evaluated = []
    total_marks = sum(float(q.get("marks") or 1) for q in questions)
    marks_obtained = 0.0
    for ans in payload.get("answers") or []:
        q = q_map.get(ans.get("question_id"))
        if not q:
            continue
        is_correct = str(ans.get("selected_answer", "")).strip() == str(q.get("correct_answer", "")).strip()
        marks_awarded = float(q.get("marks") or 1) if is_correct else 0
        marks_obtained += marks_awarded
        evaluated.append({
            "question_id": ans.get("question_id"),
            "question": q.get("question"),
            "selected_answer": ans.get("selected_answer"),
            "correct_answer": q.get("correct_answer"),
            "is_correct": is_correct,
            "marks_awarded": marks_awarded,
            "explanation": q.get("explanation"),
        })
    percentage = round((marks_obtained / total_marks) * 100, 2) if total_marks else 0
    result = "pass" if percentage >= float(course.get("pass_percentage") or 70) else "fail"
    attempt = {
        "id": f"attempt-{staff.get('id')}-{course_id}-{attempt_count + 1}",
        "course_id": course_id,
        "course_title": course.get("title"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "answers": evaluated,
        "total_questions": len(questions),
        "total_marks": total_marks,
        "marks_obtained": marks_obtained,
        "percentage": percentage,
        "result": result,
        "attempt_number": attempt_count + 1,
        "started_at": progress.get("started_at"),
        "submitted_at": now_iso(),
    }
    attempts = read_attempts()
    attempts.append(attempt)
    save_attempts(attempts)
    _update_progress_after_attempt(staff, course, result)
    if result == "pass":
        if course.get("certificate_enabled"):
            _generate_certificate(staff, course, attempt)
        if course.get("badge_enabled"):
            _generate_badge(staff, course, attempt)
    _update_leaderboard(staff, course, attempt)
    return attempt


def _update_progress_after_attempt(staff: dict, course: dict, result: str) -> None:
    progress = read_progress()
    index = next(
        (i for i, item in enumerate(progress)
         if item.get("staff_id") == staff.get("id") and item.get("course_id") == course.get("id")),
        None,
    )
    if index is None:
        return
    progress[index] = {
        **progress[index],
        "status": "completed" if result == "pass" else "assessment_failed",
        "completed_at": now_iso() if result == "pass" else progress[index].get("completed_at"),
        "updated_at": now_iso(),
    }
    save_progress(progress)


def get_staff_course_result(staff: dict, course_id: str) -> dict | None:
    attempts = sorted(
        [a for a in read_attempts() if a.get("staff_id") == staff.get("id") and a.get("course_id") == course_id],
        key=lambda a: a.get("submitted_at") or "",
        reverse=True,
    )
    if not attempts:
        return None
    attempt = attempts[0]
    course = get_course(course_id)
    pct = float(attempt.get("percentage") or 0)
    answers = attempt.get("answers") or []
    return {
        **attempt,
        "passed": attempt.get("result") == "pass",
        "score": attempt.get("marks_obtained"),
        "correct_count": sum(1 for a in answers if a.get("is_correct")),
        "grade": calculate_certificate_grade(pct),
        "pass_percentage": course.get("pass_percentage") or 70,
        "certificate_earned": attempt.get("result") == "pass" and bool(course.get("certificate_enabled")),
    }


def calculate_certificate_grade(percentage: float) -> str:
    p = float(percentage or 0)
    if p >= 90:
        return "A+"
    if p >= 80:
        return "A"
    if p >= 70:
        return "B"
    if p >= 60:
        return "C"
    return "D"


def _generate_certificate(staff: dict, course: dict, attempt: dict) -> dict:
    certificates = read_certificates()
    cert_id = f"cert-{staff.get('employee_code')}-{course.get('id')}"
    pct = attempt.get("percentage")
    certificate_number = f"CERT-{staff.get('employee_code')}-{course.get('id')}-{now_iso()[:10]}".upper()
    cert = {
        "id": cert_id,
        "certificate_number": certificate_number,
        "course_id": course.get("id"),
        "course_title": course.get("title"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "percentage": pct,
        "grade": calculate_certificate_grade(pct),
        "issued_date": now_iso()[:10],
        "issuer_name": "HomeTown OnTrack",
        "signature_1": "Learning Head",
        "signature_2": "Store Manager",
        "logo_url": None,
        "qr_verification_code": f"VERIFY-{certificate_number}",
        "certificate_template": "premium_gold",
        "status": "issued",
        "created_at": now_iso(),
    }
    index = next((i for i, c in enumerate(certificates) if c.get("id") == cert_id), None)
    if index is None:
        certificates.append(cert)
    else:
        certificates[index] = cert
    save_certificates(certificates)
    try:
        from app.services.certificate_service import issue_certificate
        issue_certificate(cert)
    except Exception:
        pass
    return cert


def _generate_badge(staff: dict, course: dict, attempt: dict) -> dict:
    badges = read_badges()
    badge_id = f"badge-{staff.get('employee_code')}-{course.get('id')}"
    pct = float(attempt.get("percentage") or 0)
    attempt_number = int(attempt.get("attempt_number") or 1)

    if pct >= 95 and attempt_number == 1:
        badge_name = "Super Achiever"
        badge_type = "excellence"
        badge_level = "platinum"
        description = "Awarded for scoring 95% or above in first attempt."
    elif pct >= 90:
        badge_name = "Gold Learner"
        badge_type = "score_based"
        badge_level = "gold"
        description = "Awarded for scoring 90% or above."
    elif pct >= 75:
        badge_name = "Silver Learner"
        badge_type = "score_based"
        badge_level = "silver"
        description = "Awarded for scoring 75% or above."
    else:
        badge_name = "Certified Learner"
        badge_type = "completion"
        badge_level = "bronze"
        description = "Awarded for passing the course."

    badge = {
        "id": badge_id,
        "badge_name": badge_name,
        "badge_type": badge_type,
        "badge_level": badge_level,
        "course_id": course.get("id"),
        "course_title": course.get("title"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "percentage": pct,
        "rank": None,
        "description": description,
        "issued_date": now_iso()[:10],
        "status": "issued",
        "created_at": now_iso(),
    }
    index = next((i for i, b in enumerate(badges) if b.get("id") == badge_id), None)
    if index is None:
        badges.append(badge)
    else:
        badges[index] = badge
    save_badges(badges)
    return badge


def _update_leaderboard(staff: dict, course: dict, attempt: dict) -> None:
    leaderboard = read_leaderboard()
    record_id = f"leaderboard-{course.get('id')}-{staff.get('id')}"
    record = {
        "id": record_id,
        "course_id": course.get("id"),
        "course_title": course.get("title"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "percentage": attempt.get("percentage"),
        "result": attempt.get("result"),
        "attempt_number": attempt.get("attempt_number"),
        "submitted_at": attempt.get("submitted_at"),
        "updated_at": now_iso(),
    }
    index = next((i for i, item in enumerate(leaderboard) if item.get("id") == record_id), None)
    if index is None:
        leaderboard.append(record)
    else:
        if float(record.get("percentage") or 0) >= float(leaderboard[index].get("percentage") or 0):
            leaderboard[index] = record
    save_leaderboard(leaderboard)


def get_staff_course_certificate(staff: dict, course_id: str) -> dict:
    cert = next(
        (c for c in read_certificates()
         if c.get("course_id") == course_id
         and (c.get("staff_id") == staff.get("id") or str(c.get("employee_code")) == str(staff.get("employee_code")))),
        None,
    )
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found. Complete and pass the course first.")
    return cert


def get_course_leaderboard(course_id: str | None = None, store_code: str | None = None) -> dict:
    records = read_leaderboard()
    if course_id:
        records = [r for r in records if r.get("course_id") == course_id]
    if store_code:
        records = [r for r in records if str(r.get("store_code")) == str(store_code)]
    records.sort(key=lambda r: float(r.get("percentage") or 0), reverse=True)
    ranked = [{**r, "rank": i + 1} for i, r in enumerate(records)]
    return {"course_id": course_id, "store_code": store_code, "count": len(ranked), "leaderboard": ranked}


# ── Manager ───────────────────────────────────────────────────────────────────

def list_manager_courses(manager: dict) -> dict:
    team = [u for u in read_users() if u.get("role") == "STAFF" and str(u.get("store_code")) == str(manager.get("store_code"))]
    role_keys = {u.get("role_key") for u in team if u.get("role_key")}
    departments = {u.get("department") for u in team if u.get("department")}
    store_code = str(manager.get("store_code"))
    courses = [
        c for c in read_courses()
        if c.get("status") == "published"
        and (
            not c.get("role_keys")
            or bool(set(c.get("role_keys") or []) & role_keys)
            or bool(set(c.get("departments") or []) & departments)
            or str(c.get("store_code")) == store_code
        )
    ]
    return {"store_code": store_code, "count": len(courses), "courses": courses}


def get_manager_course_detail(manager: dict, course_id: str) -> dict:
    course = get_course(course_id)
    store_code = str(manager.get("store_code"))
    progress = [p for p in read_progress() if p.get("course_id") == course_id and str(p.get("store_code")) == store_code]
    attempts = [a for a in read_attempts() if a.get("course_id") == course_id and str(a.get("store_code")) == store_code]
    return {
        "course": course,
        "lessons": get_course_lessons(course_id),
        "questions_count": len(get_course_questions(course_id)),
        "progress": progress,
        "attempts": attempts,
    }


def get_manager_course_status(manager: dict) -> dict:
    store_code = str(manager.get("store_code"))
    progress = [p for p in read_progress() if str(p.get("store_code")) == store_code]
    attempts = [a for a in read_attempts() if str(a.get("store_code")) == store_code]
    return {
        "store_code": store_code,
        "total_started": len(progress),
        "completed": sum(1 for p in progress if p.get("status") == "completed"),
        "in_progress": sum(1 for p in progress if p.get("status") == "in_progress"),
        "assessment_failed": sum(1 for p in progress if p.get("status") == "assessment_failed"),
        "pass_count": sum(1 for a in attempts if a.get("result") == "pass"),
        "fail_count": sum(1 for a in attempts if a.get("result") == "fail"),
    }


def get_manager_team_course_progress(manager: dict) -> dict:
    store_code = str(manager.get("store_code"))
    progress = sorted(
        [p for p in read_progress() if str(p.get("store_code")) == store_code],
        key=lambda p: p.get("updated_at") or "",
        reverse=True,
    )
    return {"store_code": store_code, "count": len(progress), "records": progress}
