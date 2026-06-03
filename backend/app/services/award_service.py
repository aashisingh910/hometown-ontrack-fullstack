from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def current_period_key() -> str:
    today = date.today()
    return f"{today.year}-{today.month:02d}"


def make_ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def slugify(value: str) -> str:
    return str(value).lower().replace(" ", "-").replace("_", "-")


def read_users() -> list[dict]:
    return read_json("users.json")


def read_rules() -> list[dict]:
    return read_json("award_rules.json")


def save_rules(data: list[dict]):
    write_json("award_rules.json", data)


def read_awards() -> list[dict]:
    return read_json("employee_awards.json")


def save_awards(data: list[dict]):
    write_json("employee_awards.json", data)


def read_nominations() -> list[dict]:
    return read_json("award_nominations.json")


def save_nominations(data: list[dict]):
    write_json("award_nominations.json", data)


def read_audit_logs() -> list[dict]:
    return read_json("award_audit_logs.json")


def save_audit_logs(data: list[dict]):
    write_json("award_audit_logs.json", data)


def get_staff_by_id(staff_id: str) -> dict:
    staff = next((u for u in read_users() if u.get("id") == staff_id), None)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    return staff


def ensure_manager_staff_access(manager: dict, staff: dict):
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")


def _log(actor: dict | None, action_type: str, entity_id: str, details: dict | None = None):
    logs = read_audit_logs()
    logs.append({
        "id": f"award-audit-{entity_id}-{make_ts()}",
        "action_type": action_type,
        "entity_id": entity_id,
        "actor_id": actor.get("id") if actor else None,
        "actor_name": actor.get("full_name") if actor else None,
        "actor_role": actor.get("role") if actor else None,
        "details": details or {},
        "created_at": now_iso(),
    })
    save_audit_logs(logs)


