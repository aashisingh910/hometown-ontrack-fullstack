from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.core.json_store import read_json, write_json
from app.services.course_service import (
    create_course,
    create_course_lesson,
    create_course_question,
    get_course,
    update_course,
)


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def read_generation_logs() -> list[dict]:
    return read_json("course_generation_logs.json")


def save_generation_logs(data: list[dict]):
    write_json("course_generation_logs.json", data)


def clean_text(text: str) -> str:
    return " ".join(str(text or "").replace("\n", " ").split())


def split_into_sentences(text: str) -> list[str]:
    clean = clean_text(text)
    raw_parts = []
    for separator in [". ", "? ", "! "]:
        if separator in clean:
            raw_parts = clean.split(separator)
            break
    if not raw_parts:
        raw_parts = [clean]
    return [part.strip() for part in raw_parts if len(part.strip()) > 20]


def generate_summary_from_text(source_text: str, max_chars: int = 700) -> str:
    sentences = split_into_sentences(source_text)
    if not sentences:
        return clean_text(source_text)[:max_chars]
    selected = sentences[:5]
    summary = ". ".join(selected)
    if len(summary) > max_chars:
        summary = summary[:max_chars].rsplit(" ", 1)[0]
    return summary.strip() + "." if summary and not summary.endswith(".") else summary


def generate_learning_objectives(source_text: str) -> list[str]:
    text = clean_text(source_text).lower()
    objectives = []
    if "customer" in text:
        objectives.append("Understand customer needs and improve customer handling.")
    if "sales" in text or "target" in text:
        objectives.append("Improve sales conversion and target achievement.")
    if "product" in text or "furniture" in text:
        objectives.append("Build stronger product knowledge and recommendation skills.")
    if "policy" in text or "process" in text:
        objectives.append("Follow the correct store process and company policy.")
    if "offer" in text or "discount" in text or "festival" in text:
        objectives.append("Apply campaign, offer, and festive readiness guidelines correctly.")
    if not objectives:
        objectives = [
            "Understand the key concepts from this course.",
            "Apply the learning in daily store work.",
            "Complete the assessment with passing score.",
        ]
    return objectives[:5]


