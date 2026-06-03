from __future__ import annotations

from collections import defaultdict

from fastapi import HTTPException

from app.core.json_store import read_json


def read_courses() -> list[dict]:
    return read_json("courses.json")


def read_attempts() -> list[dict]:
    return read_json("course_attempts.json")


def read_progress() -> list[dict]:
    return read_json("course_progress.json")


def read_certificates() -> list[dict]:
    return read_json("course_certificates.json")


def read_badges() -> list[dict]:
    return read_json("course_badges.json")


def read_leaderboard() -> list[dict]:
    return read_json("course_leaderboard.json")


def read_users() -> list[dict]:
    return read_json("users.json")


def get_course_by_id(course_id: str) -> dict:
    course = next((item for item in read_courses() if item.get("id") == course_id), None)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def get_best_attempts(course_id: str | None = None) -> list[dict]:
    attempts = read_attempts()
    if course_id:
        attempts = [item for item in attempts if item.get("course_id") == course_id]

    best_map: dict[str, dict] = {}
    for attempt in attempts:
        key = f"{attempt.get('course_id')}::{attempt.get('staff_id')}"
        current_best = best_map.get(key)
        if not current_best:
            best_map[key] = attempt
            continue
        current_pct = float(current_best.get("percentage") or 0)
        new_pct = float(attempt.get("percentage") or 0)
        if new_pct > current_pct:
            best_map[key] = attempt
        elif new_pct == current_pct:
            if int(attempt.get("attempt_number") or 999) < int(current_best.get("attempt_number") or 999):
                best_map[key] = attempt
    return list(best_map.values())


def has_certificate(staff_id: str, course_id: str) -> bool:
    return any(
        item.get("staff_id") == staff_id
        and item.get("course_id") == course_id
        and item.get("status") == "issued"
        for item in read_certificates()
    )


def get_badge_name(staff_id: str, course_id: str) -> str | None:
    badge = next(
        (
            item for item in read_badges()
            if item.get("staff_id") == staff_id
            and item.get("course_id") == course_id
            and item.get("status") == "issued"
        ),
        None,
    )
    return badge.get("badge_name") if badge else None


def sort_leaderboard_rows(rows: list[dict]) -> list[dict]:
    def sort_key(row: dict):
        result_priority = 0 if row.get("result") == "pass" else 1
        return (
            -float(row.get("percentage") or 0),
            result_priority,
            row.get("submitted_at") or "",
            int(row.get("attempt_number") or 999),
        )

    rows.sort(key=sort_key)
    return [{**row, "rank": i + 1} for i, row in enumerate(rows)]


def build_leaderboard_rows(
    course_id: str | None = None,
    store_code: str | None = None,
    role_key: str | None = None,
    department: str | None = None,
) -> list[dict]:
    attempts = get_best_attempts(course_id)
    users = read_users()
    user_map = {u.get("id"): u for u in users}

    rows = []
    for attempt in attempts:
        if store_code and str(attempt.get("store_code")) != str(store_code):
            continue
        staff = user_map.get(attempt.get("staff_id"))
        if role_key and staff and staff.get("role_key") != role_key:
            continue
        if department and staff and staff.get("department") != department:
            continue
        rows.append(
            {
                "course_id": attempt.get("course_id"),
                "course_title": attempt.get("course_title"),
                "staff_id": attempt.get("staff_id"),
                "employee_code": attempt.get("employee_code"),
                "staff_name": attempt.get("staff_name"),
                "store_code": attempt.get("store_code"),
                "store_name": attempt.get("store_name"),
                "manager_id": attempt.get("manager_id"),
                "manager_name": attempt.get("manager_name"),
                "department": staff.get("department") if staff else None,
                "designation": staff.get("designation") if staff else None,
                "role_key": staff.get("role_key") if staff else None,
                "skill_level": staff.get("skill_level") if staff else None,
                "percentage": float(attempt.get("percentage") or 0),
                "result": attempt.get("result"),
                "attempt_number": attempt.get("attempt_number"),
                "submitted_at": attempt.get("submitted_at"),
                "certificate_issued": has_certificate(
                    attempt.get("staff_id"), attempt.get("course_id")
                ),
                "badge_name": get_badge_name(
                    attempt.get("staff_id"), attempt.get("course_id")
                ),
            }
        )
    return sort_leaderboard_rows(rows)


# ── Staff ─────────────────────────────────────────────────────────────────────

def get_staff_course_leaderboard(staff: dict, course_id: str | None = None) -> dict:
    rows = build_leaderboard_rows(course_id=course_id, store_code=staff.get("store_code"))
    my_rows = [
        item for item in rows
        if item.get("staff_id") == staff.get("id")
        or str(item.get("employee_code")) == str(staff.get("employee_code"))
    ]
    return {
        "scope": "staff_store",
        "store_code": staff.get("store_code"),
        "course_id": course_id,
        "count": len(rows),
        "my_rankings": my_rows,
        "leaderboard": rows,
    }


