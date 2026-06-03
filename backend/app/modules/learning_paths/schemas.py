from datetime import datetime
from pydantic import BaseModel
from typing import Optional, List


class LearningPathCourseOut(BaseModel):
    id: str
    course_id: str
    course_title: str
    course_category: str
    difficulty_level: str
    estimated_duration_minutes: int
    sort_order: int
    is_required: bool
    is_completed: bool
    is_locked: bool  # true if previous course not completed
    progress_percentage: float

    model_config = {"from_attributes": True}


class LearningPathOut(BaseModel):
    id: str
    title: str
    description: Optional[str]
    category: str
    thumbnail_url: Optional[str]
    status: str
    enrollment_status: str  # not_enrolled, enrolled, in_progress, completed
    progress_percentage: float
    total_courses: int
    completed_courses: int
    courses: List[LearningPathCourseOut] = []
    enrolled_at: Optional[datetime]
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class EnrollRequest(BaseModel):
    pass


class CreateLearningPathRequest(BaseModel):
    title: str
    description: Optional[str] = None
    category: str
    thumbnail_url: Optional[str] = None
    course_ids: List[str] = []
