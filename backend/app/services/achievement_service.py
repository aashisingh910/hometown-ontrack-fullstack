from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def read_users() -> list[dict]:
    return read_json("users.json")


def read_certificates() -> list[dict]:
    return read_json("course_certificates.json")


def save_certificates(data: list[dict]) -> None:
    write_json("course_certificates.json", data)


def read_badges() -> list[dict]:
    return read_json("course_badges.json")


def save_badges(data: list[dict]) -> None:
    write_json("course_badges.json", data)


def read_attempts() -> list[dict]:
    return read_json("course_attempts.json")


def read_progress() -> list[dict]:
    return read_json("course_progress.json")


def read_leaderboard() -> list[dict]:
    return read_json("course_leaderboard.json")


def read_goals() -> list[dict]:
    return read_json("achievement_goals.json")


def save_goals(data: list[dict]) -> None:
    write_json("achievement_goals.json", data)


def read_audit_logs() -> list[dict]:
    return read_json("achievement_audit_logs.json")


def save_audit_logs(data: list[dict]) -> None:
    write_json("achievement_audit_logs.json", data)


# ── Helpers ───────────────────────────────────────────────────────────────────

def get_staff_by_id(staff_id: str) -> dict:
    staff = next(
        (u for u in read_users() if u.get("id") == staff_id and u.get("role") == "STAFF"),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    return staff


def ensure_manager_staff_access(manager: dict, staff: dict) -> None:
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")


def calculate_grade(percentage: float) -> str:
    p = float(percentage or 0)
    if p >= 90:
        return "A+"
    if p >= 80:
        return "A"
    if p >= 70:
        return "B"
    if p >= 60:
        return "C"
    return "D"


def calculate_progress(current_value: float, target_value: float) -> float:
    if not target_value:
        return 0.0
    return round(min((float(current_value or 0) / float(target_value)) * 100, 100), 2)


def log_achievement_action(
    actor: dict | None,
    action_type: str,
    entity_type: str,
    entity_id: str,
    details: dict | None = None,
) -> dict:
    logs = read_audit_logs()
    record = {
        "id": f"achievement-audit-{entity_type}-{entity_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}",
        "action_type": action_type,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "actor_id": actor.get("id") if actor else None,
        "actor_name": actor.get("full_name") if actor else None,
        "actor_role": actor.get("role") if actor else None,
        "details": details or {},
        "created_at": now_iso(),
    }
    logs.append(record)
    save_audit_logs(logs)
    return record


# ── Staff data fetchers ───────────────────────────────────────────────────────

def _matches_staff(item: dict, staff: dict) -> bool:
    return (
        item.get("staff_id") == staff.get("id")
        or str(item.get("employee_code") or "") == str(staff.get("employee_code") or "")
    )


def get_staff_certificates(staff: dict) -> list[dict]:
    records = [upgrade_certificate_record(c) for c in read_certificates() if _matches_staff(c, staff)]
    records.sort(key=lambda c: c.get("issued_date") or "", reverse=True)
    return records


def get_staff_badges(staff: dict) -> list[dict]:
    records = [b for b in read_badges() if _matches_staff(b, staff)]
    records.sort(key=lambda b: b.get("issued_date") or "", reverse=True)
    return records


def get_staff_goals(staff: dict) -> list[dict]:
    records = [g for g in read_goals() if _matches_staff(g, staff)]
    return sync_goal_progress(staff, records)


def get_staff_attempts(staff: dict) -> list[dict]:
    records = [a for a in read_attempts() if _matches_staff(a, staff)]
    records.sort(key=lambda a: a.get("submitted_at") or "", reverse=True)
    return records


def get_staff_progress(staff: dict) -> list[dict]:
    records = [p for p in read_progress() if _matches_staff(p, staff)]
    records.sort(key=lambda p: p.get("updated_at") or "", reverse=True)
    return records


def get_staff_leaderboard_records(staff: dict) -> list[dict]:
    records = [r for r in read_leaderboard() if _matches_staff(r, staff)]
    records.sort(key=lambda r: float(r.get("percentage") or 0), reverse=True)
    return records


# ── Certificate upgrade ───────────────────────────────────────────────────────

def upgrade_certificate_record(cert: dict) -> dict:
    pct = float(cert.get("percentage") or 0)
    emp = cert.get("employee_code") or ""
    cid = cert.get("course_id") or ""
    cert_num = cert.get("certificate_number") or f"CERT-{emp}-{cid}".upper()
    return {
        **cert,
        "certificate_number": cert_num,
        "grade": cert.get("grade") or calculate_grade(pct),
        "logo_url": cert.get("logo_url"),
        "qr_verification_code": cert.get("qr_verification_code") or f"VERIFY-{cert_num}",
        "certificate_template": cert.get("certificate_template") or "premium_gold",
        "signature_1": cert.get("signature_1") or "Learning Head",
        "signature_2": cert.get("signature_2") or "Store Manager",
    }


def upgrade_existing_certificates() -> dict:
    certificates = [upgrade_certificate_record(c) for c in read_certificates()]
    save_certificates(certificates)
    return {"upgraded_count": len(certificates), "certificates": certificates}


# ── Goal sync ─────────────────────────────────────────────────────────────────

def sync_goal_progress(staff: dict, goals: list[dict]) -> list[dict]:
    attempts = get_staff_attempts(staff)
    certificates = get_staff_certificates(staff)
    badges = get_staff_badges(staff)
    progress = get_staff_progress(staff)
    leaderboard = get_staff_leaderboard_records(staff)

    completed_courses = sum(1 for p in progress if p.get("status") == "completed")
    certificate_count = len(certificates)
    badge_count = len(badges)
    best_score = max((float(a.get("percentage") or 0) for a in attempts), default=0.0)
    best_rank = min((int(r.get("rank") or 999) for r in leaderboard), default=999)

    all_goals = read_goals()
    updated_goals = []
    changed = False

    for goal in goals:
        gtype = goal.get("goal_type")
        if gtype == "course_completion":
            current_value = float(completed_courses)
        elif gtype == "certificate_earning":
            current_value = float(certificate_count)
        elif gtype == "badge_earning":
            current_value = float(badge_count)
        elif gtype == "score_improvement":
            current_value = best_score
        elif gtype == "leaderboard_rank":
            target_rank = float(goal.get("target_value") or 1)
            current_value = 1.0 if best_rank <= target_rank else 0.0
        else:
            current_value = float(goal.get("current_value") or 0)

        target_value = float(goal.get("target_value") or 1)
        pct = calculate_progress(current_value, target_value)
        status = "completed" if pct >= 100 else goal.get("status", "active")

        new_goal = {
            **goal,
            "current_value": current_value,
            "progress_percentage": pct,
            "status": status,
            "updated_at": now_iso(),
        }
        updated_goals.append(new_goal)

        for i, existing in enumerate(all_goals):
            if existing.get("id") == goal.get("id"):
                all_goals[i] = new_goal
                changed = True
                break

    if changed:
        save_goals(all_goals)

    return updated_goals


# ── Staff summary/achievements ────────────────────────────────────────────────

def get_staff_achievement_summary(staff: dict) -> dict:
    certificates = get_staff_certificates(staff)
    badges = get_staff_badges(staff)
    attempts = get_staff_attempts(staff)
    progress = get_staff_progress(staff)
    leaderboard = get_staff_leaderboard_records(staff)
    goals = get_staff_goals(staff)

    best_score = max((float(a.get("percentage") or 0) for a in attempts), default=0.0)
    avg_score = (
        round(sum(float(a.get("percentage") or 0) for a in attempts) / len(attempts), 2)
        if attempts else 0.0
    )
    active_goals = [g for g in goals if g.get("status") == "active"]
    completed_goals = [g for g in goals if g.get("status") == "completed"]

    return {
        "staff": {
            "id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "full_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
            "role_key": staff.get("role_key"),
            "department": staff.get("department"),
            "skill_level": staff.get("skill_level"),
        },
        "summary": {
            "courses_started": len(progress),
            "courses_completed": sum(1 for p in progress if p.get("status") == "completed"),
            "attempts_total": len(attempts),
            "passed_attempts": sum(1 for a in attempts if a.get("result") == "pass"),
            "failed_attempts": sum(1 for a in attempts if a.get("result") == "fail"),
            "certificates_earned": len(certificates),
            "badges_earned": len(badges),
            "best_score": best_score,
            "average_score": avg_score,
            "active_goals": len(active_goals),
            "completed_goals": len(completed_goals),
            "top_rank_count": sum(1 for r in leaderboard if int(r.get("rank") or 999) == 1),
        },
        "latest_certificate": certificates[0] if certificates else None,
        "latest_badge": badges[0] if badges else None,
        "best_leaderboard_record": leaderboard[0] if leaderboard else None,
    }


def get_staff_achievements(staff: dict) -> dict:
    return {
        "summary": get_staff_achievement_summary(staff),
        "badges": get_staff_badges(staff),
        "certificates": get_staff_certificates(staff),
        "goals": get_staff_goals(staff),
        "attempts": get_staff_attempts(staff),
        "progress": get_staff_progress(staff),
        "leaderboard": get_staff_leaderboard_records(staff),
    }


# ── Goal CRUD ─────────────────────────────────────────────────────────────────

def create_staff_goal(staff: dict, payload: dict) -> dict:
    goals = read_goals()
    goal = {
        "id": f"goal-{staff.get('employee_code')}-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}",
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "goal_type": payload.get("goal_type") or "course_completion",
        "title": payload.get("title"),
        "description": payload.get("description"),
        "target_value": float(payload.get("target_value") or 1),
        "current_value": 0.0,
        "progress_percentage": 0.0,
        "target_date": payload.get("target_date"),
        "status": "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    goals.append(goal)
    save_goals(goals)
    log_achievement_action(staff, "goal_created", "goal", goal["id"], goal)
    return goal


def update_staff_goal(staff: dict, goal_id: str, payload: dict) -> dict:
    goals = read_goals()
    index = next((i for i, g in enumerate(goals) if g.get("id") == goal_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Goal not found")
    if goals[index].get("staff_id") != staff.get("id"):
        raise HTTPException(status_code=403, detail="This goal does not belong to you.")

    current_value = float(payload.get("current_value", goals[index].get("current_value") or 0))
    target_value = float(payload.get("target_value", goals[index].get("target_value") or 1))
    pct = calculate_progress(current_value, target_value)
    status = payload.get("status", goals[index].get("status"))
    if pct >= 100 and status == "active":
        status = "completed"

    goals[index] = {
        **goals[index],
        **payload,
        "current_value": current_value,
        "target_value": target_value,
        "progress_percentage": pct,
        "status": status,
        "updated_at": now_iso(),
    }
    save_goals(goals)
    log_achievement_action(staff, "goal_updated", "goal", goal_id, goals[index])
    return goals[index]


# ── Aggregation helper ────────────────────────────────────────────────────────

def aggregate_achievement_summaries(summaries: list[dict], meta: dict) -> dict:
    rows = [s.get("summary", {}) for s in summaries]
    return {
        **meta,
        "employee_count": len(summaries),
        "totals": {
            "courses_started": sum(int(r.get("courses_started") or 0) for r in rows),
            "courses_completed": sum(int(r.get("courses_completed") or 0) for r in rows),
            "attempts_total": sum(int(r.get("attempts_total") or 0) for r in rows),
            "passed_attempts": sum(int(r.get("passed_attempts") or 0) for r in rows),
            "failed_attempts": sum(int(r.get("failed_attempts") or 0) for r in rows),
            "certificates_earned": sum(int(r.get("certificates_earned") or 0) for r in rows),
            "badges_earned": sum(int(r.get("badges_earned") or 0) for r in rows),
            "active_goals": sum(int(r.get("active_goals") or 0) for r in rows),
            "completed_goals": sum(int(r.get("completed_goals") or 0) for r in rows),
        },
        "average_score": round(
            sum(float(r.get("average_score") or 0) for r in rows) / len(rows), 2
        ) if rows else 0.0,
    }


# ── Manager ───────────────────────────────────────────────────────────────────

def _get_team_staff(manager: dict) -> list[dict]:
    return [
        u for u in read_users()
        if u.get("role") == "STAFF"
        and str(u.get("store_code")) == str(manager.get("store_code"))
    ]


def get_manager_team_achievements(manager: dict) -> dict:
    team = _get_team_staff(manager)
    rows = [get_staff_achievement_summary(s) for s in team]
    return {
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "team_count": len(team),
        "achievements": rows,
    }


def get_manager_team_badges(manager: dict) -> dict:
    records = [b for b in read_badges() if str(b.get("store_code")) == str(manager.get("store_code"))]
    return {"store_code": manager.get("store_code"), "count": len(records), "badges": records}


def get_manager_team_certificates(manager: dict) -> dict:
    records = [
        upgrade_certificate_record(c) for c in read_certificates()
        if str(c.get("store_code")) == str(manager.get("store_code"))
    ]
    return {"store_code": manager.get("store_code"), "count": len(records), "certificates": records}


def get_manager_team_goals(manager: dict) -> dict:
    records = [g for g in read_goals() if str(g.get("store_code")) == str(manager.get("store_code"))]
    return {"store_code": manager.get("store_code"), "count": len(records), "goals": records}


def get_manager_team_summary(manager: dict) -> dict:
    team = _get_team_staff(manager)
    summaries = [get_staff_achievement_summary(s) for s in team]
    return aggregate_achievement_summaries(
        summaries,
        {"scope": "manager_store", "store_code": manager.get("store_code"), "store_name": manager.get("store_name")},
    )


def get_manager_employee_achievements(manager: dict, staff_id: str) -> dict:
    staff = get_staff_by_id(staff_id)
    ensure_manager_staff_access(manager, staff)
    return get_staff_achievements(staff)


# ── Admin ─────────────────────────────────────────────────────────────────────

def get_admin_all_achievements() -> dict:
    staff_users = [u for u in read_users() if u.get("role") == "STAFF"]
    rows = [get_staff_achievement_summary(s) for s in staff_users]
    return {"count": len(rows), "achievements": rows}


def get_admin_badges() -> dict:
    records = read_badges()
    return {"count": len(records), "badges": records}


def get_admin_certificates() -> dict:
    records = [upgrade_certificate_record(c) for c in read_certificates()]
    return {"count": len(records), "certificates": records}


def get_admin_goals() -> dict:
    records = read_goals()
    return {"count": len(records), "goals": records}


def get_admin_summary() -> dict:
    staff_users = [u for u in read_users() if u.get("role") == "STAFF"]
    summaries = [get_staff_achievement_summary(s) for s in staff_users]
    return aggregate_achievement_summaries(summaries, {"scope": "admin_all"})


def get_admin_store_summary() -> dict:
    staff_users = [u for u in read_users() if u.get("role") == "STAFF"]
    store_map: dict[str, list] = defaultdict(list)
    for s in staff_users:
        store_map[str(s.get("store_code"))].append(get_staff_achievement_summary(s))

    rows = []
    for sc, summaries in store_map.items():
        store_name = summaries[0]["staff"].get("store_name") if summaries else None
        rows.append(aggregate_achievement_summaries(summaries, {"store_code": sc, "store_name": store_name}))
    return {"stores": rows}


def get_admin_role_summary() -> dict:
    staff_users = [u for u in read_users() if u.get("role") == "STAFF"]
    role_map: dict[str, list] = defaultdict(list)
    for s in staff_users:
        role_map[str(s.get("role_key") or "unknown")].append(get_staff_achievement_summary(s))

    rows = []
    for rk, summaries in role_map.items():
        rows.append(aggregate_achievement_summaries(summaries, {"role_key": rk}))
    return {"roles": rows}


def get_admin_employee_achievements(staff_id: str) -> dict:
    staff = get_staff_by_id(staff_id)
    return get_staff_achievements(staff)
