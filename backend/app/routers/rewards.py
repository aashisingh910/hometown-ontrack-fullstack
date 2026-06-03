from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, read_json


router = APIRouter()


RewardType = Literal[
    "points",
    "badge",
    "appreciation",
    "achievement",
    "bonus",
    "general",
]

RewardCategory = Literal[
    "Attendance",
    "Training",
    "Quiz",
    "Target",
    "Checklist",
    "Skill",
    "Coaching",
    "Customer Service",
    "Store Operations",
    "General",
]

CertificateType = Literal[
    "Course Completion",
    "Quiz Excellence",
    "Skill Excellence",
    "Target Champion",
    "Attendance Star",
    "Customer Service Star",
    "Store Operations Champion",
    "General",
]

BadgeLevel = Literal["bronze", "silver", "gold", "platinum"]


class RewardCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    staff_id: str
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=5, max_length=1500)
    reward_type: RewardType = "points"
    category: RewardCategory = "General"
    badge_level: Optional[BadgeLevel] = None
    points: int = Field(default=0, ge=0, le=10000)
    linked_source_module: Optional[str] = None
    linked_source_id: Optional[str] = None


class CertificateCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    staff_id: str
    title: str = Field(..., min_length=3, max_length=150)
    description: str = Field(..., min_length=5, max_length=1500)
    certificate_type: CertificateType = "General"
    score_percentage: Optional[int] = Field(default=None, ge=0, le=100)
    linked_source_module: Optional[str] = None
    linked_source_id: Optional[str] = None


def get_staff_by_id(staff_id: str):
    users = read_json("users.json")
    return next(
        (user for user in users if user.get("id") == staff_id and user.get("role") == "STAFF"),
        None,
    )


def get_store_staff(manager: dict) -> list[dict]:
    users = read_json("users.json")
    return [
        user
        for user in users
        if user.get("role") == "STAFF"
        and user.get("store_code") == manager.get("store_code")
        and user.get("status", "active") == "active"
    ]


def ensure_same_store_staff(staff_id: str, manager: dict) -> dict:
    staff = get_staff_by_id(staff_id)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")
    if staff.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="This staff member does not belong to your store")
    return staff


def build_certificate_number(store_code: str, staff_id: str) -> str:
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    return f"HT-{store_code}-{staff_id[-4:]}-{timestamp}"


def calculate_staff_score(staff: dict) -> dict:
    staff_id = staff.get("id")

    rewards = read_json("rewards.json")
    certificates = read_json("certificates.json")
    quiz_attempts = read_json("quiz_attempts.json")
    course_progress = read_json("course_progress.json")
    skill_ratings = read_json("skill_ratings.json")
    checklist_submissions = read_json("checklist_submissions.json")
    coaching_plans = read_json("coaching_plans.json")
    attendance = read_json("attendance.json")
    targets = read_json("targets.json")

    staff_rewards = [item for item in rewards if item.get("staff_id") == staff_id]
    staff_certificates = [item for item in certificates if item.get("staff_id") == staff_id]

    reward_points = sum(int(item.get("points") or 0) for item in staff_rewards)

    quiz_points = sum(
        20 if item.get("passed") else 0
        for item in quiz_attempts
        if item.get("staff_id") == staff_id
    )

    course_points = sum(
        25
        for item in course_progress
        if item.get("staff_id") == staff_id and item.get("status") == "completed"
    )

    skill_points = sum(
        30 if item.get("competency_level") == "excellent" else
        20 if item.get("competency_level") == "good" else 5
        for item in skill_ratings
        if item.get("staff_id") == staff_id
    )

    checklist_points = sum(
        10 if int(item.get("issue_count") or 0) == 0 else 3
        for item in checklist_submissions
        if item.get("staff_id") == staff_id
    )

    coaching_points = sum(
        15
        for item in coaching_plans
        if item.get("staff_id") == staff_id and item.get("status") == "closed"
    )

    attendance_points = len([
        item for item in attendance
        if item.get("staff_id") == staff_id
        and item.get("attendance_status") in ["present", "on_time"]
    ]) * 2

    target_points = sum(
        25 if int(item.get("achievement_percentage") or item.get("progress_percentage") or 0) >= 100 else
        10 if int(item.get("achievement_percentage") or item.get("progress_percentage") or 0) >= 75 else 0
        for item in targets
        if item.get("staff_id") == staff_id or item.get("assigned_to") == staff_id
    )

    certificate_points = len(staff_certificates) * 15

    total_score = (
        reward_points + quiz_points + course_points + skill_points
        + checklist_points + coaching_points + attendance_points
        + target_points + certificate_points
    )

    return {
        "staff_id": staff_id,
        "staff_name": staff.get("full_name"),
        "staff_email": staff.get("email"),
        "employee_code": staff.get("employee_code"),
        "store_code": staff.get("store_code"),
        "store_id": staff.get("store_id"),
        "store_name": staff.get("store_name"),
        "reward_points": reward_points,
        "quiz_points": quiz_points,
        "course_points": course_points,
        "skill_points": skill_points,
        "checklist_points": checklist_points,
        "coaching_points": coaching_points,
        "attendance_points": attendance_points,
        "target_points": target_points,
        "certificate_points": certificate_points,
        "total_score": total_score,
        "reward_count": len(staff_rewards),
        "certificate_count": len(staff_certificates),
    }


@router.post("/manager/rewards")
async def create_reward(
    payload: RewardCreatePayload,
    manager=Depends(get_current_manager),
):
    staff = ensure_same_store_staff(payload.staff_id, manager)

    reward = append_item(
        "rewards.json",
        {
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "store_id": staff.get("store_id"),
            "store_name": staff.get("store_name"),
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "reward_type": payload.reward_type,
            "category": payload.category,
            "badge_level": payload.badge_level,
            "points": payload.points,
            "linked_source_module": payload.linked_source_module,
            "linked_source_id": payload.linked_source_id,
            "awarded_by": manager.get("id"),
            "awarded_by_name": manager.get("full_name"),
            "awarded_at": datetime.utcnow().isoformat(),
            "status": "active",
        },
        id_prefix="reward",
    )

    return reward


