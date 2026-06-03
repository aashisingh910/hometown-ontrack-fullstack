from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime, date

from fastapi import HTTPException

from app.core.json_store import read_json, write_json
from app.services.target_service import (
    get_target_period_or_current,
    read_employee_targets,
)


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def list_incentives_ontrack(period_key: str | None = None) -> list[dict]:
    records = read_json("employee_incentives.json")
    if period_key:
        records = [r for r in records if r.get("period_key") == period_key]
    return records


def read_rules() -> list[dict]:
    return read_json("incentive_rules.json")


def save_rules(data: list[dict]) -> None:
    write_json("incentive_rules.json", data)


def read_earnings() -> list[dict]:
    return read_json("incentive_earnings.json")


def save_earnings(data: list[dict]) -> None:
    write_json("incentive_earnings.json", data)


def read_payouts() -> list[dict]:
    return read_json("incentive_payouts.json")


def save_payouts(data: list[dict]) -> None:
    write_json("incentive_payouts.json", data)


def read_dream_targets() -> list[dict]:
    return read_json("dream_targets.json")


def save_dream_targets(data: list[dict]) -> None:
    write_json("dream_targets.json", data)


def read_incentives() -> list[dict]:
    """Read incentives and normalise period_id → period_key and other field mappings."""
    records = read_json("employee_incentives.json") or []
    normalised = []
    for r in records:
        # Normalise period field
        if not r.get("period_key") and r.get("period_id"):
            r = dict(r, period_key=r["period_id"])
        # Normalise store field
        if not r.get("store_code") and r.get("site_code"):
            r = dict(r, store_code=r["site_code"])
        # Normalise name fields
        if not r.get("staff_name") and r.get("employee_name"):
            r = dict(r, staff_name=r["employee_name"])
        if not r.get("employee_code") and r.get("employee_number"):
            r = dict(r, employee_code=r["employee_number"])
        # Normalise incentive fields
        if not r.get("total_incentive") and r.get("earned_amount"):
            r = dict(r, total_incentive=r["earned_amount"])
        if not r.get("achievement_percentage") and r.get("achievement_pct"):
            r = dict(r, achievement_percentage=r["achievement_pct"])
        # Normalise approval_status
        if not r.get("approval_status"):
            r = dict(r, approval_status=r.get("status") or "pending")
        if not r.get("payout_status"):
            r = dict(r, payout_status="unpaid")
        normalised.append(r)
    return normalised


def save_incentives(data: list[dict]) -> None:
    write_json("employee_incentives.json", data)


def read_change_logs() -> list[dict]:
    return read_json("incentive_audit_logs.json")


def save_change_logs(data: list[dict]) -> None:
    write_json("incentive_audit_logs.json", data)


def read_payout_requests() -> list[dict]:
    return read_json("incentive_payouts.json")


def save_payout_requests(data: list[dict]) -> None:
    write_json("incentive_payouts.json", data)


def read_users() -> list[dict]:
    return read_json("users.json")


def get_staff_target(staff: dict, period_key: str) -> dict | None:
    return next(
        (
            item for item in read_employee_targets()
            if item.get("period_key") == period_key
            and (
                item.get("staff_id") == staff.get("id")
                or str(item.get("employee_code")) == str(staff.get("employee_code"))
            )
        ),
        None,
    )


def find_matching_rule(target: dict) -> dict | None:
    achievement = float(target.get("achievement_percentage") or 0)
    role_key = target.get("role_key") or "general_staff"
    rules = [r for r in read_rules() if r.get("status") == "active"]
    for rule in rules:
        role_keys = rule.get("role_keys") or []
        role_allowed = not role_keys or role_key in role_keys
        if (
            role_allowed
            and achievement >= float(rule.get("achievement_min") or 0)
            and achievement <= float(rule.get("achievement_max") or 0)
        ):
            return rule
    return None


def calculate_incentive_from_target(target: dict) -> dict:
    achieved_amount = float(target.get("achieved_amount") or 0)
    incentive_amount = round(achieved_amount * 0.10, 2)
    return {
        "eligible": incentive_amount > 0,
        "rule_id": "flat-10pct",
        "rule_name": "Flat 10% Incentive",
        "incentive_percentage": 10.0,
        "bonus_amount": 0,
        "incentive_amount": incentive_amount,
        "message": "10% of achieved sales",
    }


