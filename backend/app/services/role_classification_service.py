from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def read_users() -> list[dict]:
    return read_json("users.json")


def save_users(users: list[dict]) -> None:
    write_json("users.json", users)


def read_rules() -> list[dict]:
    return read_json("role_classification_rules.json")


def save_rules(rules: list[dict]) -> None:
    write_json("role_classification_rules.json", rules)


def read_classifications() -> list[dict]:
    return read_json("employee_role_classifications.json")


def save_classifications(data: list[dict]) -> None:
    write_json("employee_role_classifications.json", data)


def read_profiles() -> list[dict]:
    return read_json("employee_profiles.json")


def save_profiles(profiles: list[dict]) -> None:
    write_json("employee_profiles.json", profiles)


def normalize_text(value: str | None) -> str:
    return str(value or "").upper().strip()


def keyword_match_score(text: str, keywords: list[str]) -> int:
    text_upper = normalize_text(text)
    return sum(1 for kw in keywords if kw and normalize_text(kw) in text_upper)


def get_active_rules() -> list[dict]:
    return sorted(
        [r for r in read_rules() if r.get("status") == "active"],
        key=lambda r: int(r.get("priority") or 999),
    )


def get_rule_by_role_key(role_key: str) -> dict | None:
    return next((r for r in read_rules() if r.get("role_key") == role_key), None)


def detect_skill_level(employee: dict) -> str:
    designation = normalize_text(employee.get("designation"))
    job_status = normalize_text(employee.get("job_status") or "")
    if "TRAINEE" in designation or "INTERN" in designation:
        return "trainee"
    if "SENIOR" in designation or "SR." in designation or " SR " in designation:
        return "advanced"
    if "MANAGER" in designation or employee.get("role") == "MANAGER":
        return "leadership"
    if job_status in ("NEW", "PROBATION", "JOINED"):
        return "new"
    return employee.get("skill_level") or "intermediate"


def classify_employee(employee: dict) -> dict:
    department = employee.get("department") or ""
    designation = employee.get("designation") or ""

    if employee.get("role") == "MANAGER":
        manager_rule = get_rule_by_role_key("store_manager")
        if manager_rule:
            return build_classification(employee, manager_rule, 100, "role_is_manager")

    best_rule: dict | None = None
    best_score = -1
    reason = "fallback_general_staff"

    for rule in get_active_rules():
        if rule.get("role_key") == "general_staff":
            continue
        dept_score = keyword_match_score(department, rule.get("department_keywords", []))
        desig_score = keyword_match_score(designation, rule.get("designation_keywords", []))
        score = dept_score * 3 + desig_score * 2
        if score > best_score:
            best_score = score
            best_rule = rule
            reason = f"department_score={dept_score}, designation_score={desig_score}"

    if not best_rule or best_score <= 0:
        best_rule = get_rule_by_role_key("general_staff")

    if not best_rule:
        raise HTTPException(status_code=500, detail="No active role classification rule found.")

    confidence = min(100, max(40, best_score * 20)) if best_score > 0 else 40
    return build_classification(employee, best_rule, confidence, reason)


