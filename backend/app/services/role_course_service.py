from __future__ import annotations

from datetime import date, datetime

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def read_courses() -> list[dict]:
    return read_json("courses.json")


def read_users() -> list[dict]:
    return read_json("users.json")


def read_progress() -> list[dict]:
    return read_json("course_progress.json")


def read_assigned_users() -> list[dict]:
    return read_json("course_assigned_users.json")


def save_assigned_users(data: list[dict]) -> None:
    write_json("course_assigned_users.json", data)


def course_matches_staff(course: dict, staff: dict) -> bool:
    if course.get("status") != "published":
        return False
    role_keys = course.get("role_keys") or []
    departments = course.get("departments") or []
    skill_levels = course.get("skill_levels") or []
    job_status = course.get("job_status") or []
    store_codes = course.get("store_codes") or []
    zones = course.get("zones") or []
    course_path = course.get("course_path")
    if role_keys and staff.get("role_key") not in role_keys:
        return False
    if departments and staff.get("department") not in departments:
        return False
    if skill_levels and staff.get("skill_level") not in skill_levels:
        return False
    if job_status and staff.get("job_status") not in job_status:
        return False
    if store_codes and str(staff.get("store_code")) not in [str(x) for x in store_codes]:
        return False
    if zones and staff.get("zone") not in zones:
        return False
    if course_path and staff.get("course_path") and course_path != staff.get("course_path"):
        return False
    return True


def _enrich_with_progress(course: dict, staff_id: str, all_progress: list[dict]) -> dict:
    prog = next(
        (p for p in all_progress if p.get("staff_id") == staff_id and p.get("course_id") == course.get("id")),
        None,
    )
    pct = float((prog or {}).get("progress_percentage") or 0)
    status = (prog or {}).get("status") or "not_started"
    return {
        **course,
        "progress_percentage": pct,
        "staff_status": status,
        "mandatory": course.get("mandatory", False),
        "priority": course.get("priority", "medium"),
    }


def get_staff_role_courses(staff: dict) -> dict:
    all_courses = read_courses()
    all_progress = read_progress()
    matching = [c for c in all_courses if course_matches_staff(c, staff)]
    enriched = [_enrich_with_progress(c, staff.get("id", ""), all_progress) for c in matching]
    enriched.sort(key=lambda x: (
        0 if x.get("mandatory") else 1,
        {"high": 0, "medium": 1, "low": 2}.get(x.get("priority", "medium"), 1),
    ))
    return {
        "employee_code": staff.get("employee_code"),
        "role_key": staff.get("role_key"),
        "department": staff.get("department"),
        "skill_level": staff.get("skill_level"),
        "total_courses": len(enriched),
        "mandatory_count": sum(1 for c in enriched if c.get("mandatory")),
        "completed_count": sum(1 for c in enriched if c.get("staff_status") == "completed"),
        "assigned_courses": enriched,
    }


def get_manager_team_courses(manager: dict) -> dict:
    team = [
        u for u in read_users()
        if u.get("role") in ("STAFF", "staff")
        and str(u.get("store_code")) == str(manager.get("store_code"))
    ]
    all_courses = read_courses()
    all_progress = read_progress()
    team_data = []
    for staff in team:
        matching = [c for c in all_courses if course_matches_staff(c, staff)]
        enriched = [_enrich_with_progress(c, staff.get("id", ""), all_progress) for c in matching]
        completed = sum(1 for c in enriched if c.get("staff_status") == "completed")
        total = len(enriched)
        team_data.append({
            "staff_id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "staff_name": staff.get("full_name"),
            "role_key": staff.get("role_key"),
            "department": staff.get("department"),
            "total_courses": total,
            "completed_courses": completed,
            "completion_rate": round((completed / total) * 100, 2) if total else 0,
            "mandatory_pending": sum(
                1 for c in enriched if c.get("mandatory") and c.get("staff_status") != "completed"
            ),
        })
    return {
        "store_code": manager.get("store_code"),
        "team_count": len(team),
        "team": team_data,
    }