def generate_incentive_earnings(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key and item.get("status") == "active"
    ]
    earnings = read_earnings()
    created = []
    updated = []

    for target in targets:
        result = calculate_incentive_from_target(target)
        earning_id = f"incentive-{target.get('employee_code')}-{period_key}"
        record = {
            "id": earning_id,
            "period_key": period_key,
            "staff_id": target.get("staff_id"),
            "employee_code": target.get("employee_code"),
            "staff_name": target.get("staff_name"),
            "store_code": target.get("store_code"),
            "store_name": target.get("store_name"),
            "manager_id": target.get("manager_id"),
            "manager_name": target.get("manager_name"),
            "department": target.get("department"),
            "role_key": target.get("role_key"),
            "target_amount": target.get("target_amount"),
            "achieved_amount": target.get("achieved_amount"),
            "achievement_percentage": target.get("achievement_percentage"),
            "target_orders": target.get("target_orders"),
            "achieved_orders": target.get("achieved_orders"),
            "eligible": result["eligible"],
            "rule_id": result["rule_id"],
            "rule_name": result["rule_name"],
            "incentive_amount": result["incentive_amount"],
            "earning_status": "calculated",
            "payout_status": "pending",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
        index = next((i for i, item in enumerate(earnings) if item.get("id") == earning_id), None)
        if index is None:
            earnings.append(record)
            created.append(record)
        else:
            record["created_at"] = earnings[index].get("created_at")
            earnings[index] = record
            updated.append(record)

    save_earnings(earnings)
    return {"period_key": period_key, "created_count": len(created), "updated_count": len(updated), "created": created, "updated": updated}


def get_staff_earnings(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    earnings = [
        item for item in read_earnings()
        if item.get("period_key") == period_key
        and (
            item.get("staff_id") == staff.get("id")
            or str(item.get("employee_code")) == str(staff.get("employee_code"))
        )
    ]
    target = get_staff_target(staff, period_key)
    preview = calculate_incentive_from_target(target) if target else None
    return {
        "period_key": period_key,
        "staff": {
            "id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "full_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
        },
        "target": target,
        "preview": preview,
        "earnings": earnings,
        "summary": {
            "calculated_amount": sum(float(item.get("incentive_amount") or 0) for item in earnings),
            "pending_amount": sum(float(item.get("incentive_amount") or 0) for item in earnings if item.get("payout_status") == "pending"),
            "approved_amount": sum(float(item.get("incentive_amount") or 0) for item in earnings if item.get("payout_status") == "approved"),
            "paid_amount": sum(float(item.get("incentive_amount") or 0) for item in earnings if item.get("payout_status") == "paid"),
        },
    }


def create_dream_target(staff: dict, payload: dict) -> dict:
    records = read_dream_targets()
    record = {
        "id": f"dream-{staff.get('employee_code')}-{datetime.utcnow().strftime('%Y-%m-%d-%H%M%S%f')}",
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "title": payload.get("title"),
        "description": payload.get("description"),
        "target_amount": float(payload.get("target_amount") or 0),
        "saved_amount": 0,
        "progress_percentage": 0,
        "status": "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    records.append(record)
    save_dream_targets(records)
    return record


def get_my_dream_targets(staff: dict) -> dict:
    records = [
        item for item in read_dream_targets()
        if item.get("staff_id") == staff.get("id")
        or str(item.get("employee_code")) == str(staff.get("employee_code"))
    ]
    earnings_total = sum(
        float(item.get("incentive_amount") or 0)
        for item in read_earnings()
        if item.get("staff_id") == staff.get("id")
        and item.get("payout_status") in ["approved", "paid", "pending"]
    )
    updated = []
    for item in records:
        target_amount = float(item.get("target_amount") or 0)
        progress = round((earnings_total / target_amount) * 100, 2) if target_amount else 0
        updated.append({**item, "saved_amount": earnings_total, "progress_percentage": min(progress, 100)})
    return {"earnings_available": earnings_total, "dream_targets": updated}


def get_manager_team_earnings(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    records = [
        item for item in read_earnings()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
    ]
    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "summary": {
            "employees": len(records),
            "total_incentive": sum(float(item.get("incentive_amount") or 0) for item in records),
            "eligible_count": sum(1 for item in records if item.get("eligible")),
            "pending_count": sum(1 for item in records if item.get("payout_status") == "pending"),
        },
        "records": records,
    }


def get_admin_all_earnings(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    records = [item for item in read_earnings() if item.get("period_key") == period_key]
    return {
        "period_key": period_key,
        "summary": {
            "employees": len(records),
            "total_incentive": sum(float(item.get("incentive_amount") or 0) for item in records),
            "eligible_count": sum(1 for item in records if item.get("eligible")),
            "pending_count": sum(1 for item in records if item.get("payout_status") == "pending"),
            "approved_count": sum(1 for item in records if item.get("payout_status") == "approved"),
            "paid_count": sum(1 for item in records if item.get("payout_status") == "paid"),
        },
        "records": records,
    }


def review_incentive_payout(admin: dict, earning_id: str, payload: dict) -> dict:
    earnings = read_earnings()
    index = next((i for i, item in enumerate(earnings) if item.get("id") == earning_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Incentive earning not found")
    status = payload.get("status")
    if status not in ["approved", "rejected", "paid"]:
        raise HTTPException(status_code=400, detail="Status must be approved, rejected, or paid")
    earnings[index] = {
        **earnings[index],
        "payout_status": status,
        "admin_remarks": payload.get("admin_remarks"),
        "reviewed_by": admin.get("id"),
        "reviewed_by_name": admin.get("full_name"),
        "reviewed_at": now_iso(),
        "updated_at": now_iso(),
    }
    save_earnings(earnings)
    return earnings[index]


def list_incentive_rules() -> list[dict]:
    return read_rules()


def create_incentive_rule(payload: dict) -> dict:
    rules = read_rules()
    record = {
        "id": f"rule-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}",
        **payload,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    rules.append(record)
    save_rules(rules)
    return record


def update_incentive_rule(rule_id: str, payload: dict) -> dict:
    rules = read_rules()
    index = next((i for i, item in enumerate(rules) if item.get("id") == rule_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    clean_payload = {k: v for k, v in payload.items() if v is not None}
    rules[index] = {**rules[index], **clean_payload, "updated_at": now_iso()}
    save_rules(rules)
    return rules[index]


# ── Manager incentive dashboard (Step 63) ─────────────────────────────────────

def get_manager_incentive_dashboard(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    earnings = [
        item for item in read_earnings()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
    ]
    near_incentive = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
        and 80 <= float(item.get("achievement_percentage") or 0) < 90
    ]
    eligible = [item for item in earnings if item.get("eligible")]
    pending = [item for item in earnings if item.get("payout_status") == "pending"]
    approved = [item for item in earnings if item.get("payout_status") == "approved"]
    paid = [item for item in earnings if item.get("payout_status") == "paid"]
    return {
        "period_key": period_key,
        "manager": {
            "id": manager.get("id"),
            "full_name": manager.get("full_name"),
            "store_code": manager.get("store_code"),
            "store_name": manager.get("store_name"),
        },
        "summary": {
            "total_team_earnings": sum(float(item.get("incentive_amount") or 0) for item in earnings),
            "eligible_count": len(eligible),
            "pending_count": len(pending),
            "approved_count": len(approved),
            "paid_count": len(paid),
            "near_incentive_count": len(near_incentive),
        },
        "eligible_employees": eligible,
        "near_incentive_employees": near_incentive,
        "all_earnings": earnings,
    }


# ── Incentive calculation helper ──────────────────────────────────────────────

def _slab(pct: float) -> str:
    if pct >= 120: return "Super Achiever"
    if pct >= 100: return "Achieved"
    if pct >= 80:  return "On Track"
    if pct >= 60:  return "Needs Push"
    return "Critical"


def _calc_incentive(record: dict) -> dict:
    """Calculate incentive as flat 10% of achieved amount."""
    pct = float(record.get("achievement_percentage") or 0)
    achieved = float(record.get("achieved_amount") or 0)
    existing = float(record.get("total_incentive") or 0)
    if existing > 0:
        return {**record, "slab": _slab(pct)}
    deduction = float(record.get("deduction") or 0)
    incentive = round(max(0.0, achieved * 0.10 - deduction), 2)
    return {
        **record,
        "base_incentive": incentive,
        "performance_bonus": 0.0,
        "special_bonus": 0.0,
        "total_incentive": incentive,
        "slab": _slab(pct),
    }


def _prev_period(period_key: str, offset: int = 1) -> str:
    y, m = map(int, period_key.split("-"))
    m -= offset
    while m < 1:
        m += 12
        y -= 1
    return f"{y}-{m:02d}"


def _period_label(pk: str) -> str:
    try:
        y, m = map(int, pk.split("-"))
        return date(y, m, 1).strftime("%b %Y")
    except Exception:
        return pk


# ── Admin Command Centre ───────────────────────────────────────────────────────

def get_admin_command_center(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    records = [_calc_incentive(r) for r in read_incentives() if r.get("period_key") == period_key]
    prev_pk = _prev_period(period_key)
    prev_records = [_calc_incentive(r) for r in read_incentives() if r.get("period_key") == prev_pk]
    payouts = read_payout_requests()
    dreams = read_dream_targets()

    total_payable = sum(float(r.get("total_incentive") or 0) for r in records)
    approved     = [r for r in records if r.get("approval_status") == "approved"]
    pending      = [r for r in records if r.get("approval_status") in ("Pending", "pending")]
    paid         = [r for r in records if r.get("payout_status") == "paid"]
    rejected     = [r for r in records if r.get("approval_status") in ("Rejected", "rejected")]

    payout_reqs  = [p for p in payouts if p.get("period_key") == period_key or not p.get("period_key")]
    open_reqs    = [p for p in payout_reqs if p.get("approval_status") in ("pending", "Pending")]

    prev_total   = sum(float(r.get("total_incentive") or 0) for r in prev_records)

    # Store aggregation
    by_store: dict = defaultdict(lambda: {"store_name": "", "total": 0.0, "count": 0})
    for r in records:
        sc = r.get("store_code") or ""
        by_store[sc]["store_name"] = r.get("store_name") or sc
        by_store[sc]["total"] += float(r.get("total_incentive") or 0)
        by_store[sc]["count"] += 1
    top_store = max(by_store.items(), key=lambda x: x[1]["total"])[1] if by_store else {}

    # Dept/category aggregation
    by_dept: dict = defaultdict(lambda: {"total": 0.0, "count": 0})
    for r in records:
        dept = r.get("department") or "General"
        by_dept[dept]["total"] += float(r.get("total_incentive") or 0)
        by_dept[dept]["count"] += 1
    top_dept = max(by_dept.items(), key=lambda x: x[1]["total"])[0] if by_dept else "—"

    top_earner = max(records, key=lambda r: float(r.get("total_incentive") or 0)) if records else {}
    dream_linked = sum(float(d.get("target_amount") or 0) for d in dreams if d.get("status") == "active")

    return {
        "period_key": period_key,
        "period_label": _period_label(period_key),
        "summary": {
            "total_payable":     round(total_payable, 2),
            "approved_amount":   round(sum(float(r.get("total_incentive") or 0) for r in approved), 2),
            "pending_amount":    round(sum(float(r.get("total_incentive") or 0) for r in pending), 2),
            "paid_amount":       round(sum(float(r.get("total_incentive") or 0) for r in paid), 2),
            "rejected_amount":   round(sum(float(r.get("total_incentive") or 0) for r in rejected), 2),
            "staff_count":       len(records),
            "approved_count":    len(approved),
            "pending_count":     len(pending),
            "paid_count":        len(paid),
            "rejected_count":    len(rejected),
            "payout_requests":   len(open_reqs),
            "last_month_total":  round(prev_total, 2),
            "dream_linked":      round(dream_linked, 2),
            "top_store_name":    top_store.get("store_name", "—"),
            "top_store_amount":  round(top_store.get("total", 0), 2),
            "top_dept":          top_dept,
            "top_earner_name":   top_earner.get("staff_name", "—"),
            "top_earner_amount": round(float(top_earner.get("total_incentive") or 0), 2),
        },
    }


def get_admin_store_wise(
    period_key: str | None = None,
    zone: str | None = None,
) -> list[dict]:
    period_key = get_target_period_or_current(period_key)
    records = [_calc_incentive(r) for r in read_incentives() if r.get("period_key") == period_key]
    stores_data = read_json("stores.json")
    users = read_json("users.json")

    grouped: dict = {}
    for r in records:
        sc = str(r.get("store_code") or "")
        if sc not in grouped:
            store_info = next((s for s in stores_data if str(s.get("store_code")) == sc), {})
            manager = next((u for u in users if u.get("role") == "MANAGER" and str(u.get("store_code")) == sc), {})
            grouped[sc] = {
                "store_code": sc,
                "store_name": r.get("store_name") or store_info.get("store_name", sc),
                "city": store_info.get("city", ""),
                "zone": store_info.get("zone") or store_info.get("region", ""),
                "manager_name": r.get("manager_name") or manager.get("full_name", "—"),
                "manager_id": r.get("manager_id") or manager.get("id", ""),
                "staff_count": 0,
                "total_target": 0.0,
                "total_achieved": 0.0,
                "total_incentive": 0.0,
                "approved_amount": 0.0,
                "pending_amount": 0.0,
                "paid_amount": 0.0,
                "payout_requests": 0,
                "dream_goal_amount": 0.0,
            }
        g = grouped[sc]
        g["staff_count"]   += 1
        g["total_target"]  += float(r.get("target_amount") or 0)
        g["total_achieved"] += float(r.get("achieved_amount") or 0)
        g["total_incentive"] += float(r.get("total_incentive") or 0)
        if r.get("approval_status") in ("approved", "Approved"):
            g["approved_amount"] += float(r.get("total_incentive") or 0)
        if r.get("approval_status") in ("Pending", "pending"):
            g["pending_amount"] += float(r.get("total_incentive") or 0)
        if r.get("payout_status") == "paid":
            g["paid_amount"] += float(r.get("total_incentive") or 0)

    payout_reqs = read_payout_requests()
    for p in payout_reqs:
        sc = str(p.get("store_code") or "")
        if sc in grouped and p.get("approval_status") in ("pending", "Pending"):
            grouped[sc]["payout_requests"] += 1

    dream_targets = read_dream_targets()
    for d in dream_targets:
        sc = str(d.get("store_code") or "")
        if sc in grouped:
            grouped[sc]["dream_goal_amount"] += float(d.get("saved_amount") or 0)

    result = []
    for sc, g in grouped.items():
        tgt = g["total_target"]
        ach = g["total_achieved"]
        g["achievement_percentage"] = round(ach / tgt * 100, 1) if tgt else 0
        for k in ("total_target","total_achieved","total_incentive","approved_amount","pending_amount","paid_amount","dream_goal_amount"):
            g[k] = round(g[k], 2)
        result.append(g)

    if zone:
        result = [s for s in result if s.get("zone", "").lower() == zone.lower()]

    result.sort(key=lambda x: x["total_incentive"], reverse=True)
    return result


def get_admin_store_detail(store_code: str, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    records = [
        _calc_incentive(r) for r in read_incentives()
        if r.get("period_key") == period_key and str(r.get("store_code")) == str(store_code)
    ]
    payout_reqs = [
        p for p in read_payout_requests()
        if str(p.get("store_code")) == str(store_code)
    ]
    dreams = [
        d for d in read_dream_targets()
        if str(d.get("store_code")) == str(store_code)
    ]
    # Category / dept aggregation
    by_dept: dict = defaultdict(lambda: {
        "staff_count": 0, "total_target": 0.0, "total_achieved": 0.0,
        "total_incentive": 0.0, "pending": 0.0, "paid": 0.0,
    })
    for r in records:
        dept = r.get("department") or "General"
        by_dept[dept]["staff_count"]    += 1
        by_dept[dept]["total_target"]   += float(r.get("target_amount") or 0)
        by_dept[dept]["total_achieved"] += float(r.get("achieved_amount") or 0)
        by_dept[dept]["total_incentive"] += float(r.get("total_incentive") or 0)
        if r.get("approval_status") in ("Pending", "pending"):
            by_dept[dept]["pending"] += float(r.get("total_incentive") or 0)
        if r.get("payout_status") == "paid":
            by_dept[dept]["paid"] += float(r.get("total_incentive") or 0)

    categories = []
    for dept, v in by_dept.items():
        tgt = v["total_target"]
        ach = v["total_achieved"]
        v["department"] = dept
        v["achievement_percentage"] = round(ach / tgt * 100, 1) if tgt else 0
        for k in ("total_target","total_achieved","total_incentive","pending","paid"):
            v[k] = round(v[k], 2)
        categories.append(v)
    categories.sort(key=lambda x: x["total_incentive"], reverse=True)

    return {
        "store_code": store_code,
        "period_key": period_key,
        "staff_records": records,
        "categories": categories,
        "payout_requests": payout_reqs,
        "dream_goals": dreams,
    }


def get_admin_staff_list(
    period_key: str | None = None,
    store_code: str | None = None,
    zone: str | None = None,
    department: str | None = None,
    approval_status: str | None = None,
    payout_status: str | None = None,
    slab: str | None = None,
) -> list[dict]:
    period_key = get_target_period_or_current(period_key)
    records = [_calc_incentive(r) for r in read_incentives() if r.get("period_key") == period_key]

    if store_code:
        records = [r for r in records if str(r.get("store_code")) == str(store_code)]
    if zone:
        records = [r for r in records if (r.get("zone") or "").lower() == zone.lower()]
    if department:
        records = [r for r in records if (r.get("department") or "").upper() == department.upper()]
    if approval_status:
        records = [r for r in records if (r.get("approval_status") or "").lower() == approval_status.lower()]
    if payout_status:
        records = [r for r in records if (r.get("payout_status") or "").lower() == payout_status.lower()]
    if slab:
        records = [r for r in records if _slab(float(r.get("achievement_percentage") or 0)) == slab]

    # Enrich with dream goal info
    dreams_by_staff = {}
    for d in read_dream_targets():
        sid = d.get("staff_id") or str(d.get("employee_code") or "")
        dreams_by_staff[sid] = d

    result = []
    for r in records:
        sid = r.get("staff_id") or str(r.get("employee_code") or "")
        dream = dreams_by_staff.get(sid)
        result.append({
            **r,
            "slab": _slab(float(r.get("achievement_percentage") or 0)),
            "dream_goal_title": dream.get("title") if dream else None,
            "dream_goal_amount": float(dream.get("target_amount") or 0) if dream else 0,
            "dream_goal_saved": float(dream.get("saved_amount") or 0) if dream else 0,
        })
    result.sort(key=lambda x: float(x.get("total_incentive") or 0), reverse=True)
    return result


def _log_change(incentive_id: str, action: str, admin: dict, before: dict, after: dict, remark: str = "") -> None:
    logs = read_change_logs()
    logs.append({
        "id": f"ilog-{uuid.uuid4().hex[:10]}",
        "incentive_id": incentive_id,
        "action": action,
        "changed_by": admin.get("id", "admin"),
        "changed_by_name": admin.get("full_name", "Admin"),
        "remark": remark,
        "before": {k: before.get(k) for k in ("approval_status","payout_status","total_incentive")},
        "after":  {k: after.get(k)  for k in ("approval_status","payout_status","total_incentive")},
        "changed_at": now_iso(),
    })
    save_change_logs(logs)


def update_admin_incentive(incentive_id: str, payload: dict, admin: dict) -> dict:
    records = read_incentives()
    idx = next((i for i, r in enumerate(records) if r.get("id") == incentive_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Incentive record not found")
    before = records[idx].copy()
    allowed = {"base_incentive","performance_bonus","special_bonus","deduction","total_incentive","admin_remark"}
    patch = {k: v for k, v in payload.items() if k in allowed and v is not None}
    records[idx] = {**records[idx], **patch, "updated_at": now_iso(), "updated_by": admin.get("id", "admin")}
    save_incentives(records)
    _log_change(incentive_id, "update", admin, before, records[idx], payload.get("admin_remark", ""))
    return _calc_incentive(records[idx])


def approve_staff_incentive(incentive_id: str, admin: dict, remark: str = "") -> dict:
    records = read_incentives()
    idx = next((i for i, r in enumerate(records) if r.get("id") == incentive_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Incentive record not found")
    before = records[idx].copy()
    records[idx] = {**records[idx], "approval_status": "approved", "approved_by": admin.get("id"), "approved_by_name": admin.get("full_name"), "admin_remark": remark, "approved_at": now_iso(), "updated_at": now_iso()}
    save_incentives(records)
    _log_change(incentive_id, "approve", admin, before, records[idx], remark)
    return _calc_incentive(records[idx])


def reject_staff_incentive(incentive_id: str, admin: dict, remark: str) -> dict:
    records = read_incentives()
    idx = next((i for i, r in enumerate(records) if r.get("id") == incentive_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Incentive record not found")
    before = records[idx].copy()
    records[idx] = {**records[idx], "approval_status": "rejected", "rejected_by": admin.get("id"), "admin_remark": remark, "rejected_at": now_iso(), "updated_at": now_iso()}
    save_incentives(records)
    _log_change(incentive_id, "reject", admin, before, records[idx], remark)
    return _calc_incentive(records[idx])


def mark_incentive_paid_fn(incentive_id: str, admin: dict) -> dict:
    records = read_incentives()
    idx = next((i for i, r in enumerate(records) if r.get("id") == incentive_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Incentive record not found")
    before = records[idx].copy()
    records[idx] = {**records[idx], "payout_status": "paid", "paid_by": admin.get("id"), "paid_at": now_iso(), "updated_at": now_iso()}
    save_incentives(records)
    _log_change(incentive_id, "mark_paid", admin, before, records[idx])
    return _calc_incentive(records[idx])


def get_payout_requests_admin(
    period_key: str | None = None,
    status: str | None = None,
    store_code: str | None = None,
) -> list[dict]:
    rows = read_payout_requests()
    if period_key:
        rows = [r for r in rows if r.get("period_key") == period_key]
    if status:
        rows = [r for r in rows if (r.get("approval_status") or "").lower() == status.lower()]
    if store_code:
        rows = [r for r in rows if str(r.get("store_code") or "") == str(store_code)]
    rows.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return rows


def approve_payout_request(request_id: str, admin: dict, approved_amount: float, remark: str = "") -> dict:
    rows = read_payout_requests()
    idx = next((i for i, r in enumerate(rows) if r.get("id") == request_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Payout request not found")
    rows[idx] = {**rows[idx], "approval_status": "approved", "approved_amount": approved_amount, "admin_remark": remark, "approved_by": admin.get("id"), "approved_by_name": admin.get("full_name"), "approved_at": now_iso(), "updated_at": now_iso()}
    save_payout_requests(rows)
    return rows[idx]


def reject_payout_request(request_id: str, admin: dict, remark: str) -> dict:
    rows = read_payout_requests()
    idx = next((i for i, r in enumerate(rows) if r.get("id") == request_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Payout request not found")
    if not remark:
        raise HTTPException(status_code=400, detail="Rejection remark is required")
    rows[idx] = {**rows[idx], "approval_status": "rejected", "admin_remark": remark, "rejected_by": admin.get("id"), "rejected_at": now_iso(), "updated_at": now_iso()}
    save_payout_requests(rows)
    return rows[idx]


def mark_payout_paid_fn(request_id: str, admin: dict) -> dict:
    rows = read_payout_requests()
    idx = next((i for i, r in enumerate(rows) if r.get("id") == request_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Payout request not found")
    rows[idx] = {**rows[idx], "payout_status": "paid", "paid_by": admin.get("id"), "paid_at": now_iso(), "updated_at": now_iso()}
    save_payout_requests(rows)
    return rows[idx]


def get_dream_goals_admin(
    period_key: str | None = None,
    store_code: str | None = None,
) -> list[dict]:
    dreams = read_dream_targets()
    if store_code:
        dreams = [d for d in dreams if str(d.get("store_code") or "") == str(store_code)]

    period_key = get_target_period_or_current(period_key)
    earnings_by_staff: dict = defaultdict(float)
    for r in read_incentives():
        sid = r.get("staff_id") or str(r.get("employee_code") or "")
        earnings_by_staff[sid] += float(r.get("total_incentive") or 0)

    current_month_by_staff: dict = {}
    for r in read_incentives():
        if r.get("period_key") == period_key:
            sid = r.get("staff_id") or str(r.get("employee_code") or "")
            current_month_by_staff[sid] = float(r.get("total_incentive") or 0)

    result = []
    for d in dreams:
        sid = d.get("staff_id") or str(d.get("employee_code") or "")
        total_earned = round(earnings_by_staff.get(sid, 0), 2)
        goal_amt = float(d.get("target_amount") or 0)
        remaining = max(0.0, goal_amt - total_earned)
        current = current_month_by_staff.get(sid, 0)
        months_to_go = round(remaining / current, 1) if current > 0 else None
        result.append({
            **d,
            "saved_amount": total_earned,
            "remaining_amount": round(remaining, 2),
            "progress_percentage": round(min(total_earned / goal_amt * 100, 100), 1) if goal_amt else 0,
            "current_month_incentive": current,
            "projected_months_to_complete": months_to_go,
        })
    result.sort(key=lambda x: x.get("progress_percentage", 0), reverse=True)
    return result


def get_admin_history(base_period_key: str | None = None, n: int = 6) -> list[dict]:
    base = get_target_period_or_current(base_period_key)
    all_records = read_incentives()
    result = []
    for offset in range(n):
        pk = _prev_period(base, offset)
        records = [_calc_incentive(r) for r in all_records if r.get("period_key") == pk]
        total = sum(float(r.get("total_incentive") or 0) for r in records)
        approved = sum(float(r.get("total_incentive") or 0) for r in records if r.get("approval_status") in ("approved", "Approved"))
        paid = sum(float(r.get("total_incentive") or 0) for r in records if r.get("payout_status") == "paid")
        achievers = sum(1 for r in records if float(r.get("achievement_percentage") or 0) >= 100)
        result.append({
            "period_key": pk,
            "period_label": _period_label(pk),
            "staff_count": len(records),
            "total_incentive": round(total, 2),
            "approved_amount": round(approved, 2),
            "paid_amount": round(paid, 2),
            "achievers": achievers,
            "avg_incentive": round(total / len(records), 2) if records else 0,
        })
    return result


def get_admin_change_logs(
    period_key: str | None = None,
    store_code: str | None = None,
) -> list[dict]:
    logs = read_change_logs()
    if store_code:
        incentive_ids = {
            r.get("id") for r in read_incentives()
            if str(r.get("store_code") or "") == str(store_code)
        }
        logs = [l for l in logs if l.get("incentive_id") in incentive_ids]
    logs.sort(key=lambda x: x.get("changed_at", ""), reverse=True)
    return logs[:200]


def get_manager_reward_recommendations(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
        and float(item.get("achievement_percentage") or 0) >= 100
    ]
    rows = []
    for target in targets:
        achievement = float(target.get("achievement_percentage") or 0)
        badge = "Super Achiever" if achievement >= 120 else "Target Achiever"
        reward_priority = "high" if achievement >= 120 else "medium"
        rows.append({
            "staff_id": target.get("staff_id"),
            "employee_code": target.get("employee_code"),
            "staff_name": target.get("staff_name"),
            "store_code": target.get("store_code"),
            "achievement_percentage": achievement,
            "achieved_amount": target.get("achieved_amount"),
            "target_amount": target.get("target_amount"),
            "recommended_badge": badge,
            "reward_priority": reward_priority,
            "recommended_message": f"Recognize {target.get('staff_name')} for achieving {achievement}% of target.",
        })
    rows.sort(key=lambda item: item["achievement_percentage"], reverse=True)
    return {"period_key": period_key, "store_code": manager.get("store_code"), "count": len(rows), "recommendations": rows}
