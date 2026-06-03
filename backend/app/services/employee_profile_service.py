from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def sanitize_user(user: dict | None) -> dict | None:
    if not user:
        return None
    blocked = {"password", "password_hash"}
    return {k: v for k, v in user.items() if k not in blocked}


def get_users() -> list[dict]:
    return read_json("users.json")


def save_users(users: list[dict]) -> None:
    write_json("users.json", users)


def get_profiles() -> list[dict]:
    return read_json("employee_profiles.json")


def save_profiles(profiles: list[dict]) -> None:
    write_json("employee_profiles.json", profiles)


def get_staff_user(staff_id: str) -> dict | None:
    return next(
        (u for u in get_users() if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )


def get_profile_by_staff_id(staff_id: str) -> dict | None:
    return next(
        (p for p in get_profiles() if p.get("staff_id") == staff_id),
        None,
    )


def calculate_profile_completion(profile: dict) -> int:
    fields = [
        "full_name", "email", "mobile", "department", "designation",
        "store_name", "manager_name", "profile_photo_url", "alternate_mobile",
        "address", "emergency_contact_name", "emergency_contact_mobile", "preferred_language",
    ]
    completed = sum(1 for f in fields if profile.get(f))
    return round((completed / len(fields)) * 100)


def create_profile_from_user(user: dict) -> dict:
    ts = now_iso()
    profile = {
        "id": f"profile-{user.get('employee_code')}",
        "staff_id": user.get("id"),
        "employee_code": user.get("employee_code"),
        "full_name": user.get("full_name"),
        "email": user.get("email"),
        "mobile": user.get("mobile"),
        "department": user.get("department"),
        "designation": user.get("designation"),
        "role_key": user.get("role_key"),
        "job_status": user.get("job_status") or "active",
        "employment_type": user.get("employment_type") or "full_time",
        "store_id": user.get("store_id"),
        "store_code": user.get("store_code"),
        "site_code": user.get("site_code"),
        "store_name": user.get("store_name"),
        "city": user.get("city"),
        "state": user.get("state"),
        "zone": user.get("zone"),
        "manager_id": user.get("manager_id"),
        "manager_name": user.get("manager_name"),
        "manager_email": user.get("manager_email"),
        "profile_photo_url": user.get("profile_photo_url"),
        "alternate_mobile": user.get("alternate_mobile"),
        "address": user.get("address"),
        "emergency_contact_name": user.get("emergency_contact_name"),
        "emergency_contact_mobile": user.get("emergency_contact_mobile"),
        "preferred_language": user.get("preferred_language") or "English",
        "bio": user.get("bio"),
        "skill_level": user.get("skill_level") or "new",
        "risk_status": user.get("risk_status") or "normal",
        "profile_completion_percentage": 0,
        "created_from": "auto_generated_from_users",
        "created_at": ts,
        "updated_at": ts,
    }
    profile["profile_completion_percentage"] = calculate_profile_completion(profile)
    return profile


def ensure_profile_exists(staff_id: str) -> dict:
    profile = get_profile_by_staff_id(staff_id)
    if profile:
        return profile

    user = get_staff_user(staff_id)
    if not user:
        raise HTTPException(status_code=404, detail="Staff user not found")

    profile = create_profile_from_user(user)
    profiles = get_profiles()
    profiles.append(profile)
    save_profiles(profiles)
    return profile


def get_employee_profile_summary(staff_id: str) -> dict:
    user = get_staff_user(staff_id)
    if not user:
        raise HTTPException(status_code=404, detail="Employee not found")

    profile = ensure_profile_exists(staff_id)

    monthly_targets = read_json("monthly_targets.json")
    daily_targets = read_json("daily_targets.json")
    weekly_offs = read_json("weekly_offs.json")
    attendance_sessions = read_json("attendance_sessions.json")
    course_results = read_json("course_results.json")
    awards = read_json("awards.json")
    certificates = read_json("certificates.json")
    incentives = read_json("employee_incentives.json")

    employee_code = str(user.get("employee_code"))
    user_id = user.get("id")

    def match(item: dict) -> bool:
        return (
            str(item.get("employee_code")) == employee_code
            or item.get("staff_id") == user_id
        )

    my_monthly = [i for i in monthly_targets if match(i)]
    my_daily = [i for i in daily_targets if match(i)]
    my_offs = [i for i in weekly_offs if match(i)]
    my_att = [i for i in attendance_sessions if match(i)]
    my_courses = [i for i in course_results if match(i)]
    my_awards = [i for i in awards if match(i)]
    my_certs = [i for i in certificates if match(i)]
    my_incentives = [i for i in incentives if match(i)]

    return {
        "user": sanitize_user(user),
        "profile": profile,
        "summary": {
            "monthly_target_count": len(my_monthly),
            "daily_target_count": len(my_daily),
            "weekly_off_count": len(my_offs),
            "attendance_session_count": len(my_att),
            "course_attempt_count": len(my_courses),
            "award_count": len(my_awards),
            "certificate_count": len(my_certs),
            "incentive_record_count": len(my_incentives),
        },
        "monthly_targets": my_monthly,
        "weekly_offs": my_offs,
        "recent_attendance": my_att[-10:],
        "course_results": my_courses,
        "awards": my_awards,
        "certificates": my_certs,
        "incentives": my_incentives,
    }


def update_staff_personal_profile(staff_id: str, payload: dict) -> dict:
    ensure_profile_exists(staff_id)
    profiles = get_profiles()

    idx = next((i for i, p in enumerate(profiles) if p.get("staff_id") == staff_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    allowed = {
        "profile_photo_url", "alternate_mobile", "address",
        "emergency_contact_name", "emergency_contact_mobile",
        "preferred_language", "bio",
    }
    clean = {k: v for k, v in payload.items() if k in allowed}

    updated = {**profiles[idx], **clean, "updated_at": now_iso()}
    updated["profile_completion_percentage"] = calculate_profile_completion(updated)
    profiles[idx] = updated
    save_profiles(profiles)

    # Mirror personal fields back to users.json so /auth/me reflects them
    users = get_users()
    uidx = next(
        (i for i, u in enumerate(users) if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )
    if uidx is not None:
        users[uidx] = {**users[uidx], **clean, "updated_at": now_iso()}
        save_users(users)

    return updated


def admin_update_employee_profile(staff_id: str, payload: dict) -> dict:
    ensure_profile_exists(staff_id)
    profiles = get_profiles()

    idx = next((i for i, p in enumerate(profiles) if p.get("staff_id") == staff_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Admin update: only non-None values from payload
    clean = {k: v for k, v in payload.items() if v is not None}

    updated = {**profiles[idx], **clean, "updated_at": now_iso()}
    updated["profile_completion_percentage"] = calculate_profile_completion(updated)
    profiles[idx] = updated
    save_profiles(profiles)

    users = get_users()
    uidx = next(
        (i for i, u in enumerate(users) if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )
    if uidx is not None:
        users[uidx] = {**users[uidx], **clean, "updated_at": now_iso()}
        save_users(users)

    return updated


def manager_get_employee_profile(manager: dict, staff_id: str) -> dict:
    user = get_staff_user(staff_id)
    if not user:
        raise HTTPException(status_code=404, detail="Employee not found")

    if str(user.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(
            status_code=403,
            detail="Employee does not belong to this manager's store",
        )

    return get_employee_profile_summary(staff_id)


def admin_get_employee_profile(staff_id: str) -> dict:
    return get_employee_profile_summary(staff_id)


def staff_get_my_profile(staff: dict) -> dict:
    return get_employee_profile_summary(staff.get("id"))
