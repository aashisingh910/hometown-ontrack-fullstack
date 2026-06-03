from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def current_period_key() -> str:
    today = date.today()
    return f"{today.year}-{today.month:02d}"


def make_timestamp_id() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def make_slug(value: str) -> str:
    return (
        str(value)
        .lower()
        .replace("&", "and")
        .replace("/", "-")
        .replace("_", "-")
        .replace(" ", "-")
    )


def read_users() -> list[dict]:
    return read_json("users.json")


def read_skill_templates() -> list[dict]:
    return read_json("skill_matrix_templates.json")


def save_skill_templates(data: list[dict]):
    write_json("skill_matrix_templates.json", data)


def read_employee_skill_matrix() -> list[dict]:
    return read_json("employee_skill_matrix.json")


def save_employee_skill_matrix(data: list[dict]):
    write_json("employee_skill_matrix.json", data)


def read_skill_history() -> list[dict]:
    return read_json("employee_skill_history.json")


def save_skill_history(data: list[dict]):
    write_json("employee_skill_history.json", data)


def read_manager_ratings() -> list[dict]:
    return read_json("manager_skill_ratings.json")


def save_manager_ratings(data: list[dict]):
    write_json("manager_skill_ratings.json", data)


def read_coaching_plans() -> list[dict]:
    return read_json("coaching_plans.json")


def save_coaching_plans(data: list[dict]):
    write_json("coaching_plans.json", data)


def read_coaching_sessions() -> list[dict]:
    return read_json("coaching_sessions.json")


def save_coaching_sessions(data: list[dict]):
    write_json("coaching_sessions.json", data)


def read_audit_logs() -> list[dict]:
    return read_json("skill_audit_logs.json")


def save_audit_logs(data: list[dict]):
    write_json("skill_audit_logs.json", data)


def read_course_attempts() -> list[dict]:
    return read_json("course_attempts.json")


def read_assignment_instances() -> list[dict]:
    return read_json("assignment_instances.json")


def read_checklist_assignments() -> list[dict]:
    return read_json("checklist_assignments.json")


def read_employee_targets() -> list[dict]:
    return read_json("employee_targets.json")


def read_attendance_sessions() -> list[dict]:
    return read_json("attendance_sessions.json")


