from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, find_item_by_id, read_json

router = APIRouter()

QuizQuestionType = Literal[
    "single_choice",
    "multiple_choice",
    "true_false",
    "image_based",
    "video_based",
    "match_following",
]

Priority = Literal["low", "medium", "high", "urgent"]
AssignScope = Literal["store", "individual"]


class QuizOption(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(..., min_length=1, max_length=50)
    text: str = Field(..., min_length=1, max_length=500)


class QuizQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(..., min_length=1, max_length=50)
    question: str = Field(..., min_length=3, max_length=1000)
    question_type: QuizQuestionType = "single_choice"
    options: list[QuizOption] = Field(default_factory=list)
    correct_answer_ids: list[str] = Field(default_factory=list)
    points: int = Field(default=1, ge=1, le=20)
    explanation: Optional[str] = Field(default=None, max_length=1000)
    media_url: Optional[str] = None


class QuizCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=5, max_length=1000)
    instructions: Optional[str] = Field(default=None, max_length=1500)
    category: Optional[str] = Field(default=None, max_length=100)
    priority: Priority = "medium"
    duration_minutes: int = Field(default=15, ge=1, le=180)
    pass_percentage: int = Field(default=60, ge=0, le=100)
    due_date: Optional[str] = None
    assign_scope: AssignScope = "store"
    assigned_to: list[str] = Field(default_factory=list)
    questions: list[QuizQuestion] = Field(..., min_length=1)


class QuizAttemptPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    answers: dict[str, list[str]] = Field(default_factory=dict)


def _validate_date(value: str | None, field_name: str) -> None:
    if not value:
        return
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{field_name} must be in YYYY-MM-DD format")


def _get_store_staff_ids(store_code: str) -> set[str]:
    users = read_json("users.json")
    return {
        u.get("id")
        for u in users
        if u.get("role") == "STAFF"
        and u.get("store_code") == store_code
        and u.get("status", "active") == "active"
    }


def _validate_questions(questions: list[QuizQuestion]) -> None:
    for q in questions:
        if q.question_type in ["single_choice", "multiple_choice", "true_false", "image_based", "video_based"]:
            if len(q.options) < 2:
                raise HTTPException(status_code=400, detail=f"Question {q.id} must have at least 2 options")
            option_ids = {o.id for o in q.options}
            bad = [a for a in q.correct_answer_ids if a not in option_ids]
            if bad:
                raise HTTPException(status_code=400, detail=f"Question {q.id} has invalid correct answer IDs")
            if not q.correct_answer_ids:
                raise HTTPException(status_code=400, detail=f"Question {q.id} must have at least one correct answer")


def _is_visible_to_staff(quiz: dict[str, Any], staff: dict[str, Any]) -> bool:
    assigned_to = quiz.get("assigned_to") or []
    if staff.get("id") in assigned_to or staff.get("email") in assigned_to or staff.get("employee_code") in assigned_to:
        return True
    if quiz.get("assign_scope", "store") == "store" and quiz.get("store_code") == staff.get("store_code"):
        return True
    if not assigned_to and quiz.get("store_code") == staff.get("store_code"):
        return True
    return False


def _strip_answers(quiz: dict[str, Any]) -> dict[str, Any]:
    safe = dict(quiz)
    safe["questions"] = [
        {k: v for k, v in q.items() if k not in ("correct_answer_ids", "explanation")}
        for q in safe.get("questions", [])
    ]
    return safe


def _score_attempt(quiz: dict[str, Any], answers: dict[str, list[str]]) -> dict[str, Any]:
    questions = quiz.get("questions") or []
    total_points = 0
    earned_points = 0
    breakdown = []
    for q in questions:
        qid = q.get("id")
        pts = int(q.get("points") or 1)
        total_points += pts
        correct = sorted(q.get("correct_answer_ids") or [])
        submitted = sorted(answers.get(qid) or [])
        is_correct = correct == submitted
        if is_correct:
            earned_points += pts
        breakdown.append({
            "question_id": qid,
            "question": q.get("question"),
            "submitted_answer_ids": submitted,
            "correct_answer_ids": correct,
            "is_correct": is_correct,
            "points": pts,
            "earned_points": pts if is_correct else 0,
            "explanation": q.get("explanation"),
        })
    pct = round((earned_points / total_points) * 100) if total_points else 0
    return {
        "total_points": total_points,
        "earned_points": earned_points,
        "percentage": pct,
        "passed": pct >= int(quiz.get("pass_percentage") or 0),
        "breakdown": breakdown,
    }


