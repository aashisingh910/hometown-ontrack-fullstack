from typing import Any, List, Optional

from pydantic import BaseModel, Field


class CourseCreatePayload(BaseModel):
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=5)
    course_type: str = "role_based"
    difficulty: str = "beginner"
    duration_minutes: int = 30

    role_keys: List[str] = []
    departments: List[str] = []
    skill_levels: List[str] = []

    course_path: Optional[str] = None
    checklist_group: Optional[str] = None

    content_source: str = "admin_text"
    source_file_url: Optional[str] = None
    full_content: Optional[str] = None
    summary: Optional[str] = None
    learning_objectives: List[str] = []

    pass_percentage: float = 70
    max_attempts: int = 3
    certificate_enabled: bool = True
    badge_enabled: bool = True
    status: str = "draft"


class CourseUpdatePayload(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    course_type: Optional[str] = None
    difficulty: Optional[str] = None
    duration_minutes: Optional[int] = None

    role_keys: Optional[List[str]] = None
    departments: Optional[List[str]] = None
    skill_levels: Optional[List[str]] = None

    course_path: Optional[str] = None
    checklist_group: Optional[str] = None

    full_content: Optional[str] = None
    summary: Optional[str] = None
    learning_objectives: Optional[List[str]] = None

    pass_percentage: Optional[float] = None
    max_attempts: Optional[int] = None
    certificate_enabled: Optional[bool] = None
    badge_enabled: Optional[bool] = None
    status: Optional[str] = None


class CourseLessonCreatePayload(BaseModel):
    title: str
    content: str
    lesson_order: int = 1
    estimated_minutes: int = 5
    content_type: str = "reading"
    status: str = "active"


class CourseRoleAssignPayload(BaseModel):
    role_keys: List[str] = []
    departments: List[str] = []
    skill_levels: List[str] = []
    course_path: Optional[str] = None
    checklist_group: Optional[str] = None


class CourseQuestionCreatePayload(BaseModel):
    question_type: str = "mcq_single"
    question: str
    options: List[str] = []
    correct_answer: Any
    marks: float = 1
    explanation: Optional[str] = None
    difficulty: str = "easy"
    status: str = "active"


class CourseMockQuestionsPayload(BaseModel):
    count: int = 5


class CourseAssessmentSubmitPayload(BaseModel):
    answers: List[dict]


class CourseLessonUpdatePayload(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    lesson_order: Optional[int] = None
    estimated_minutes: Optional[int] = None
    content_type: Optional[str] = None
    status: Optional[str] = None


class CourseQuestionUpdatePayload(BaseModel):
    question_type: Optional[str] = None
    question: Optional[str] = None
    options: Optional[List[str]] = None
    correct_answer: Optional[Any] = None
    marks: Optional[float] = None
    explanation: Optional[str] = None
    difficulty: Optional[str] = None
    status: Optional[str] = None