def create_award_rule(admin: dict, payload: dict) -> dict:
    rules = read_rules()
    rule = {
        "id": f"award-rule-{slugify(payload.get('award_name', ''))}-{make_ts()}",
        "award_name": payload.get("award_name"),
        "award_category": payload.get("award_category"),
        "description": payload.get("description"),
        "criteria_type": payload.get("criteria_type"),
        "criteria_value": float(payload.get("criteria_value") or 0),
        "badge_level": payload.get("badge_level") or "bronze",
        "icon": payload.get("icon") or "award",
        "points": int(payload.get("points") or 10),
        "status": payload.get("status") or "active",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    rules.append(rule)
    save_rules(rules)
    _log(admin, "award_rule_created", rule["id"], rule)
    return rule


def update_award_rule(rule_id: str, payload: dict, actor: dict | None = None) -> dict:
    rules = read_rules()
    idx = next((i for i, r in enumerate(rules) if r.get("id") == rule_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Award rule not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    rules[idx] = {**rules[idx], **clean, "updated_at": now_iso()}
    save_rules(rules)
    _log(actor, "award_rule_updated", rule_id, clean)
    return rules[idx]


def list_award_rules() -> dict:
    rules = sorted(read_rules(), key=lambda r: r.get("created_at") or "", reverse=True)
    return {"count": len(rules), "rules": rules}


def issue_award(actor: dict | None, payload: dict, source_type: str = "manual", source_id: str | None = None) -> dict:
    staff = get_staff_by_id(payload.get("staff_id"))
    period_key = payload.get("period_key") or current_period_key()
    awards = read_awards()
    award_id = f"employee-award-{staff.get('employee_code')}-{slugify(payload.get('award_name', ''))}-{period_key}"
    existing = next((a for a in awards if a.get("id") == award_id), None)
    if existing:
        return existing
    award = {
        "id": award_id,
        "period_key": period_key,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "award_name": payload.get("award_name"),
        "award_category": payload.get("award_category"),
        "badge_level": payload.get("badge_level") or "gold",
        "points": int(payload.get("points") or 100),
        "reason": payload.get("reason"),
        "source_type": source_type,
        "source_id": source_id,
        "issued_by": actor.get("id") if actor else "system",
        "issued_by_name": actor.get("full_name") if actor else "System",
        "issued_at": now_iso(),
        "status": "issued",
    }
    awards.append(award)
    save_awards(awards)
    _log(actor, "award_issued", award["id"], award)
    return award


def manager_nominate_award(manager: dict, payload: dict) -> dict:
    staff = get_staff_by_id(payload.get("staff_id"))
    ensure_manager_staff_access(manager, staff)
    nominations = read_nominations()
    nomination = {
        "id": f"award-nomination-{staff.get('employee_code')}-{make_ts()}",
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "award_name": payload.get("award_name"),
        "award_category": payload.get("award_category"),
        "reason": payload.get("reason"),
        "badge_level": payload.get("badge_level") or "silver",
        "points": int(payload.get("points") or 50),
        "status": "pending",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    nominations.append(nomination)
    save_nominations(nominations)
    _log(manager, "award_nomination_created", nomination["id"], nomination)
    return nomination


def admin_approve_nomination(admin: dict, nomination_id: str) -> dict:
    nominations = read_nominations()
    idx = next((i for i, n in enumerate(nominations) if n.get("id") == nomination_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Nomination not found")
    nomination = nominations[idx]
    nominations[idx] = {
        **nomination,
        "status": "approved",
        "approved_by": admin.get("id"),
        "approved_by_name": admin.get("full_name"),
        "approved_at": now_iso(),
        "updated_at": now_iso(),
    }
    save_nominations(nominations)
    award = issue_award(
        admin,
        {
            "staff_id": nomination.get("staff_id"),
            "award_name": nomination.get("award_name"),
            "award_category": nomination.get("award_category"),
            "reason": nomination.get("reason"),
            "badge_level": nomination.get("badge_level"),
            "points": nomination.get("points"),
        },
        source_type="nomination",
        source_id=nomination_id,
    )
    return {"nomination": nominations[idx], "award": award}


def get_my_awards(staff: dict, period_key: str | None = None) -> dict:
    awards = [a for a in read_awards() if a.get("staff_id") == staff.get("id") or str(a.get("employee_code")) == str(staff.get("employee_code"))]
    if period_key:
        awards = [a for a in awards if a.get("period_key") == period_key]
    awards.sort(key=lambda a: a.get("issued_at") or "", reverse=True)
    return {
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "count": len(awards),
        "total_points": sum(int(a.get("points") or 0) for a in awards),
        "awards": awards,
    }


def get_manager_team_awards(manager: dict, period_key: str | None = None) -> dict:
    awards = [a for a in read_awards() if str(a.get("store_code")) == str(manager.get("store_code"))]
    if period_key:
        awards = [a for a in awards if a.get("period_key") == period_key]
    return {
        "store_code": manager.get("store_code"),
        "count": len(awards),
        "total_points": sum(int(a.get("points") or 0) for a in awards),
        "awards": awards,
    }


def get_admin_awards(period_key: str | None = None, store_code: str | None = None) -> dict:
    awards = read_awards()
    if period_key:
        awards = [a for a in awards if a.get("period_key") == period_key]
    if store_code:
        awards = [a for a in awards if str(a.get("store_code")) == str(store_code)]
    return {
        "count": len(awards),
        "total_points": sum(int(a.get("points") or 0) for a in awards),
        "awards": awards,
    }


def get_award_leaderboard(period_key: str | None = None, store_code: str | None = None) -> dict:
    awards = read_awards()
    if period_key:
        awards = [a for a in awards if a.get("period_key") == period_key]
    if store_code:
        awards = [a for a in awards if str(a.get("store_code")) == str(store_code)]
    staff_map: dict[str, dict] = {}
    for a in awards:
        sid = a.get("staff_id", "")
        if sid not in staff_map:
            staff_map[sid] = {
                "staff_id": sid,
                "employee_code": a.get("employee_code"),
                "staff_name": a.get("staff_name"),
                "store_code": a.get("store_code"),
                "store_name": a.get("store_name"),
                "total_points": 0,
                "award_count": 0,
                "awards": [],
            }
        staff_map[sid]["total_points"] += int(a.get("points") or 0)
        staff_map[sid]["award_count"] += 1
        staff_map[sid]["awards"].append(a)
    rows = sorted(staff_map.values(), key=lambda x: x.get("total_points") or 0, reverse=True)
    return {
        "period_key": period_key,
        "store_code": store_code,
        "count": len(rows),
        "leaderboard": [{**row, "rank": i + 1} for i, row in enumerate(rows)],
    }


def get_award_summary(period_key: str | None = None) -> dict:
    awards = read_awards()
    if period_key:
        awards = [a for a in awards if a.get("period_key") == period_key]
    return {
        "period_key": period_key,
        "total_awards": len(awards),
        "total_points": sum(int(a.get("points") or 0) for a in awards),
        "by_category": _count_by(awards, "award_category"),
        "by_level": _count_by(awards, "badge_level"),
        "by_store": _count_by(awards, "store_code"),
    }


def _count_by(rows: list[dict], key: str) -> dict:
    result: dict[str, int] = {}
    for row in rows:
        v = row.get(key) or "unknown"
        result[v] = result.get(v, 0) + 1
    return result