def get_staff_by_id(staff_id: str) -> dict:
    staff = next(
        (u for u in read_users() if u.get("id") == staff_id and u.get("role") in ("STAFF", "staff")),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    return staff


def ensure_manager_staff_access(manager: dict, staff: dict):
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")


def log_skill_action(actor: dict | None, action_type: str, entity_type: str, entity_id: str, details: dict | None = None):
    logs = read_audit_logs()
    record = {
        "id": f"skill-audit-{entity_type}-{entity_id}-{make_timestamp_id()}",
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


def calculate_skill_level(score: float) -> str:
    score = float(score or 0)
    if score < 40:
        return "critical"
    if score < 60:
        return "needs_improvement"
    if score < 75:
        return "developing"
    if score < 90:
        return "good"
    return "excellent"


def get_recommendation_for_skill(skill_name: str, score: float) -> str:
    level = calculate_skill_level(score)
    if level == "critical":
        return f"Urgent coaching required for {skill_name}."
    if level == "needs_improvement":
        return f"Create coaching plan and assign improvement task for {skill_name}."
    if level == "developing":
        return f"Recommend course and role-based assignment for {skill_name}."
    if level == "good":
        return f"Maintain current level in {skill_name}."
    return f"Excellent skill in {skill_name}. Employee can mentor others."


# ── Template CRUD ──────────────────────────────────────────────────────────────

def create_skill_template(admin: dict, payload: dict) -> dict:
    templates = read_skill_templates()
    template = {
        "id": f"skill-template-{make_slug(payload.get('role_key', ''))}-{make_timestamp_id()}",
        "role_key": payload.get("role_key"),
        "department": payload.get("department"),
        "template_name": payload.get("template_name"),
        "description": payload.get("description"),
        "skills": payload.get("skills") or [],
        "status": payload.get("status") or "active",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    templates.append(template)
    save_skill_templates(templates)
    log_skill_action(admin, "skill_template_created", "skill_template", template["id"], template)
    return template


def update_skill_template(template_id: str, payload: dict, actor: dict | None = None) -> dict:
    templates = read_skill_templates()
    index = next((i for i, item in enumerate(templates) if item.get("id") == template_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Skill template not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    templates[index] = {**templates[index], **clean, "updated_at": now_iso()}
    save_skill_templates(templates)
    log_skill_action(actor, "skill_template_updated", "skill_template", template_id, clean)
    return templates[index]


def delete_skill_template(template_id: str, actor: dict | None = None) -> dict:
    return update_skill_template(template_id, {"status": "inactive"}, actor)


def list_skill_templates() -> dict:
    templates = sorted(read_skill_templates(), key=lambda x: x.get("created_at") or "", reverse=True)
    return {"count": len(templates), "templates": templates}


def get_skill_template(template_id: str) -> dict:
    template = next((x for x in read_skill_templates() if x.get("id") == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Skill template not found")
    return template


def find_template_for_staff(staff: dict) -> dict | None:
    active = [t for t in read_skill_templates() if t.get("status") == "active"]
    exact = next(
        (t for t in active if t.get("role_key") == staff.get("role_key") and t.get("department") == staff.get("department")),
        None,
    )
    if exact:
        return exact
    return next((t for t in active if t.get("role_key") == staff.get("role_key")), None)


# ── Score calculators ──────────────────────────────────────────────────────────

def safe_average(values: list) -> float | None:
    cleaned = [float(v) for v in values if v is not None]
    return round(sum(cleaned) / len(cleaned), 2) if cleaned else None


def get_course_score(staff: dict, skill_key: str, period_key: str) -> float | None:
    attempts = [
        a for a in read_course_attempts()
        if (a.get("staff_id") == staff.get("id") or str(a.get("employee_code")) == str(staff.get("employee_code")))
        and str(a.get("submitted_at") or "").startswith(period_key)
    ]
    return safe_average([float(a.get("percentage") or 0) for a in attempts]) if attempts else None


def get_assignment_score(staff: dict, skill_key: str, period_key: str) -> float | None:
    items = [
        a for a in read_assignment_instances()
        if (a.get("staff_id") == staff.get("id") or str(a.get("employee_code")) == str(staff.get("employee_code")))
        and str(a.get("assigned_date") or "").startswith(period_key)
        and a.get("marks_awarded") is not None
    ]
    if not items:
        return None
    max_m = 10
    pcts = [float(a.get("marks_awarded") or 0) / max_m * 100 for a in items]
    return safe_average(pcts)


def get_target_performance_score(staff: dict, period_key: str) -> float | None:
    target = next(
        (t for t in read_employee_targets()
         if t.get("period_key") == period_key
         and (t.get("staff_id") == staff.get("id") or str(t.get("employee_code")) == str(staff.get("employee_code")))),
        None,
    )
    return min(float(target.get("achievement_percentage") or 0), 100) if target else None


def get_checklist_score(staff: dict, period_key: str) -> float | None:
    rows = [
        c for c in read_checklist_assignments()
        if (c.get("staff_id") == staff.get("id") or str(c.get("employee_code")) == str(staff.get("employee_code")))
        and str(c.get("assigned_date") or "").startswith(period_key)
    ]
    return safe_average([float(r.get("completion_percentage") or 0) for r in rows]) if rows else None


def get_attendance_score(staff: dict, period_key: str) -> float | None:
    sessions = [
        s for s in read_attendance_sessions()
        if (s.get("staff_id") == staff.get("id") or str(s.get("employee_code")) == str(staff.get("employee_code")))
        and str(s.get("attendance_date") or s.get("checkin_time") or "").startswith(period_key)
    ]
    if not sessions:
        return None
    completed = [s for s in sessions if s.get("checkin_time") and s.get("checkout_time")]
    return round(len(completed) / len(sessions) * 100, 2)


def get_manager_rating_score(staff: dict, skill_key: str, period_key: str) -> float | None:
    rating = next(
        (r for r in read_manager_ratings()
         if r.get("period_key") == period_key
         and (r.get("staff_id") == staff.get("id") or str(r.get("employee_code")) == str(staff.get("employee_code")))
         and r.get("skill_key") == skill_key),
        None,
    )
    return float(rating.get("score") or 0) if rating else None


def calculate_one_skill_score(staff: dict, skill: dict, period_key: str) -> dict:
    skill_key = skill.get("skill_key")
    source_weights = skill.get("source_weights") or {}
    source_scores = {
        "course_score": get_course_score(staff, skill_key, period_key),
        "assignment_score": get_assignment_score(staff, skill_key, period_key),
        "target_performance": get_target_performance_score(staff, period_key),
        "attendance_score": get_attendance_score(staff, period_key),
        "checklist_score": get_checklist_score(staff, period_key),
        "manager_rating": get_manager_rating_score(staff, skill_key, period_key),
    }
    weighted_total = 0.0
    used_weight = 0.0
    for source_key, weight in source_weights.items():
        score = source_scores.get(source_key)
        if score is None:
            continue
        weighted_total += float(score) * float(weight)
        used_weight += float(weight)
    if used_weight == 0:
        fallback = [s for s in source_scores.values() if s is not None]
        final_score = safe_average(fallback) or 0.0
    else:
        final_score = round(weighted_total / used_weight, 2)
    level = calculate_skill_level(final_score)
    return {
        "skill_key": skill_key,
        "skill_name": skill.get("skill_name"),
        "description": skill.get("description"),
        "weight": float(skill.get("weight") or 0),
        "score": final_score,
        "level": level,
        "source_breakdown": source_scores,
        "recommendation": get_recommendation_for_skill(skill.get("skill_name", skill_key), final_score),
    }


def calculate_employee_skill_matrix(staff: dict, period_key: str) -> dict:
    template = find_template_for_staff(staff)
    if not template:
        return {
            "staff_id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "staff_name": staff.get("full_name"),
            "period_key": period_key,
            "error": "No active skill template found for employee role.",
        }
    skills = [calculate_one_skill_score(staff, sk, period_key) for sk in (template.get("skills") or [])]
    weight_sum = sum(float(s.get("weight") or 0) for s in skills)
    if weight_sum:
        overall_score = round(sum(float(s.get("score") or 0) * float(s.get("weight") or 0) for s in skills) / weight_sum, 2)
    else:
        overall_score = safe_average([s.get("score") for s in skills]) or 0.0
    overall_level = calculate_skill_level(overall_score)
    weak_skills = [s.get("skill_key") for s in skills if float(s.get("score") or 0) < 60]
    strong_skills = [s.get("skill_key") for s in skills if float(s.get("score") or 0) >= 75]
    return {
        "id": f"skill-matrix-{staff.get('id')}-{period_key}",
        "period_key": period_key,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "role_key": staff.get("role_key"),
        "department": staff.get("department"),
        "skill_level": staff.get("skill_level"),
        "template_id": template.get("id"),
        "template_name": template.get("template_name"),
        "skills": skills,
        "overall_score": overall_score,
        "overall_level": overall_level,
        "strong_skills": strong_skills,
        "weak_skills": weak_skills,
        "recommended_courses": [],
        "recommended_assignments": [],
        "recommended_coaching": [
            {
                "skill_key": s.get("skill_key"),
                "skill_name": s.get("skill_name"),
                "priority": "high" if float(s.get("score") or 0) < 40 else "medium",
                "title": f"Improve {s.get('skill_name')}",
                "current_score": s.get("score"),
                "target_score": 70,
            }
            for s in skills if float(s.get("score") or 0) < 60
        ],
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }


def _save_matrix_record(record: dict):
    if record.get("error"):
        return
    records = read_employee_skill_matrix()
    idx = next((i for i, x in enumerate(records) if x.get("id") == record.get("id")), None)
    if idx is None:
        records.append(record)
    else:
        records[idx] = record
    save_employee_skill_matrix(records)


def _add_history_record(record: dict):
    if record.get("error"):
        return
    history = read_skill_history()
    history.append({
        **record,
        "history_id": f"skill-history-{record.get('staff_id')}-{record.get('period_key')}-{make_timestamp_id()}",
        "recorded_at": now_iso(),
    })
    save_skill_history(history)


def recalculate_skill_matrix(period_key: str | None = None, staff_ids: list[str] | None = None, actor: dict | None = None) -> dict:
    period_key = period_key or current_period_key()
    staff_users = [u for u in read_users() if u.get("role") in ("STAFF", "staff")]
    if staff_ids:
        staff_users = [u for u in staff_users if u.get("id") in staff_ids]
    calculated, errors = [], []
    for staff in staff_users:
        record = calculate_employee_skill_matrix(staff, period_key)
        if record.get("error"):
            errors.append(record)
        else:
            _save_matrix_record(record)
            _add_history_record(record)
            calculated.append(record)
    log_skill_action(actor, "skill_matrix_recalculated", "period", period_key, {
        "calculated_count": len(calculated), "error_count": len(errors),
    })
    return {"period_key": period_key, "calculated_count": len(calculated), "error_count": len(errors), "calculated": calculated, "errors": errors}


def get_all_skill_matrix(period_key: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    rows = sorted(
        [x for x in read_employee_skill_matrix() if x.get("period_key") == period_key],
        key=lambda x: float(x.get("overall_score") or 0),
    )
    return {"period_key": period_key, "count": len(rows), "matrix": rows}


def get_employee_skill_matrix(staff_id: str, period_key: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    staff = get_staff_by_id(staff_id)
    record = next(
        (x for x in read_employee_skill_matrix() if x.get("staff_id") == staff_id and x.get("period_key") == period_key),
        None,
    )
    if not record:
        record = calculate_employee_skill_matrix(staff, period_key)
    return record


def get_skill_gaps(period_key: str | None = None, store_code: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    rows = [x for x in read_employee_skill_matrix() if x.get("period_key") == period_key]
    if store_code:
        rows = [x for x in rows if str(x.get("store_code")) == str(store_code)]
    weak_rows = [x for x in rows if float(x.get("overall_score") or 0) < 60 or x.get("weak_skills")]
    skill_gap_map: dict[str, int] = defaultdict(int)
    for row in weak_rows:
        for sk in (row.get("weak_skills") or []):
            skill_gap_map[sk] += 1
    return {
        "period_key": period_key,
        "store_code": store_code,
        "employees_with_gaps": len(weak_rows),
        "skill_gap_counts": dict(skill_gap_map),
        "employees": weak_rows,
    }


def _build_summary(rows: list[dict], meta: dict) -> dict:
    total = len(rows)
    return {
        **meta,
        "employee_count": total,
        "average_score": round(sum(float(x.get("overall_score") or 0) for x in rows) / total, 2) if total else 0,
        "critical_count": sum(1 for x in rows if x.get("overall_level") == "critical"),
        "needs_improvement_count": sum(1 for x in rows if x.get("overall_level") == "needs_improvement"),
        "developing_count": sum(1 for x in rows if x.get("overall_level") == "developing"),
        "good_count": sum(1 for x in rows if x.get("overall_level") == "good"),
        "excellent_count": sum(1 for x in rows if x.get("overall_level") == "excellent"),
    }


def get_store_summary(period_key: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    rows = [x for x in read_employee_skill_matrix() if x.get("period_key") == period_key]
    store_map: dict[str, list] = defaultdict(list)
    for row in rows:
        store_map[str(row.get("store_code"))].append(row)
    stores = sorted(
        [_build_summary(items, {"store_code": sc, "store_name": items[0].get("store_name") if items else None}) for sc, items in store_map.items()],
        key=lambda x: x.get("average_score") or 0,
    )
    return {"period_key": period_key, "stores": stores}


def get_role_summary(period_key: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    rows = [x for x in read_employee_skill_matrix() if x.get("period_key") == period_key]
    role_map: dict[str, list] = defaultdict(list)
    for row in rows:
        role_map[str(row.get("role_key") or "unknown")].append(row)
    roles = sorted(
        [_build_summary(items, {"role_key": rk, "department": items[0].get("department") if items else None}) for rk, items in role_map.items()],
        key=lambda x: x.get("average_score") or 0,
    )
    return {"period_key": period_key, "roles": roles}


def get_skill_history(period_key: str | None = None, staff_id: str | None = None) -> dict:
    history = read_skill_history()
    if period_key:
        history = [x for x in history if x.get("period_key") == period_key]
    if staff_id:
        history = [x for x in history if x.get("staff_id") == staff_id]
    history.sort(key=lambda x: x.get("recorded_at") or "", reverse=True)
    return {"period_key": period_key, "staff_id": staff_id, "count": len(history), "history": history}


# ── Manager skill rating ───────────────────────────────────────────────────────

def create_manager_skill_rating(manager: dict, staff_id: str, payload: dict) -> dict:
    staff = get_staff_by_id(staff_id)
    ensure_manager_staff_access(manager, staff)
    period_key = payload.get("period_key") or current_period_key()
    ratings_list = payload.get("ratings") or []
    records = read_manager_ratings()
    created = []
    for rating in ratings_list:
        skill_key = rating.get("skill_key")
        score = float(rating.get("score") or 0)
        if score < 0 or score > 100:
            raise HTTPException(status_code=400, detail="Skill score must be between 0 and 100")
        record = {
            "id": f"manager-rating-{staff.get('employee_code')}-{skill_key}-{period_key}",
            "period_key": period_key,
            "staff_id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "staff_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
            "manager_id": manager.get("id"),
            "manager_name": manager.get("full_name"),
            "skill_key": skill_key,
            "skill_name": rating.get("skill_name"),
            "score": score,
            "remarks": rating.get("remarks") or payload.get("remarks"),
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
        idx = next((i for i, x in enumerate(records) if x.get("id") == record["id"]), None)
        if idx is None:
            records.append(record)
        else:
            record["created_at"] = records[idx].get("created_at")
            records[idx] = record
        created.append(record)
    save_manager_ratings(records)
    log_skill_action(manager, "manager_skill_rating_created", "staff", staff_id, {"period_key": period_key, "ratings_count": len(created)})
    return {"period_key": period_key, "staff_id": staff_id, "ratings": created}


# ── Manager team & coaching ────────────────────────────────────────────────────

def get_manager_team_matrix(manager: dict, period_key: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    rows = [x for x in read_employee_skill_matrix() if x.get("period_key") == period_key and str(x.get("store_code")) == str(manager.get("store_code"))]
    return {"period_key": period_key, "store_code": manager.get("store_code"), "count": len(rows), "matrix": rows}


def get_manager_employee_matrix(manager: dict, staff_id: str, period_key: str | None = None) -> dict:
    staff = get_staff_by_id(staff_id)
    ensure_manager_staff_access(manager, staff)
    return get_employee_skill_matrix(staff_id, period_key)


def get_manager_skill_gaps(manager: dict, period_key: str | None = None) -> dict:
    return get_skill_gaps(period_key=period_key, store_code=str(manager.get("store_code")))


# ── Coaching plans ─────────────────────────────────────────────────────────────

def get_coaching_plan(plan_id: str) -> dict:
    plan = next((x for x in read_coaching_plans() if x.get("id") == plan_id), None)
    if not plan:
        raise HTTPException(status_code=404, detail="Coaching plan not found")
    return plan


def ensure_manager_plan_access(manager: dict, plan: dict):
    if str(plan.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This coaching plan does not belong to your store.")


def ensure_staff_plan_access(staff: dict, plan: dict):
    if plan.get("staff_id") != staff.get("id") and str(plan.get("employee_code")) != str(staff.get("employee_code")):
        raise HTTPException(status_code=403, detail="This coaching plan does not belong to you.")


def create_coaching_plan(manager: dict, payload: dict) -> dict:
    staff = get_staff_by_id(payload.get("staff_id"))
    ensure_manager_staff_access(manager, staff)
    period_key = payload.get("period_key") or current_period_key()
    plans = read_coaching_plans()
    plan = {
        "id": f"coaching-plan-{staff.get('employee_code')}-{make_slug(payload.get('skill_key', ''))}-{period_key}-{make_timestamp_id()}",
        "period_key": period_key,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "skill_key": payload.get("skill_key"),
        "skill_name": payload.get("skill_name"),
        "coaching_title": payload.get("coaching_title"),
        "coaching_notes": payload.get("coaching_notes"),
        "current_score": float(payload.get("current_score") or 0),
        "target_score": float(payload.get("target_score") or 70),
        "recommended_courses": payload.get("recommended_courses") or [],
        "recommended_assignments": payload.get("recommended_assignments") or [],
        "priority": payload.get("priority") or "medium",
        "status": "open",
        "due_date": payload.get("due_date"),
        "closing_note": None,
        "final_score": None,
        "closed_at": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    plans.append(plan)
    save_coaching_plans(plans)
    log_skill_action(manager, "coaching_plan_created", "coaching_plan", plan["id"], plan)
    return plan


def list_manager_coaching_plans(manager: dict, status: str | None = None) -> dict:
    plans = [x for x in read_coaching_plans() if str(x.get("store_code")) == str(manager.get("store_code"))]
    if status:
        plans = [x for x in plans if x.get("status") == status]
    plans.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    return {"store_code": manager.get("store_code"), "count": len(plans), "plans": plans}


def get_manager_coaching_plan_detail(manager: dict, plan_id: str) -> dict:
    plan = get_coaching_plan(plan_id)
    ensure_manager_plan_access(manager, plan)
    sessions = [x for x in read_coaching_sessions() if x.get("plan_id") == plan_id]
    return {"plan": plan, "sessions": sessions}


def add_coaching_session(manager: dict, plan_id: str, payload: dict) -> dict:
    plan = get_coaching_plan(plan_id)
    ensure_manager_plan_access(manager, plan)
    sessions = read_coaching_sessions()
    session = {
        "id": f"coaching-session-{plan.get('employee_code')}-{make_timestamp_id()}",
        "plan_id": plan_id,
        "staff_id": plan.get("staff_id"),
        "employee_code": plan.get("employee_code"),
        "staff_name": plan.get("staff_name"),
        "store_code": plan.get("store_code"),
        "store_name": plan.get("store_name"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "session_date": payload.get("session_date"),
        "coaching_type": payload.get("coaching_type") or "1:1 coaching",
        "manager_notes": payload.get("manager_notes"),
        "staff_commitment": payload.get("staff_commitment"),
        "next_review_date": payload.get("next_review_date"),
        "session_outcome": payload.get("session_outcome") or "in_progress",
        "created_at": now_iso(),
    }
    sessions.append(session)
    save_coaching_sessions(sessions)
    _update_plan_status(plan_id, "in_progress")
    log_skill_action(manager, "coaching_session_added", "coaching_plan", plan_id, session)
    return session


def _update_plan_status(plan_id: str, status: str):
    plans = read_coaching_plans()
    idx = next((i for i, x in enumerate(plans) if x.get("id") == plan_id), None)
    if idx is not None:
        plans[idx] = {**plans[idx], "status": status, "updated_at": now_iso()}
        save_coaching_plans(plans)


def close_coaching_plan(manager: dict, plan_id: str, payload: dict) -> dict:
    plan = get_coaching_plan(plan_id)
    ensure_manager_plan_access(manager, plan)
    status = payload.get("status") or "closed"
    if status not in ("closed", "improved", "not_improved"):
        raise HTTPException(status_code=400, detail="Status must be closed, improved, or not_improved")
    plans = read_coaching_plans()
    idx = next((i for i, x in enumerate(plans) if x.get("id") == plan_id), None)
    plans[idx] = {
        **plans[idx],
        "status": status,
        "closing_note": payload.get("closing_note"),
        "final_score": payload.get("final_score"),
        "closed_at": now_iso(),
        "updated_at": now_iso(),
    }
    save_coaching_plans(plans)
    log_skill_action(manager, "coaching_plan_closed", "coaching_plan", plan_id, plans[idx])
    return plans[idx]


def escalate_coaching_plan(manager: dict, plan_id: str, payload: dict | None = None) -> dict:
    plan = get_coaching_plan(plan_id)
    ensure_manager_plan_access(manager, plan)
    plans = read_coaching_plans()
    idx = next((i for i, x in enumerate(plans) if x.get("id") == plan_id), None)
    plans[idx] = {**plans[idx], "status": "escalated", "escalated_at": now_iso(), "updated_at": now_iso()}
    save_coaching_plans(plans)
    log_skill_action(manager, "coaching_plan_escalated", "coaching_plan", plan_id, plans[idx])
    return plans[idx]


# ── Staff views ────────────────────────────────────────────────────────────────

def get_staff_my_skill_matrix(staff: dict, period_key: str | None = None) -> dict:
    return get_employee_skill_matrix(staff.get("id"), period_key)


def get_staff_my_skill_history(staff: dict) -> dict:
    return get_skill_history(staff_id=staff.get("id"))


def get_staff_my_coaching(staff: dict, status: str | None = None) -> dict:
    plans = [
        x for x in read_coaching_plans()
        if x.get("staff_id") == staff.get("id") or str(x.get("employee_code")) == str(staff.get("employee_code"))
    ]
    if status:
        plans = [x for x in plans if x.get("status") == status]
    return {"staff_id": staff.get("id"), "employee_code": staff.get("employee_code"), "count": len(plans), "plans": plans}


def get_staff_coaching_detail(staff: dict, plan_id: str) -> dict:
    plan = get_coaching_plan(plan_id)
    ensure_staff_plan_access(staff, plan)
    sessions = [x for x in read_coaching_sessions() if x.get("plan_id") == plan_id]
    return {"plan": plan, "sessions": sessions}
