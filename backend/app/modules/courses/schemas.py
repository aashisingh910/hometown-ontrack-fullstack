from datetime import datetime
from pydantic import BaseModel
from typing import Optional, List


class LessonOut(BaseModel):
    id: str
    module_id: str
    course_id: str
    title: str
    lesson_type: str
    content: Optional[str] = None
    video_url: Optional[str] = None
    pdf_url: Optional[str] = None
    duration_minutes: int
    sort_order: int
    is_mandatory: bool
    is_completed: bool = False

    model_config = {"from_attributes": True}


class ModuleOut(BaseModel):
    id: str
    course_id: str
    title: str
    description: Optional[str] = None
    sort_order: int
    lessons: List[LessonOut] = []

    model_config = {"from_attributes": True}


class CourseOut(BaseModel):
    id: str
    title: str
    description: str | None = None
    category: str
    thumbnail_url: Optional[str] = None
    difficulty_level: str
    estimated_duration_minutes: int
    passing_score: int
    certificate_enabled: bool
    status: str
    progress_percentage: float = 0.0
    progress_status: str = "not_started"
    modules: List[ModuleOut] = []
    model_config = {"from_attributes": True}


class CourseCreate(BaseModel):
    title: str
    description: str | None = None
    category: str
    thumbnail_url: Optional[str] = None
    difficulty_level: str = "beginner"
    estimated_duration_minutes: int = 60
    passing_score: int = 70
    certificate_enabled: bool = True


class LessonCreate(BaseModel):
    title: str
    lesson_type: str = "text"
    content: Optional[str] = None
    video_url: Optional[str] = None
    pdf_url: Optional[str] = None
    duration_minutes: int = 5
    sort_order: int = 0
    is_mandatory: bool = True


class ModuleCreate(BaseModel):
    title: str
    description: Optional[str] = None
    sort_order: int = 0
    lessons: List[LessonCreate] = []


class AssignCourseRequest(BaseModel):
    user_ids: list[str]


class UpdateProgressRequest(BaseModel):
    progress_percentage: float
    status: str | None = None


class CompleteLessonRequest(BaseModel):
    pass