def build_classification(employee: dict, rule: dict, confidence_score: int, reason: str) -> dict:
    skill_level = detect_skill_level(employee)
    return {
        "id": f"classification-{employee.get('id')}",
        "staff_id": employee.get("id"),
        "employee_code": employee.get("employee_code"),
        "employee_name": employee.get("full_name"),
        "employee_role": employee.get("role"),
        "store_id": employee.get("store_id"),
        "store_code": employee.get("store_code"),
        "store_name": employee.get("store_name"),
        "manager_id": employee.get("manager_id"),
        "manager_name": employee.get("manager_name"),
        "department": employee.get("department"),
        "designation": employee.get("designation"),
        "role_key": rule.get("role_key"),
        "role_name": rule.get("role_name"),
        "course_path": rule.get("course_path"),
        "checklist_group": rule.get("checklist_group"),
        "target_type": rule.get("target_type"),
        "skill_matrix_group": rule.get("skill_matrix_group"),
        "coaching_group": rule.get("coaching_group"),
        "skill_level": skill_level,
        "classification_source": "auto_rule_engine",
        "classification_reason": reason,
        "confidence_score": confidence_score,
        "status": "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }


def upsert_employee_classification(classification: dict) -> dict:
    data = read_classifications()
    idx = next((i for i, x in enumerate(data) if x.get("staff_id") == classification.get("staff_id")), None)
    if idx is None:
        data.append(classification)
    else:
        classification["created_at"] = data[idx].get("created_at") or classification["created_at"]
        data[idx] = classification
    save_classifications(data)
    return classification


def sync_classification_to_user_and_profile(classification: dict) -> None:
    fields = {
        "role_key": classification.get("role_key"),
        "role_name": classification.get("role_name"),
        "course_path": classification.get("course_path"),
        "checklist_group": classification.get("checklist_group"),
        "target_type": classification.get("target_type"),
        "skill_matrix_group": classification.get("skill_matrix_group"),
        "coaching_group": classification.get("coaching_group"),
        "skill_level": classification.get("skill_level"),
        "updated_at": now_iso(),
    }

    users = read_users()
    uidx = next((i for i, u in enumerate(users) if u.get("id") == classification.get("staff_id")), None)
    if uidx is not None:
        users[uidx] = {**users[uidx], **fields}
        save_users(users)

    profiles = read_profiles()
    pidx = next((i for i, p in enumerate(profiles) if p.get("staff_id") == classification.get("staff_id")), None)
    if pidx is not None:
        profiles[pidx] = {**profiles[pidx], **fields}
        save_profiles(profiles)


def classify_and_save_employee(employee: dict) -> dict:
    classification = classify_employee(employee)
    upsert_employee_classification(classification)
    sync_classification_to_user_and_profile(classification)
    return classification


def classify_all_employees() -> dict:
    users = read_users()
    targets = [u for u in users if u.get("role") in ("STAFF", "MANAGER") and u.get("status") == "active"]
    results = []
    errors = []
    for emp in targets:
        try:
            results.append(classify_and_save_employee(emp))
        except Exception as exc:
            errors.append({"staff_id": emp.get("id"), "employee_code": emp.get("employee_code"), "error": str(exc)})
    return {
        "total_checked": len(targets),
        "classified_count": len(results),
        "error_count": len(errors),
        "classifications": results,
        "errors": errors,
    }


def get_all_classifications() -> list[dict]:
    return sorted(
        read_classifications(),
        key=lambda x: (str(x.get("store_code") or ""), str(x.get("role_key") or ""), str(x.get("employee_name") or "")),
    )


def get_employee_classification(staff_id: str) -> dict:
    data = read_classifications()
    classification = next((x for x in data if x.get("staff_id") == staff_id), None)
    if not classification:
        user = next((u for u in read_users() if u.get("id") == staff_id), None)
        if not user:
            raise HTTPException(status_code=404, detail="Employee not found.")
        classification = classify_and_save_employee(user)
    return classification


def manual_classify_employee(staff_id: str, role_key: str, skill_level: str | None, reason: str | None) -> dict:
    user = next((u for u in read_users() if u.get("id") == staff_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="Employee not found.")
    rule = get_rule_by_role_key(role_key)
    if not rule:
        raise HTTPException(status_code=404, detail="Role rule not found.")
    classification = build_classification(user, rule, 100, reason or "manual_admin_override")
    classification["classification_source"] = "manual_admin_override"
    classification["skill_level"] = skill_level or classification.get("skill_level")
    upsert_employee_classification(classification)
    sync_classification_to_user_and_profile(classification)
    return classification


def get_role_summary() -> dict:
    data = read_classifications()
    role_counts: dict[str, int] = {}
    store_counts: dict[str, int] = {}
    skill_counts: dict[str, int] = {}
    for item in data:
        rk = item.get("role_key") or "unknown"
        sc = item.get("store_code") or "unknown"
        sl = item.get("skill_level") or "unknown"
        role_counts[rk] = role_counts.get(rk, 0) + 1
        store_counts[sc] = store_counts.get(sc, 0) + 1
        skill_counts[sl] = skill_counts.get(sl, 0) + 1
    return {
        "total_classifications": len(data),
        "role_counts": role_counts,
        "store_counts": store_counts,
        "skill_counts": skill_counts,
    }


def list_rules() -> list[dict]:
    return sorted(read_rules(), key=lambda r: int(r.get("priority") or 999))


def create_rule(payload: dict) -> dict:
    rules = read_rules()
    role_key = payload.get("role_key")
    if get_rule_by_role_key(role_key):
        raise HTTPException(status_code=409, detail="Role rule already exists.")
    rule = {"id": f"rule-{role_key}", **payload, "created_at": now_iso(), "updated_at": now_iso()}
    rules.append(rule)
    save_rules(rules)
    return rule


def update_rule(role_key: str, payload: dict) -> dict:
    rules = read_rules()
    idx = next((i for i, r in enumerate(rules) if r.get("role_key") == role_key), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Role rule not found.")
    rules[idx] = {**rules[idx], **{k: v for k, v in payload.items() if v is not None}, "updated_at": now_iso()}
    save_rules(rules)
    return rules[idx]
