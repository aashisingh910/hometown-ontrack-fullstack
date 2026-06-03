from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, find_item_by_id, generate_id, read_json

router = APIRouter()


# ─── Models ───────────────────────────────────────────────────────────────────

class SkillItemCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: Optional[str] = None
    title: str
    description: Optional[str] = None
    category: str = "General"
    expected_level: int = 3
    priority: str = "medium"
    sort_order: int = 1


class SkillMatrixCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str
    description: Optional[str] = None
    role_name: Optional[str] = None
    due_date: Optional[str] = None
    assign_scope: str = "store"
    assigned_to: list[str] = []
    skills: list[SkillItemCreate]


class SkillRatingItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    skill_id: str
    rating: int = Field(ge=1, le=5)
    remarks: Optional[str] = None


class SkillRatingPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    staff_id: str
    ratings: list[SkillRatingItem]
    overall_remarks: Optional[str] = None


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _calculate_skill_score(skills: list, ratings: list) -> dict:
    if not skills or not ratings:
        return {
            "score_percentage": 0,
            "competency_level": "critical",
            "low_skill_count": len(skills),
            "high_skill_count": 0,
        }

    rated = {r["skill_id"]: r["rating"] for r in ratings}
    max_possible = len(skills) * 5
    total_achieved = sum(rated.get(s["id"], 0) for s in skills)
    score_pct = round((total_achieved / max_possible) * 100) if max_possible else 0

    if score_pct >= 80:
        level = "excellent"
    elif score_pct >= 60:
        level = "good"
    elif score_pct >= 40:
        level = "needs_improvement"
    else:
        level = "critical"

    low_skills = [s["id"] for s in skills if rated.get(s["id"], 0) < 3]
    high_skills = [s["id"] for s in skills if rated.get(s["id"], 0) >= 4]

    return {
        "score_percentage": score_pct,
        "competency_level": level,
        "low_skill_count": len(low_skills),
        "high_skill_count": len(high_skills),
    }


def _is_visible_to_staff(matrix: dict, staff: dict) -> bool:
    if matrix.get("assign_scope") == "store":
        return True
    assigned_to = matrix.get("assigned_to", [])
    return staff["id"] in assigned_to or staff.get("employee_code") in assigned_to


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.post("/manager/skill-matrices")
async def create_skill_matrix(
    payload: SkillMatrixCreate,
    manager=Depends(get_current_manager),
):
    skills = []
    for i, s in enumerate(payload.skills):
        skill_dict = s.model_dump()
        skill_dict["id"] = s.id or generate_id("sk")
        skill_dict["sort_order"] = s.sort_order or (i + 1)
        skills.append(skill_dict)

    matrix = append_item(
        "skill_matrices",
        {
            "title": payload.title,
            "description": payload.description,
            "role_name": payload.role_name,
            "due_date": payload.due_date,
            "assign_scope": payload.assign_scope,
            "assigned_to": payload.assigned_to,
            "skills": skills,
            "total_skills": len(skills),
            "store_code": manager["store_code"],
            "created_by_id": manager["id"],
            "created_by_name": manager.get("full_name", ""),
            "status": "active",
        },
    )
    return matrix


@router.get("/manager/skill-matrices")
async def get_manager_skill_matrices(manager=Depends(get_current_manager)):
    matrices = read_json("skill_matrices")
    store_matrices = [m for m in matrices if m.get("store_code") == manager["store_code"]]

    ratings = read_json("skill_ratings")
    for matrix in store_matrices:
        matrix_ratings = [r for r in ratings if r.get("matrix_id") == matrix["id"]]
        matrix["rated_staff_count"] = len(matrix_ratings)
        if matrix_ratings:
            avg = sum(r.get("score_percentage", 0) for r in matrix_ratings) / len(matrix_ratings)
            matrix["average_score"] = round(avg, 1)
            matrix["low_skill_staff_count"] = sum(
                1 for r in matrix_ratings if r.get("competency_level") in ("critical", "needs_improvement")
            )
        else:
            matrix["average_score"] = 0
            matrix["low_skill_staff_count"] = 0

    return store_matrices


@router.get("/staff/skill-matrix/my")
async def get_my_skill_matrix(staff=Depends(get_current_staff)):
    matrices = read_json("skill_matrices")
    ratings = read_json("skill_ratings")

    visible = [
        m for m in matrices
        if m.get("store_code") == staff.get("store_code") and _is_visible_to_staff(m, staff)
    ]

    for matrix in visible:
        my_rating = next(
            (r for r in ratings if r.get("matrix_id") == matrix["id"] and r.get("staff_id") == staff["id"]),
            None,
        )
        if my_rating:
            matrix["rating"] = my_rating
            matrix["staff_status"] = "rated"
            matrix["score_percentage"] = my_rating.get("score_percentage", 0)
            matrix["competency_level"] = my_rating.get("competency_level", "critical")
        else:
            matrix["rating"] = None
            matrix["staff_status"] = "pending"
            matrix["score_percentage"] = 0
            matrix["competency_level"] = None

    return visible


@router.post("/manager/skill-matrix/{matrix_id}/ratings")
async def rate_staff_skills(
    matrix_id: str,
    payload: SkillRatingPayload,
    manager=Depends(get_current_manager),
):
    matrix = find_item_by_id("skill_matrices", matrix_id)
    if not matrix or matrix.get("store_code") != manager["store_code"]:
        raise HTTPException(status_code=404, detail="Matrix not found")

    rating_dicts = [r.model_dump() for r in payload.ratings]
    score_info = _calculate_skill_score(matrix.get("skills", []), rating_dicts)

    rating_record = append_item(
        "skill_ratings",
        {
            "matrix_id": matrix_id,
            "staff_id": payload.staff_id,
            "store_code": manager["store_code"],
            "rated_by_id": manager["id"],
            "rated_by_name": manager.get("full_name", ""),
            "ratings": rating_dicts,
            "overall_remarks": payload.overall_remarks,
            "rated_at": datetime.now(timezone.utc).isoformat(),
            **score_info,
        },
    )
    return rating_record


@router.get("/manager/skill-progress")
async def get_manager_skill_progress(manager=Depends(get_current_manager)):
    ratings = read_json("skill_ratings")
    store_ratings = [r for r in ratings if r.get("store_code") == manager["store_code"]]

    total_rated = len(set(r["staff_id"] for r in store_ratings))
    avg_score = (
        round(sum(r.get("score_percentage", 0) for r in store_ratings) / len(store_ratings), 1)
        if store_ratings
        else 0
    )
    low_skill = sum(
        1 for r in store_ratings if r.get("competency_level") in ("critical", "needs_improvement")
    )
    excellent = sum(1 for r in store_ratings if r.get("competency_level") == "excellent")

    return {
        "summary": {
            "total_rated_staff": total_rated,
            "average_score": avg_score,
            "low_skill_staff": low_skill,
            "excellent_staff": excellent,
        },
        "ratings": store_ratings,
    }
