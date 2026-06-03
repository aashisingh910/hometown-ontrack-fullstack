from typing import List, Optional

from pydantic import BaseModel, Field


class CourseGenerateFromTextPayload(BaseModel):
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=5)
    source_text: str = Field(..., min_length=20)

    role_keys: List[str] = []
    departments: List[str] = []
    skill_levels: List[str] = []

    course_path: Optional[str] = None
    checklist_group: Optional[str] = None

    difficulty: str = "beginner"
    duration_minutes: int = 45
    pass_percentage: float = 70
    max_attempts: int = 3
    question_count: int = 10
    status: str = "draft"


class CourseSourceTextPayload(BaseModel):
    source_text: str = Field(..., min_length=20)


class CourseGenerateQuestionsPayload(BaseModel):
    count: int = 10
