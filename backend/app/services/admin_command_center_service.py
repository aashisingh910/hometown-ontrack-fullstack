from __future__ import annotations

from app.core.json_store import read_json
from app.services.admin_mobile_dashboard_service import get_mobile_dashboard


def _risk_badge(target_pct: int, att_pct: int, has_manager: bool) -> str:
    score = 0
    if target_pct < 60:
        score += 40
    if att_pct < 75:
        score += 25
    if not has_manager:
        score += 30
    if score >= 70:
        return "Critical"
    if score >= 40:
        return "At Risk"
    if score >= 20:
        return "Watch"
    return "Healthy"


def get_admin_command_center(period_key: str | None = None) -> dict:
    data = get_mobile_dashboard()

    users = read_json("users.json")
    course_results = read_json("course_results.json")

    # staff_id → store_code lookup
    staff_store: dict[str, str] = {
        str(u.get("id")): str(u.get("store_code", ""))
        for u in users
        if u.get("store_code")
    }

    # total staff per store (exclude manager/admin roles)
    admin_roles = {"STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN"}
    store_staff_count: dict[str, int] = {}
    for u in users:
        if u.get("role") not in admin_roles:
            sc = str(u.get("store_code", ""))
            if sc:
                store_staff_count[sc] = store_staff_count.get(sc, 0) + 1

    # staff who have at least one course result, per store
    store_attempted: dict[str, set[str]] = {}
    for r in course_results:
        sid = str(r.get("staff_id") or r.get("user_id") or "")
        sc = staff_store.get(sid, "")
        if sc and sid:
            store_attempted.setdefault(sc, set()).add(sid)

    store_lms_pct: dict[str, int] = {
        sc: round(len(store_attempted.get(sc, set())) / total * 100)
        for sc, total in store_staff_count.items()
        if total
    }

    # global checklist completion % from already-computed section
    global_checklist_pct: int = data.get("checklists", {}).get("completion_rate", 0)

    # store codes that have an active manager
    manager_store_codes = {
        str(u.get("store_code"))
        for u in users
        if u.get("role") == "STORE_MANAGER" and u.get("store_code")
    }

    def _enrich(stores: list[dict]) -> list[dict]:
        out = []
        for s in stores:
            sc = str(s.get("store_code", ""))
            has_mgr = sc in manager_store_codes or s.get("manager_name") is not None
            out.append({
                **s,
                "lms_pct": store_lms_pct.get(sc, 0),
                "checklist_pct": global_checklist_pct,
                "risk_badge": _risk_badge(
                    s.get("achievement_pct", 0),
                    s.get("attendance_pct", 0),
                    has_mgr,
                ),
            })
        return out

    sp = data["store_performance"]
    sp["top_stores"] = _enrich(sp["top_stores"])
    sp["risk_stores"] = _enrich(sp["risk_stores"])

    return data