def get_staff_my_ranking(staff: dict, course_id: str | None = None) -> dict:
    rows = build_leaderboard_rows(course_id=course_id, store_code=staff.get("store_code"))
    my_rows = [
        row for row in rows
        if row.get("staff_id") == staff.get("id")
        or str(row.get("employee_code")) == str(staff.get("employee_code"))
    ]
    return {
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "course_id": course_id,
        "rankings": my_rows,
    }


def get_staff_performance_summary(staff: dict) -> dict:
    sid = staff.get("id")
    emp = str(staff.get("employee_code") or "")

    def matches(item: dict) -> bool:
        return item.get("staff_id") == sid or str(item.get("employee_code") or "") == emp

    attempts = [item for item in read_attempts() if matches(item)]
    progress = [item for item in read_progress() if matches(item)]
    certificates = [item for item in read_certificates() if matches(item)]
    badges = [item for item in read_badges() if matches(item)]

    best_attempts: dict[str, dict] = {}
    for attempt in attempts:
        cid = attempt.get("course_id")
        current = best_attempts.get(cid)
        if not current or float(attempt.get("percentage") or 0) > float(current.get("percentage") or 0):
            best_attempts[cid] = attempt
    best_values = list(best_attempts.values())

    return {
        "staff": {
            "id": sid,
            "employee_code": staff.get("employee_code"),
            "full_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
            "role_key": staff.get("role_key"),
        },
        "summary": {
            "courses_started": len(progress),
            "courses_completed": sum(1 for p in progress if p.get("status") == "completed"),
            "attempts_total": len(attempts),
            "courses_passed": sum(1 for a in best_values if a.get("result") == "pass"),
            "courses_failed": sum(1 for a in best_values if a.get("result") == "fail"),
            "certificates_earned": len(certificates),
            "badges_earned": len(badges),
            "average_best_score": round(
                sum(float(a.get("percentage") or 0) for a in best_values) / len(best_values), 2
            ) if best_values else 0,
        },
        "best_attempts": best_values,
        "certificates": certificates,
        "badges": badges,
    }


# ── Pass/Fail ─────────────────────────────────────────────────────────────────

def get_pass_fail_rate(
    course_id: str | None = None,
    store_code: str | None = None,
    role_key: str | None = None,
    department: str | None = None,
) -> dict:
    rows = build_leaderboard_rows(
        course_id=course_id, store_code=store_code,
        role_key=role_key, department=department,
    )
    total = len(rows)
    pass_count = sum(1 for r in rows if r.get("result") == "pass")
    fail_count = total - pass_count
    return {
        "course_id": course_id,
        "store_code": store_code,
        "role_key": role_key,
        "department": department,
        "total_attempted_staff": total,
        "pass_count": pass_count,
        "fail_count": fail_count,
        "pass_rate": round((pass_count / total) * 100, 2) if total else 0,
        "fail_rate": round((fail_count / total) * 100, 2) if total else 0,
    }


# ── Manager ───────────────────────────────────────────────────────────────────

def get_manager_course_leaderboard(manager: dict, course_id: str | None = None) -> dict:
    rows = build_leaderboard_rows(course_id=course_id, store_code=manager.get("store_code"))
    return {
        "scope": "manager_store",
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "course_id": course_id,
        "count": len(rows),
        "leaderboard": rows,
    }


def get_manager_pass_fail_rate(manager: dict, course_id: str | None = None) -> dict:
    return get_pass_fail_rate(course_id=course_id, store_code=manager.get("store_code"))


def get_manager_ranking_summary(manager: dict) -> dict:
    rows = build_leaderboard_rows(store_code=manager.get("store_code"))
    course_map: dict[str, list] = defaultdict(list)
    for row in rows:
        course_map[row.get("course_id")].append(row)

    course_summary = []
    for cid, records in course_map.items():
        total = len(records)
        pass_count = sum(1 for r in records if r.get("result") == "pass")
        course_summary.append(
            {
                "course_id": cid,
                "course_title": records[0].get("course_title") if records else None,
                "attempted_staff": total,
                "pass_count": pass_count,
                "fail_count": total - pass_count,
                "pass_rate": round((pass_count / total) * 100, 2) if total else 0,
                "top_performer": records[0] if records else None,
            }
        )
    return {"store_code": manager.get("store_code"), "courses": course_summary}


