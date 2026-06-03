from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


SKILL_LEVELS = {
    (90, 100): "excellent",
    (75, 89):  "good",
    (60, 74):  "developing",
    (40, 59):  "needs_improvement",
    (0, 39):   "critical",
}


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def score_to_level(score: float) -> str:
    for (lo, hi), label in SKILL_LEVELS.items():
        if lo <= score <= hi:
            return label
    return "critical"


# ── Storage helpers ─────────────────────────────────────────────────────────────

def read_templates() -> list[dict]:
    return read_json("skill_matrix_templates.json")

def save_templates(d: list[dict]):
    write_json("skill_matrix_templates.json", d)

def read_employee_matrix() -> list[dict]:
    return read_json("employee_skill_matrix.json")

def save_employee_matrix(d: list[dict]):
    write_json("employee_skill_matrix.json", d)

def read_coaching_plans() -> list[dict]:
    return read_json("coaching_plans.json")

def save_coaching_plans(d: list[dict]):
    write_json("coaching_plans.json", d)

def read_coaching_sessions() -> list[dict]:
    return read_json("coaching_sessions.json")

def save_coaching_sessions(d: list[dict]):
    write_json("coaching_sessions.json", d)

def read_skill_history() -> list[dict]:
    return read_json("employee_skill_history.json")

def save_skill_history(d: list[dict]):
    write_json("employee_skill_history.json", d)

def read_users() -> list[dict]:
    return read_json("users.json")

def read_course_attempts() -> list[dict]:
    return read_json("course_attempts.json")

def read_instances() -> list[dict]:
    """Role-based assignment instances."""
    return read_json("assignment_instances.json")

def read_checklist_assignments() -> list[dict]:
    return read_json("checklist_assignments.json")

def read_employee_targets() -> list[dict]:
    return read_json("employee_targets.json")


# ── Skill template CRUD ────────────────────────────────────────────────────────