@router.post("/manager/quizzes")
async def create_quiz(
    payload: QuizCreatePayload,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    _validate_date(payload.due_date, "due_date")
    if payload.assigned_to:
        valid = _get_store_staff_ids(manager.get("store_code"))
        bad = [sid for sid in payload.assigned_to if sid not in valid]
        if bad:
            raise HTTPException(status_code=400, detail=f"Some staff are not in your store: {bad}")
    _validate_questions(payload.questions)

    total_points = sum(q.points for q in payload.questions)
    now = datetime.utcnow().isoformat()
    quiz = append_item(
        "quizzes.json",
        {
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "instructions": payload.instructions.strip() if payload.instructions else None,
            "category": payload.category.strip() if payload.category else None,
            "priority": payload.priority,
            "duration_minutes": payload.duration_minutes,
            "pass_percentage": payload.pass_percentage,
            "due_date": payload.due_date,
            "assign_scope": payload.assign_scope,
            "assigned_to": payload.assigned_to,
            "questions": [q.dict() for q in payload.questions],
            "total_questions": len(payload.questions),
            "total_points": total_points,
            "store_code": manager.get("store_code"),
            "store_id": manager.get("store_id"),
            "store_name": manager.get("store_name"),
            "created_by": manager.get("id"),
            "created_by_name": manager.get("full_name"),
            "status": "active",
            "created_at": now,
            "updated_at": now,
        },
        id_prefix="quiz",
    )
    return quiz


@router.get("/manager/quizzes")
async def get_manager_quizzes(manager: dict[str, Any] = Depends(get_current_manager)):
    quizzes = read_json("quizzes.json")
    attempts = read_json("quiz_attempts.json")
    store_quizzes = [q for q in quizzes if q.get("store_code") == manager.get("store_code")]
    enriched = []
    for quiz in store_quizzes:
        quiz_attempts = [a for a in attempts if a.get("quiz_id") == quiz.get("id")]
        enriched.append({
            **quiz,
            "attempt_count": len(quiz_attempts),
            "passed_count": len([a for a in quiz_attempts if a.get("passed")]),
            "average_score": round(sum(int(a.get("percentage") or 0) for a in quiz_attempts) / len(quiz_attempts)) if quiz_attempts else 0,
        })
    enriched.sort(key=lambda q: q.get("created_at") or "", reverse=True)
    return enriched


@router.get("/staff/quizzes/my")
async def get_my_quizzes(staff: dict[str, Any] = Depends(get_current_staff)):
    quizzes = read_json("quizzes.json")
    attempts = read_json("quiz_attempts.json")
    visible = [q for q in quizzes if q.get("status", "active") == "active" and _is_visible_to_staff(q, staff)]
    response = []
    for quiz in visible:
        staff_attempt = next((a for a in attempts if a.get("quiz_id") == quiz.get("id") and a.get("staff_id") == staff.get("id")), None)
        safe = _strip_answers(quiz)
        response.append({
            **safe,
            "attempt": staff_attempt,
            "staff_status": "completed" if staff_attempt else "pending",
            "score_percentage": staff_attempt.get("percentage") if staff_attempt else None,
            "passed": staff_attempt.get("passed") if staff_attempt else None,
        })
    response.sort(key=lambda q: (q.get("staff_status") == "completed", q.get("due_date") or "9999-12-31"))
    return response


@router.get("/staff/quizzes/{quiz_id}")
async def get_quiz_detail(
    quiz_id: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    quiz = find_item_by_id("quizzes.json", quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if not _is_visible_to_staff(quiz, staff):
        raise HTTPException(status_code=403, detail="This quiz is not assigned to you")
    attempts = read_json("quiz_attempts.json")
    staff_attempt = next((a for a in attempts if a.get("quiz_id") == quiz_id and a.get("staff_id") == staff.get("id")), None)
    safe = _strip_answers(quiz)
    return {
        **safe,
        "attempt": staff_attempt,
        "staff_status": "completed" if staff_attempt else "pending",
        "score_percentage": staff_attempt.get("percentage") if staff_attempt else None,
        "passed": staff_attempt.get("passed") if staff_attempt else None,
    }


@router.post("/staff/quizzes/{quiz_id}/attempt")
async def submit_attempt(
    quiz_id: str,
    payload: QuizAttemptPayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    quiz = find_item_by_id("quizzes.json", quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if not _is_visible_to_staff(quiz, staff):
        raise HTTPException(status_code=403, detail="This quiz is not assigned to you")
    attempts = read_json("quiz_attempts.json")
    existing = next((a for a in attempts if a.get("quiz_id") == quiz_id and a.get("staff_id") == staff.get("id")), None)
    if existing:
        raise HTTPException(status_code=400, detail="You have already attempted this quiz")
    result = _score_attempt(quiz, payload.answers)
    now = datetime.utcnow().isoformat()
    attempt = append_item(
        "quiz_attempts.json",
        {
            "quiz_id": quiz_id,
            "quiz_title": quiz.get("title"),
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "store_id": staff.get("store_id"),
            "store_name": staff.get("store_name"),
            "answers": payload.answers,
            "total_points": result["total_points"],
            "earned_points": result["earned_points"],
            "percentage": result["percentage"],
            "passed": result["passed"],
            "breakdown": result["breakdown"],
            "status": "completed",
            "submitted_at": now,
            "created_at": now,
        },
        id_prefix="quiz-attempt",
    )
    return attempt


@router.get("/manager/quiz-attempts")
async def get_quiz_attempts(manager: dict[str, Any] = Depends(get_current_manager)):
    attempts = read_json("quiz_attempts.json")
    store_attempts = [a for a in attempts if a.get("store_code") == manager.get("store_code")]
    store_attempts.sort(key=lambda a: a.get("submitted_at") or a.get("created_at") or "", reverse=True)
    return store_attempts
