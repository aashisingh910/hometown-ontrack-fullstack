from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException, BadRequestException
from .models import Quiz, QuizQuestion, QuizOption, QuizAttempt
from .schemas import QuizOut, QuizQuestionOut, QuizOptionOutNoAnswer, QuizSubmitRequest, QuizResultOut

router = APIRouter(tags=["quizzes"])


def _build_quiz_out(quiz: Quiz, user_id: str, db: Session) -> QuizOut:
    questions = db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).order_by(QuizQuestion.sort_order).all()
    question_outs = []
    for q in questions:
        options = db.query(QuizOption).filter(QuizOption.question_id == q.id).order_by(QuizOption.sort_order).all()
        question_outs.append(QuizQuestionOut(
            id=q.id,
            question_text=q.question_text,
            question_type=q.question_type,
            marks=q.marks,
            options=[QuizOptionOutNoAnswer(id=o.id, option_text=o.option_text) for o in options],
        ))
    attempts_used = db.query(QuizAttempt).filter(
        QuizAttempt.quiz_id == quiz.id, QuizAttempt.user_id == user_id
    ).count()
    return QuizOut(
        id=quiz.id,
        course_id=quiz.course_id,
        title=quiz.title,
        description=quiz.description,
        time_limit_minutes=quiz.time_limit_minutes,
        passing_score=quiz.passing_score,
        max_attempts=quiz.max_attempts,
        attempts_used=attempts_used,
        questions=question_outs,
    )


@router.get("/quizzes/my")
def my_quizzes(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    quizzes = db.query(Quiz).filter(Quiz.status == "active").all()
    return ApiResponse.ok([_build_quiz_out(q, current_user.id, db) for q in quizzes])


@router.get("/quizzes/{quiz_id}")
def get_quiz(quiz_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise NotFoundException("Quiz")
    return ApiResponse.ok(_build_quiz_out(quiz, current_user.id, db))


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(
    quiz_id: str,
    body: QuizSubmitRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise NotFoundException("Quiz")

    attempts_count = db.query(QuizAttempt).filter(
        QuizAttempt.quiz_id == quiz_id, QuizAttempt.user_id == current_user.id
    ).count()
    if attempts_count >= quiz.max_attempts:
        raise BadRequestException(f"Maximum attempts ({quiz.max_attempts}) reached for this quiz")

    questions = db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz_id).all()
    total_marks = sum(q.marks for q in questions)
    score = 0.0

    for question in questions:
        selected_opt_id = body.answers.get(question.id)
        if selected_opt_id:
            correct = db.query(QuizOption).filter(
                QuizOption.question_id == question.id, QuizOption.is_correct == True
            ).first()
            if correct and correct.id == selected_opt_id:
                score += question.marks

    percentage = round((score / total_marks * 100), 1) if total_marks else 0.0
    passed = percentage >= quiz.passing_score

    attempt = QuizAttempt(
        quiz_id=quiz_id,
        user_id=current_user.id,
        attempt_number=attempts_count + 1,
        score=score,
        total_marks=total_marks,
        percentage=percentage,
        passed=passed,
        submitted_at=datetime.now(timezone.utc),
        time_taken_seconds=body.time_taken_seconds,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return ApiResponse.ok(QuizResultOut.model_validate(attempt), "Quiz submitted")


@router.get("/quizzes/{quiz_id}/result")
def get_result(quiz_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    attempt = db.query(QuizAttempt).filter(
        QuizAttempt.quiz_id == quiz_id,
        QuizAttempt.user_id == current_user.id,
    ).order_by(QuizAttempt.submitted_at.desc()).first()
    if not attempt:
        raise NotFoundException("Quiz result")
    return ApiResponse.ok(QuizResultOut.model_validate(attempt))


@router.get("/quizzes/my-results")
def my_results(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == current_user.id).order_by(QuizAttempt.submitted_at.desc()).all()
    return ApiResponse.ok([QuizResultOut.model_validate(a) for a in attempts])