def create_skill_template(admin: dict, payload: dict) -> dict:
    templates = read_templates()
    t = {
        "id": f"skill-template-{payload.get('role_key','')}-{ts()}",
        "role_key": payload.get("role_key"),
        "department": payload.get("department"),
        "skills": payload.get("skills") or [],
        "status": payload.get("status") or "active",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    templates.append(t)
    save_templates(templates)
    return t


def list_skill_templates() -> list[dict]:
    return sorted(read_templates(), key=lambda x: x.get("role_key") or "")


def get_template_for_role(role_key: str) -> dict | None:
    return next((t for t in read_templates() if t.get("role_key") == role_key and t.get("status") == "active"), None)


# ── Skill score calculation ────────────────────────────────────────────────────

def _course_score_for_staff(staff_id: str) -> float:
    attempts = [a for a in read_course_attempts() if a.get("staff_id") == staff_id]
    if not attempts:
        return 0.0
    scores = [float(a.get("percentage") or 0) for a in attempts]
    return round(sum(scores) / len(scores), 2)


def _assignment_score_for_staff(staff_id: str) -> float:
    instances = [i for i in read_instances() if i.get("staff_id") == staff_id]
    if not instances:
        return 0.0
    awarded = [float(i.get("marks_awarded") or 0) for i in instances if i.get("marks_awarded") is not None]
    max_marks = [float(i.get("max_marks") or 10) for i in instances if i.get("marks_awarded") is not None]
    if not awarded:
        return 0.0
    pcts = [aw / mx * 100 for aw, mx in zip(awarded, max_marks) if mx > 0]
    return round(sum(pcts) / len(pcts), 2) if pcts else 0.0


def _checklist_score_for_staff(staff_id: str) -> float:
    rows = [c for c in read_checklist_assignments() if c.get("staff_id") == staff_id]
    if not rows:
        return 0.0
    total = len(rows)
    submitted = sum(1 for r in rows if r.get("status") in ("submitted", "reviewed"))
    return round((submitted / total) * 100, 2)


def _target_score_for_staff(staff_id: str) -> float:
    targets = [t for t in read_employee_targets() if t.get("staff_id") == staff_id or t.get("user_id") == staff_id]
    if not targets:
        return 0.0
    pcts = [float(t.get("achievement_percentage") or 0) for t in targets]
    return round(sum(pcts) / len(pcts), 2)


def _calculate_skill_scores(staff: dict, template: dict) -> list[dict]:
    staff_id = staff.get("id", "")
    course_score = _course_score_for_staff(staff_id)
    assignment_score = _assignment_score_for_staff(staff_id)
    checklist_score = _checklist_score_for_staff(staff_id)
    target_score = _target_score_for_staff(staff_id)
    skill_source_map = {
        "product_knowledge":  {"course": 60, "assignment": 40},
        "customer_handling":  {"course": 40, "assignment": 40, "checklist": 20},
        "premium_upselling":  {"course": 50, "assignment": 30, "target": 20},
        "followup_discipline": {"assignment": 50, "checklist": 30, "target": 20},
        "target_conversion":  {"target": 50, "assignment": 20, "checklist": 20, "course": 10},
        "checklist_discipline": {"checklist": 70, "assignment": 30},
        "product_display":    {"course": 50, "checklist": 50},
        "visual_merchandising": {"course": 60, "assignment": 40},
        "store_opening":      {"checklist": 70, "course": 30},
        "safety_compliance":  {"checklist": 60, "course": 40},
        "pos_handling":       {"course": 50, "checklist": 50},
    }
    source_scores = {
        "course": course_score,
        "assignment": assignment_score,
        "checklist": checklist_score,
        "target": target_score,
    }
    skill_scores = []
    for skill in (template.get("skills") or []):
        sk = skill.get("skill_key") or ""
        weights = skill_source_map.get(sk, {"course": 50, "checklist": 30, "assignment": 20})
        total_weight = sum(weights.values())
        raw_score = sum(source_scores.get(src, 0) * w for src, w in weights.items())
        normalized = round(raw_score / total_weight, 2) if total_weight else 0
        skill_scores.append({
            "skill_key": sk,
            "skill_name": skill.get("skill_name", sk),
            "weight": skill.get("weight", 20),
            "score": min(100.0, normalized),
            "level": score_to_level(normalized),
            "source": "calculated",
        })
    return skill_scores


def _overall_score(skill_scores: list[dict]) -> float:
    if not skill_scores:
        return 0.0
    total_weight = sum(s.get("weight", 20) for s in skill_scores)
    if total_weight == 0:
        return 0.0
    weighted_sum = sum(s.get("score", 0) * s.get("weight", 20) for s in skill_scores)
    return round(weighted_sum / total_weight, 2)


def build_employee_matrix(staff: dict) -> dict:
    role_key = staff.get("role_key") or ""
    template = get_template_for_role(role_key)
    if not template:
        skill_scores: list[dict] = []
        overall = 0.0
    else:
        skill_scores = _calculate_skill_scores(staff, template)
        overall = _overall_score(skill_scores)
    matrix = {
        "id": f"skill-matrix-{staff.get('employee_code') or staff.get('id')}",
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "role_key": role_key,
        "department": staff.get("department"),
        "store_code": staff.get("store_code"),
        "skills": skill_scores,
        "overall_score": overall,
        "overall_level": score_to_level(overall),
        "updated_at": now_iso(),
    }
    # upsert in employee_skill_matrix.json
    all_matrices = read_employee_matrix()
    idx = next((i for i, m in enumerate(all_matrices) if m.get("staff_id") == staff.get("id")), None)
    if idx is None:
        all_matrices.append(matrix)
    else:
        all_matrices[idx] = matrix
    save_employee_matrix(all_matrices)
    return matrix


def get_staff_skills(staff: dict) -> dict:
    existing = next((m for m in read_employee_matrix() if m.get("staff_id") == staff.get("id")), None)
    if existing:
        return existing
    return build_employee_matrix(staff)


def get_manager_team_skills(manager: dict) -> dict:
    team = [
        u for u in read_users()
        if u.get("role") in ("STAFF", "staff")
        and str(u.get("store_code")) == str(manager.get("store_code"))
    ]
    matrices = []
    for staff in team:
        m = get_staff_skills(staff)
        matrices.append(m)
    return {
        "store_code": manager.get("store_code"),
        "team_count": len(team),
        "average_score": round(sum(m.get("overall_score", 0) for m in matrices) / len(matrices), 2) if matrices else 0,
        "team": matrices,
    }


def get_manager_employee_skills(manager: dict, staff_id: str) -> dict:
    staff = next((u for u in read_users() if u.get("id") == staff_id), None)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    if str(staff.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="Employee not in your store")
    return build_employee_matrix(staff)


def get_skill_gaps(store_code: str | None = None) -> dict:
    all_matrices = read_employee_matrix()
    if store_code:
        all_matrices = [m for m in all_matrices if str(m.get("store_code")) == str(store_code)]
    gaps = []
    for m in all_matrices:
        for s in (m.get("skills") or []):
            if s.get("score", 0) < 60:
                gaps.append({
                    "staff_id": m.get("staff_id"),
                    "employee_code": m.get("employee_code"),
                    "staff_name": m.get("staff_name"),
                    "store_code": m.get("store_code"),
                    "role_key": m.get("role_key"),
                    "skill_key": s.get("skill_key"),
                    "skill_name": s.get("skill_name"),
                    "score": s.get("score"),
                    "level": s.get("level"),
                })
    return {"total_gaps": len(gaps), "gaps": gaps}


def get_admin_store_summary() -> dict:
    all_matrices = read_employee_matrix()
    store_map: dict[str, list] = {}
    for m in all_matrices:
        sc = str(m.get("store_code") or "unknown")
        store_map.setdefault(sc, []).append(m)
    summaries = []
    for sc, matrices in store_map.items():
        avg = round(sum(m.get("overall_score", 0) for m in matrices) / len(matrices), 2) if matrices else 0
        summaries.append({
            "store_code": sc,
            "staff_count": len(matrices),
            "average_score": avg,
            "average_level": score_to_level(avg),
            "critical_count": sum(1 for m in matrices if m.get("overall_level") == "critical"),
            "excellent_count": sum(1 for m in matrices if m.get("overall_level") == "excellent"),
        })
    return {"stores": sorted(summaries, key=lambda x: x["average_score"], reverse=True)}


def get_admin_role_summary() -> dict:
    all_matrices = read_employee_matrix()
    role_map: dict[str, list] = {}
    for m in all_matrices:
        rk = m.get("role_key") or "unassigned"
        role_map.setdefault(rk, []).append(m)
    summaries = []
    for rk, matrices in role_map.items():
        avg = round(sum(m.get("overall_score", 0) for m in matrices) / len(matrices), 2) if matrices else 0
        summaries.append({
            "role_key": rk,
            "staff_count": len(matrices),
            "average_score": avg,
            "average_level": score_to_level(avg),
        })
    return {"roles": sorted(summaries, key=lambda x: x["average_score"], reverse=True)}


# ── Coaching plans ─────────────────────────────────────────────────────────────

def create_coaching_plan(manager: dict, payload: dict) -> dict:
    plans = read_coaching_plans()
    plan = {
        "id": f"coaching-plan-{payload.get('employee_code','')}-{ts()}",
        "staff_id": payload.get("staff_id"),
        "employee_code": payload.get("employee_code"),
        "staff_name": payload.get("staff_name"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "store_code": manager.get("store_code"),
        "weak_skill": payload.get("weak_skill"),
        "coaching_title": payload.get("coaching_title"),
        "coaching_notes": payload.get("coaching_notes"),
        "recommended_courses": payload.get("recommended_courses") or [],
        "recommended_assignments": payload.get("recommended_assignments") or [],
        "priority": payload.get("priority") or "medium",
        "status": "open",
        "due_date": payload.get("due_date"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    plans.append(plan)
    save_coaching_plans(plans)
    return plan


def get_manager_coaching_plans(manager: dict) -> dict:
    plans = [p for p in read_coaching_plans() if p.get("store_code") == str(manager.get("store_code"))]
    plans.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    return {"count": len(plans), "plans": plans}


def get_staff_coaching_plans(staff: dict) -> dict:
    plans = [
        p for p in read_coaching_plans()
        if p.get("staff_id") == staff.get("id")
        or str(p.get("employee_code")) == str(staff.get("employee_code"))
    ]
    plans.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    return {"count": len(plans), "plans": plans}


def add_coaching_session(manager: dict, plan_id: str, payload: dict) -> dict:
    plans = read_coaching_plans()
    idx = next((i for i, p in enumerate(plans) if p.get("id") == plan_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Coaching plan not found")
    if str(plans[idx].get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="Not your store's plan")
    sessions = read_coaching_sessions()
    session = {
        "id": f"coaching-session-{plan_id}-{ts()}",
        "plan_id": plan_id,
        "staff_id": plans[idx].get("staff_id"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "session_date": payload.get("session_date") or today_iso(),
        "coaching_type": payload.get("coaching_type") or "1:1 coaching",
        "manager_notes": payload.get("manager_notes"),
        "staff_commitment": payload.get("staff_commitment"),
        "next_review_date": payload.get("next_review_date"),
        "created_at": now_iso(),
    }
    sessions.append(session)
    save_coaching_sessions(sessions)
    plans[idx] = {**plans[idx], "status": "in_progress", "updated_at": now_iso()}
    save_coaching_plans(plans)
    return {"session": session, "plan": plans[idx]}


def close_coaching_plan(manager: dict, plan_id: str, payload: dict) -> dict:
    plans = read_coaching_plans()
    idx = next((i for i, p in enumerate(plans) if p.get("id") == plan_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Coaching plan not found")
    if str(plans[idx].get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="Not your store's plan")
    new_status = payload.get("status") or "closed"
    plans[idx] = {**plans[idx], "status": new_status, "close_notes": payload.get("close_notes"), "updated_at": now_iso()}
    save_coaching_plans(plans)
    return plans[idx]