@router.get("/manager/rewards")
async def get_manager_rewards(manager=Depends(get_current_manager)):
    rewards = read_json("rewards.json")
    store_rewards = [item for item in rewards if item.get("store_code") == manager.get("store_code")]
    store_rewards.sort(key=lambda item: item.get("awarded_at") or item.get("created_at") or "", reverse=True)

    summary = {
        "total_rewards": len(store_rewards),
        "total_points": sum(int(item.get("points") or 0) for item in store_rewards),
        "badges": len([item for item in store_rewards if item.get("reward_type") == "badge"]),
        "appreciations": len([item for item in store_rewards if item.get("reward_type") == "appreciation"]),
    }

    return {"summary": summary, "rewards": store_rewards}


@router.get("/staff/rewards/my")
async def get_my_rewards(staff=Depends(get_current_staff)):
    rewards = read_json("rewards.json")
    my_rewards = [item for item in rewards if item.get("staff_id") == staff.get("id")]
    my_rewards.sort(key=lambda item: item.get("awarded_at") or item.get("created_at") or "", reverse=True)

    summary = {
        "total_rewards": len(my_rewards),
        "total_points": sum(int(item.get("points") or 0) for item in my_rewards),
        "badges": len([item for item in my_rewards if item.get("reward_type") == "badge"]),
        "appreciations": len([item for item in my_rewards if item.get("reward_type") == "appreciation"]),
    }

    return {"summary": summary, "rewards": my_rewards}


@router.post("/manager/certificates")
async def create_certificate(
    payload: CertificateCreatePayload,
    manager=Depends(get_current_manager),
):
    staff = ensure_same_store_staff(payload.staff_id, manager)

    certificate = append_item(
        "certificates.json",
        {
            "certificate_number": build_certificate_number(manager.get("store_code"), staff.get("id")),
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "staff_email": staff.get("email"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "store_id": staff.get("store_id"),
            "store_name": staff.get("store_name"),
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "certificate_type": payload.certificate_type,
            "score_percentage": payload.score_percentage,
            "linked_source_module": payload.linked_source_module,
            "linked_source_id": payload.linked_source_id,
            "issued_by": manager.get("id"),
            "issued_by_name": manager.get("full_name"),
            "issued_at": datetime.utcnow().isoformat(),
            "verification_status": "valid",
            "status": "active",
        },
        id_prefix="certificate",
    )

    return certificate


@router.get("/manager/certificates")
async def get_manager_certificates(manager=Depends(get_current_manager)):
    certificates = read_json("certificates.json")
    store_certificates = [item for item in certificates if item.get("store_code") == manager.get("store_code")]
    store_certificates.sort(key=lambda item: item.get("issued_at") or item.get("created_at") or "", reverse=True)

    summary = {
        "total_certificates": len(store_certificates),
        "course_completion": len([item for item in store_certificates if item.get("certificate_type") == "Course Completion"]),
        "skill_excellence": len([item for item in store_certificates if item.get("certificate_type") == "Skill Excellence"]),
        "target_champion": len([item for item in store_certificates if item.get("certificate_type") == "Target Champion"]),
    }

    return {"summary": summary, "certificates": store_certificates}


@router.get("/staff/certificates/my")
async def get_my_certificates(staff=Depends(get_current_staff)):
    certificates = read_json("certificates.json")
    my_certificates = [item for item in certificates if item.get("staff_id") == staff.get("id")]
    my_certificates.sort(key=lambda item: item.get("issued_at") or item.get("created_at") or "", reverse=True)
    return my_certificates


@router.get("/manager/leaderboard")
async def get_manager_leaderboard(manager=Depends(get_current_manager)):
    staff_members = get_store_staff(manager)
    rows = [calculate_staff_score(staff) for staff in staff_members]
    rows.sort(key=lambda item: item.get("total_score") or 0, reverse=True)

    ranked_rows = []
    for index, row in enumerate(rows):
        ranked_rows.append({
            **row,
            "rank": index + 1,
            "level": (
                "Platinum" if row["total_score"] >= 500 else
                "Gold" if row["total_score"] >= 300 else
                "Silver" if row["total_score"] >= 150 else
                "Bronze"
            ),
        })

    return {
        "leaderboard": ranked_rows,
        "top_performer": ranked_rows[0] if ranked_rows else None,
    }


@router.get("/staff/leaderboard")
async def get_staff_leaderboard(staff=Depends(get_current_staff)):
    users = read_json("users.json")
    store_staff = [
        user for user in users
        if user.get("role") == "STAFF"
        and user.get("store_code") == staff.get("store_code")
        and user.get("status", "active") == "active"
    ]

    rows = [calculate_staff_score(user) for user in store_staff]
    rows.sort(key=lambda item: item.get("total_score") or 0, reverse=True)

    ranked_rows = []
    for index, row in enumerate(rows):
        ranked_rows.append({
            **row,
            "rank": index + 1,
            "is_me": row.get("staff_id") == staff.get("id"),
            "level": (
                "Platinum" if row["total_score"] >= 500 else
                "Gold" if row["total_score"] >= 300 else
                "Silver" if row["total_score"] >= 150 else
                "Bronze"
            ),
        })

    my_rank = next((row for row in ranked_rows if row.get("staff_id") == staff.get("id")), None)

    return {"leaderboard": ranked_rows, "my_rank": my_rank}