def get_admin_coverage() -> dict:
    all_courses = read_courses()
    all_users = [u for u in read_users() if u.get("role") in ("STAFF", "staff")]
    all_progress = read_progress()
    role_map: dict[str, dict] = {}
    for staff in all_users:
        rk = staff.get("role_key") or "unassigned"
        if rk not in role_map:
            role_map[rk] = {"role_key": rk, "staff_count": 0, "courses": set(), "mandatory_courses": set()}
        role_map[rk]["staff_count"] += 1
        for c in all_courses:
            if course_matches_staff(c, staff):
                role_map[rk]["courses"].add(c.get("id"))
                if c.get("mandatory"):
                    role_map[rk]["mandatory_courses"].add(c.get("id"))
    role_summaries = []
    for rk, info in role_map.items():
        courses_list = list(info["courses"])
        role_summaries.append({
            "role_key": rk,
            "staff_count": info["staff_count"],
            "assigned_courses": len(courses_list),
            "mandatory_courses": len(info["mandatory_courses"]),
        })
    roles_with = sum(1 for r in role_summaries if r["assigned_courses"] > 0)
    roles_without = [r["role_key"] for r in role_summaries if r["assigned_courses"] == 0]
    total_roles = len(role_summaries)
    return {
        "total_roles": total_roles,
        "roles_with_courses": roles_with,
        "roles_without_courses": len(roles_without),
        "missing_roles": roles_without,
        "coverage_percentage": round((roles_with / total_roles) * 100, 2) if total_roles else 0,
        "role_summaries": role_summaries,
    }


def get_admin_gaps() -> dict:
    all_courses = read_courses()
    all_users = [u for u in read_users() if u.get("role") in ("STAFF", "staff")]
    all_progress = read_progress()
    mandatory_gaps = []
    for staff in all_users:
        for c in all_courses:
            if not course_matches_staff(c, staff) or not c.get("mandatory"):
                continue
            prog = next(
                (p for p in all_progress if p.get("staff_id") == staff.get("id") and p.get("course_id") == c.get("id")),
                None,
            )
            status = (prog or {}).get("status") or "not_started"
            if status != "completed":
                mandatory_gaps.append({
                    "staff_id": staff.get("id"),
                    "employee_code": staff.get("employee_code"),
                    "staff_name": staff.get("full_name"),
                    "store_code": staff.get("store_code"),
                    "role_key": staff.get("role_key"),
                    "department": staff.get("department"),
                    "course_id": c.get("id"),
                    "course_title": c.get("title"),
                    "status": status,
                    "progress_percentage": float((prog or {}).get("progress_percentage") or 0),
                })
    store_map: dict[str, int] = {}
    for g in mandatory_gaps:
        sc = str(g.get("store_code") or "unknown")
        store_map[sc] = store_map.get(sc, 0) + 1
    return {
        "total_mandatory_gaps": len(mandatory_gaps),
        "gaps": mandatory_gaps[:100],
        "store_gap_summary": [{"store_code": sc, "gap_count": cnt} for sc, cnt in sorted(store_map.items(), key=lambda x: -x[1])],
    }


def auto_assign_courses(admin: dict) -> dict:
    all_courses = read_courses()
    all_users = [u for u in read_users() if u.get("role") in ("STAFF", "staff")]
    assigned_records = read_assigned_users()
    existing_keys = {(r.get("staff_id"), r.get("course_id")) for r in assigned_records}
    new_assignments = []
    for staff in all_users:
        for course in all_courses:
            if not course_matches_staff(course, staff):
                continue
            key = (staff.get("id"), course.get("id"))
            if key in existing_keys:
                continue
            record = {
                "id": f"cau-{staff.get('employee_code')}-{course.get('id')}-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}",
                "staff_id": staff.get("id"),
                "employee_code": staff.get("employee_code"),
                "staff_name": staff.get("full_name"),
                "course_id": course.get("id"),
                "course_title": course.get("title"),
                "mandatory": course.get("mandatory", False),
                "assigned_by": admin.get("id"),
                "assigned_at": now_iso(),
                "due_date": None,
                "status": "assigned",
            }
            assigned_records.append(record)
            new_assignments.append(record)
            existing_keys.add(key)
    save_assigned_users(assigned_records)
    return {
        "total_new_assignments": len(new_assignments),
        "assignments": new_assignments,
    }
