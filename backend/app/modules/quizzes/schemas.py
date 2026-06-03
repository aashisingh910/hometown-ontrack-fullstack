from datetime import datetime
from pydantic import BaseModel


class QuizOptionOut(BaseModel):
    id: str
    option_text: str
    is_correct: bool = False
    model_config = {"from_attributes": True}


class QuizOptionOutNoAnswer(BaseModel):
    id: str
    option_text: str
    model_config = {"from_attributes": True}


class QuizQuestionOut(BaseModel):
    id: str
    question_text: str
    question_type: str
    marks: int
    options: list[QuizOptionOutNoAnswer] = []
    model_config = {"from_attributes": True}


class QuizOut(BaseModel):
    id: str
    course_id: str | None = None
    title: str
    description: str | None = None
    time_limit_minutes: int
    passing_score: int
    max_attempts: int
    attempts_used: int = 0
    questions: list[QuizQuestionOut] = []
    model_config = {"from_attributes": True}


class QuizSubmitRequest(BaseModel):
    answers: dict[str, str]
    time_taken_seconds: int | None = None


class QuizResultOut(BaseModel):
    attempt_id: str
    quiz_id: str
    score: float
    total_marks: float
    percentage: float
    passed: bool
    attempt_number: int
    submitted_at: datetime
    model_config = {"from_attributes": True}