def get_course_analytics(course_id: str, store_code: str | None = None) -> dict:
    course = get_course_by_id(course_id)

    def sc_filter(item: dict) -> bool:
        return not store_code or str(item.get("store_code")) == str(store_code)

    progress = [p for p in read_progress() if p.get("course_id") == course_id and sc_filter(p)]
    attempts = [a for a in read_attempts() if a.get("course_id") == course_id and sc_filter(a)]
    certificates = [c for c in read_certificates() if c.get("course_id") == course_id and sc_filter(c)]
    badges = [b for b in read_badges() if b.get("course_id") == course_id and sc_filter(b)]
    leaderboard = build_leaderboard_rows(course_id=course_id, store_code=store_code)
    pass_fail = get_pass_fail_rate(course_id=course_id, store_code=store_code)

    avg_score = (
        round(sum(float(r.get("percentage") or 0) for r in leaderboard) / len(leaderboard), 2)
        if leaderboard else 0
    )

    return {
        "course": course,
        "store_code": store_code,
        "summary": {
            "started_count": len(progress),
            "content_completed_count": sum(
                1 for p in progress if p.get("status") in {"content_completed", "completed", "assessment_failed"}
            ),
            "completed_count": sum(1 for p in progress if p.get("status") == "completed"),
            "attempt_count": len(attempts),
            "certificate_count": len(certificates),
            "badge_count": len(badges),
            "average_score": avg_score,
            **pass_fail,
        },
        "leaderboard": leaderboard,
        "progress": progress,
        "attempts": attempts,
        "certificates": certificates,
        "badges": badges,
    }


# ── Admin ─────────────────────────────────────────────────────────────────────

def get_admin_course_leaderboard(
    course_id: str | None = None,
    store_code: str | None = None,
    role_key: str | None = None,
    department: str | None = None,
) -> dict:
    rows = build_leaderboard_rows(
        course_id=course_id, store_code=store_code,
        role_key=role_key, department=department,
    )
    return {
        "scope": "admin_all",
        "course_id": course_id,
        "store_code": store_code,
        "role_key": role_key,
        "department": department,
        "count": len(rows),
        "leaderboard": rows,
    }


def get_admin_ranking_summary() -> dict:
    rows = build_leaderboard_rows()
    course_map: dict[str, list] = defaultdict(list)
    store_map: dict[str, list] = defaultdict(list)
    for row in rows:
        course_map[row.get("course_id")].append(row)
        store_map[row.get("store_code")].append(row)

    courses = []
    for cid, records in course_map.items():
        total = len(records)
        pass_count = sum(1 for r in records if r.get("result") == "pass")
        courses.append(
            {
                "course_id": cid,
                "course_title": records[0].get("course_title") if records else None,
                "attempted_staff": total,
                "pass_count": pass_count,
                "fail_count": total - pass_count,
                "pass_rate": round((pass_count / total) * 100, 2) if total else 0,
                "top_performer": records[0] if records else None,
            }
        )

    stores = []
    for sc, records in store_map.items():
        total = len(records)
        pass_count = sum(1 for r in records if r.get("result") == "pass")
        stores.append(
            {
                "store_code": sc,
                "store_name": records[0].get("store_name") if records else None,
                "attempted_staff": total,
                "pass_count": pass_count,
                "fail_count": total - pass_count,
                "pass_rate": round((pass_count / total) * 100, 2) if total else 0,
                "top_performer": records[0] if records else None,
            }
        )

    return {"total_ranked_records": len(rows), "courses": courses, "stores": stores}


def get_admin_store_wise_performance(course_id: str | None = None) -> dict:
    rows = build_leaderboard_rows(course_id=course_id)
    store_map: dict[str, list] = defaultdict(list)
    for row in rows:
        store_map[row.get("store_code")].append(row)

    stores = []
    for sc, records in store_map.items():
        total = len(records)
        pass_count = sum(1 for r in records if r.get("result") == "pass")
        avg_score = round(sum(float(r.get("percentage") or 0) for r in records) / total, 2) if total else 0
        stores.append(
            {
                "store_code": sc,
                "store_name": records[0].get("store_name") if records else None,
                "attempted_staff": total,
                "pass_count": pass_count,
                "fail_count": total - pass_count,
                "pass_rate": round((pass_count / total) * 100, 2) if total else 0,
                "average_score": avg_score,
                "top_performer": records[0] if records else None,
            }
        )
    stores.sort(key=lambda s: s.get("average_score") or 0, reverse=True)
    return {"course_id": course_id, "stores": stores}


def get_admin_role_wise_performance(course_id: str | None = None) -> dict:
    rows = build_leaderboard_rows(course_id=course_id)
    role_map: dict[str, list] = defaultdict(list)
    for row in rows:
        role_map[row.get("role_key") or "unknown"].append(row)

    roles = []
    for rk, records in role_map.items():
        total = len(records)
        pass_count = sum(1 for r in records if r.get("result") == "pass")
        avg_score = round(sum(float(r.get("percentage") or 0) for r in records) / total, 2) if total else 0
        roles.append(
            {
                "role_key": rk,
                "attempted_staff": total,
                "pass_count": pass_count,
                "fail_count": total - pass_count,
                "pass_rate": round((pass_count / total) * 100, 2) if total else 0,
                "average_score": avg_score,
                "top_performer": records[0] if records else None,
            }
        )
    roles.sort(key=lambda r: r.get("average_score") or 0, reverse=True)
    return {"course_id": course_id, "roles": roles}