def generate_lessons_from_text(source_text: str, max_lessons: int = 5) -> list[dict]:
    sentences = split_into_sentences(source_text)
    if not sentences:
        return [
            {
                "title": "Course Overview",
                "content": clean_text(source_text),
                "lesson_order": 1,
                "estimated_minutes": 5,
            }
        ]
    chunk_size = max(1, len(sentences) // max_lessons)
    lessons = []
    for index in range(max_lessons):
        start = index * chunk_size
        end = start + chunk_size
        chunk = sentences[start:end]
        if not chunk:
            continue
        content = ". ".join(chunk).strip()
        if content and not content.endswith("."):
            content += "."
        lessons.append(
            {
                "title": f"Lesson {index + 1}",
                "content": content,
                "lesson_order": index + 1,
                "estimated_minutes": max(5, min(15, len(content) // 500 + 5)),
            }
        )
    return lessons


def extract_keywords(source_text: str) -> list[str]:
    stopwords = {
        "the", "and", "for", "with", "that", "this", "from", "into", "your",
        "are", "you", "will", "can", "should", "must", "have", "has", "was",
        "were", "not", "but", "our", "their", "they", "them", "when", "what",
        "where", "which", "about", "after", "before", "only", "also",
    }
    words = [
        word.strip(".,:;!?()[]{}\"'").lower()
        for word in clean_text(source_text).split()
    ]
    counts: dict[str, int] = {}
    for word in words:
        if len(word) < 4 or word in stopwords:
            continue
        counts[word] = counts.get(word, 0) + 1
    sorted_words = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    return [word for word, _ in sorted_words[:20]]


def generate_mcqs_from_text(source_text: str, count: int = 10) -> list[dict]:
    keywords = extract_keywords(source_text)
    sentences = split_into_sentences(source_text)

    templates = [
        "According to the course content, what is most important for staff to remember?",
        "What should staff focus on while applying this course in daily work?",
        "Which action best supports the learning objective of this course?",
        "What is the correct approach mentioned in the training content?",
        "Which option best reflects the course guideline?",
    ]
    correct_options = [
        "Understand the process and apply it correctly",
        "Follow the recommended store process",
        "Use the learning to improve customer experience",
        "Apply the training in daily work",
        "Ask the right questions before taking action",
    ]

    questions = []
    for index in range(count):
        keyword = keywords[index % len(keywords)] if keywords else "training"
        sentence = sentences[index % len(sentences)] if sentences else "Apply the course learning in daily store work."
        question_text = templates[index % len(templates)]
        if keyword:
            question_text = f"{question_text} Related topic: {keyword.title()}."
        correct = correct_options[index % len(correct_options)]
        options = [
            correct,
            "Ignore the customer requirement",
            "Skip the process and directly close the task",
            "Avoid product or policy explanation",
        ]
        questions.append(
            {
                "question_type": "mcq_single",
                "question": question_text,
                "options": options,
                "correct_answer": correct,
                "marks": 1,
                "explanation": sentence[:250],
                "difficulty": "easy",
                "status": "active",
            }
        )
    return questions


def log_generation(course_id: str, action_type: str, details: dict | None = None) -> dict:
    logs = read_generation_logs()
    record = {
        "id": f"course-gen-{course_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}",
        "course_id": course_id,
        "action_type": action_type,
        "details": details or {},
        "created_at": now_iso(),
    }
    logs.append(record)
    save_generation_logs(logs)
    return record


# ── Public functions ───────────────────────────────────────────────────────────

def generate_course_from_text(admin: dict, payload: dict) -> dict:
    source_text = payload.get("source_text")
    summary = generate_summary_from_text(source_text)
    objectives = generate_learning_objectives(source_text)

    course = create_course(
        admin=admin,
        payload={
            "title": payload.get("title"),
            "description": payload.get("description"),
            "course_type": "role_based",
            "difficulty": payload.get("difficulty") or "beginner",
            "duration_minutes": payload.get("duration_minutes") or 45,
            "role_keys": payload.get("role_keys") or [],
            "departments": payload.get("departments") or [],
            "skill_levels": payload.get("skill_levels") or [],
            "course_path": payload.get("course_path"),
            "checklist_group": payload.get("checklist_group"),
            "content_source": "admin_text",
            "source_file_url": None,
            "full_content": source_text,
            "summary": summary,
            "learning_objectives": objectives,
            "pass_percentage": payload.get("pass_percentage") or 70,
            "max_attempts": payload.get("max_attempts") or 3,
            "certificate_enabled": True,
            "badge_enabled": True,
            "status": payload.get("status") or "draft",
        },
    )

    generated_lessons = generate_and_attach_lessons(course["id"], source_text)
    generated_questions = generate_and_attach_mcqs(
        course["id"],
        source_text,
        count=int(payload.get("question_count") or 10),
    )

    log_generation(
        course_id=course["id"],
        action_type="generate_course_from_text",
        details={"lessons": len(generated_lessons), "questions": len(generated_questions)},
    )

    return {
        "course": course,
        "lessons": generated_lessons,
        "questions": generated_questions,
    }


def upload_course_source_text(course_id: str, source_text: str) -> dict:
    get_course(course_id)
    summary = generate_summary_from_text(source_text)
    objectives = generate_learning_objectives(source_text)
    updated = update_course(
        course_id,
        {
            "full_content": source_text,
            "summary": summary,
            "learning_objectives": objectives,
            "content_source": "admin_text",
        },
    )
    log_generation(course_id, "upload_source_text", {"text_length": len(source_text)})
    return updated


def generate_and_update_summary(course_id: str) -> dict:
    course = get_course(course_id)
    source_text = course.get("full_content")
    if not source_text:
        raise HTTPException(status_code=400, detail="Course has no source text.")
    summary = generate_summary_from_text(source_text)
    objectives = generate_learning_objectives(source_text)
    updated = update_course(course_id, {"summary": summary, "learning_objectives": objectives})
    log_generation(course_id, "generate_summary")
    return updated


def generate_and_attach_lessons(course_id: str, source_text: str | None = None) -> list[dict]:
    course = get_course(course_id)
    source_text = source_text or course.get("full_content")
    if not source_text:
        raise HTTPException(status_code=400, detail="Course has no source text.")
    generated = generate_lessons_from_text(source_text)
    created = []
    for lesson in generated:
        created.append(
            create_course_lesson(
                course_id,
                {
                    "title": lesson["title"],
                    "content": lesson["content"],
                    "lesson_order": lesson["lesson_order"],
                    "estimated_minutes": lesson["estimated_minutes"],
                    "content_type": "reading",
                    "status": "active",
                },
            )
        )
    log_generation(course_id, "generate_lessons", {"created_count": len(created)})
    return created


def generate_and_attach_mcqs(course_id: str, source_text: str | None = None, count: int = 10) -> list[dict]:
    course = get_course(course_id)
    source_text = source_text or course.get("full_content")
    if not source_text:
        raise HTTPException(status_code=400, detail="Course has no source text.")
    generated = generate_mcqs_from_text(source_text, count=count)
    created = []
    for question in generated:
        created.append(create_course_question(course_id, question))
    log_generation(course_id, "generate_mcqs", {"created_count": len(created)})
    return created


def generate_full_learning_pack(course_id: str, count: int = 10) -> dict:
    course = get_course(course_id)
    source_text = course.get("full_content")
    if not source_text:
        raise HTTPException(status_code=400, detail="Course has no source text.")
    updated_course = generate_and_update_summary(course_id)
    lessons = generate_and_attach_lessons(course_id, source_text)
    questions = generate_and_attach_mcqs(course_id, source_text, count=count)
    log_generation(
        course_id,
        "generate_full_learning_pack",
        {"lessons": len(lessons), "questions": len(questions)},
    )
    return {"course": updated_course, "lessons": lessons, "questions": questions}


# ── PDF upload ────────────────────────────────────────────────────────────────

UPLOAD_DIR = Path("storage/uploads/courses")


async def save_uploaded_course_file(file: UploadFile) -> str:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = (file.filename or "upload.pdf").replace(" ", "_")
    file_path = UPLOAD_DIR / f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{safe_name}"
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)
    return str(file_path)


async def generate_course_from_pdf_upload(admin: dict, file: UploadFile, payload: dict) -> dict:
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_path = await save_uploaded_course_file(file)

    from app.utils.pdf_text import extract_text_from_pdf
    source_text = extract_text_from_pdf(file_path)

    if not source_text or len(source_text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Could not extract enough text from PDF.")

    generation_payload = {**payload, "source_text": source_text, "source_file_url": file_path}
    result = generate_course_from_text(admin=admin, payload=generation_payload)
    result["uploaded_file"] = {
        "filename": file.filename,
        "saved_path": file_path,
        "extracted_text_length": len(source_text),
    }
    return result
