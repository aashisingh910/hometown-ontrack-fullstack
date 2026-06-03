from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def period_key_from_date(date_value: str) -> str:
    return str(date_value)[:7]


def make_period_key(year: int, month: int) -> str:
    return f"{year}-{month:02d}"


def current_period_key() -> str:
    today = date.today()
    return make_period_key(today.year, today.month)


def percentage(achieved: float, target: float) -> float:
    if not target:
        return 0.0
    return round((achieved / target) * 100, 2)


# ── Storage helpers ───────────────────────────────────────────────────────────

def read_users() -> list[dict]:
    return read_json("users.json")


def read_stores() -> list[dict]:
    return read_json("stores.json")


def read_store_targets() -> list[dict]:
    return read_json("store_targets.json")


def save_store_targets(data: list[dict]) -> None:
    write_json("store_targets.json", data)


def read_employee_targets() -> list[dict]:
    return read_json("employee_targets.json")


def save_employee_targets(data: list[dict]) -> None:
    write_json("employee_targets.json", data)


def read_daily_sales() -> list[dict]:
    return read_json("daily_sales.json")


def save_daily_sales(data: list[dict]) -> None:
    write_json("daily_sales.json", data)


def read_target_periods() -> list[dict]:
    return read_json("target_periods.json")


def save_target_periods(data: list[dict]) -> None:
    write_json("target_periods.json", data)


def read_target_actions() -> list[dict]:
    return read_json("target_actions.json")


def save_target_actions(data: list[dict]) -> None:
    write_json("target_actions.json", data)


def read_snapshots() -> list[dict]:
    return read_json("target_achievement_snapshots.json")


def save_snapshots(data: list[dict]) -> None:
    write_json("target_achievement_snapshots.json", data)


# ── Lookups ───────────────────────────────────────────────────────────────────

def get_store_by_code(store_code: str) -> dict:
    store = next(
        (s for s in read_stores() if str(s.get("store_code")) == str(store_code)),
        None,
    )
    if not store:
        raise HTTPException(status_code=404, detail=f"Store {store_code} not found")
    return store


def get_staff_by_employee_code(employee_code: str) -> dict:
    staff = next(
        (
            u for u in read_users()
            if u.get("role") == "STAFF"
            and str(u.get("employee_code")) == str(employee_code)
        ),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail=f"Employee {employee_code} not found")
    return staff


def get_staff_by_id(staff_id: str) -> dict:
    staff = next(
        (u for u in read_users() if u.get("role") == "STAFF" and u.get("id") == staff_id),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Employee not found")
    return staff


# ── Aggregation helpers ───────────────────────────────────────────────────────

def get_store_achieved_amount(store_code: str, period_key: str) -> float:
    return sum(
        float(s.get("order_amount") or 0)
        for s in read_daily_sales()
        if str(s.get("store_code")) == str(store_code)
        and s.get("period_key") == period_key
        and s.get("order_status") != "cancelled"
    )


def get_employee_achieved_amount(staff_id: str, employee_code: str, period_key: str) -> float:
    return sum(
        float(s.get("order_amount") or 0)
        for s in read_daily_sales()
        if (s.get("staff_id") == staff_id or str(s.get("employee_code")) == str(employee_code))
        and s.get("period_key") == period_key
        and s.get("order_status") != "cancelled"
    )


def get_employee_achieved_orders(staff_id: str, employee_code: str, period_key: str) -> int:
    return sum(
        1
        for s in read_daily_sales()
        if (s.get("staff_id") == staff_id or str(s.get("employee_code")) == str(employee_code))
        and s.get("period_key") == period_key
        and s.get("order_status") != "cancelled"
    )


def calculate_incentive(achieved_amount: float, target_amount: float) -> float:
    if not target_amount:
        return 0.0
    pct = percentage(achieved_amount, target_amount)
    if pct >= 120:
        return round(achieved_amount * 0.03, 2)
    if pct >= 100:
        return round(achieved_amount * 0.02, 2)
    if pct >= 90:
        return round(achieved_amount * 0.01, 2)
    return 0.0


# ── Period ────────────────────────────────────────────────────────────────────

def create_target_period(payload: dict) -> dict:
    year = int(payload.get("year"))
    month = int(payload.get("month"))
    period_key = make_period_key(year, month)
    periods = read_target_periods()
    existing = next((p for p in periods if p.get("period_key") == period_key), None)
    if existing:
        return existing
    last_day = monthrange(year, month)[1]
    period = {
        "id": f"period-{period_key}",
        "year": year,
        "month": month,
        "period_key": period_key,
        "period_name": payload.get("period_name") or datetime(year, month, 1).strftime("%B %Y"),
        "start_date": f"{period_key}-01",
        "end_date": f"{period_key}-{last_day:02d}",
        "status": payload.get("status") or "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    periods.append(period)
    save_target_periods(periods)
    return period


# ── Store target ──────────────────────────────────────────────────────────────

def create_or_update_store_target(payload: dict) -> dict:
    store = get_store_by_code(str(payload.get("store_code")))
    period_key = payload.get("period_key")
    target_amount = float(payload.get("target_amount") or 0)
    last_month_target = float(payload.get("last_month_target_amount") or 0)
    last_month_achieved = float(payload.get("last_month_achieved_amount") or 0)
    store_code = str(store.get("store_code"))
    achieved_amount = get_store_achieved_amount(store_code, period_key)
    target_id = f"store-target-{store_code}-{period_key}"
    targets = read_store_targets()
    record = {
        "id": target_id,
        "period_key": period_key,
        "store_id": store.get("id"),
        "store_code": store_code,
        "store_name": store.get("store_name"),
        "city": store.get("city"),
        "state": store.get("state"),
        "zone": store.get("zone"),
        "manager_id": store.get("manager_id"),
        "manager_name": store.get("manager_name"),
        "target_type": "store_target",
        "target_amount": target_amount,
        "achieved_amount": achieved_amount,
        "achievement_percentage": percentage(achieved_amount, target_amount),
        "shortfall_amount": max(target_amount - achieved_amount, 0),
        "last_month_target_amount": last_month_target,
        "last_month_achieved_amount": last_month_achieved,
        "last_month_achievement_percentage": percentage(last_month_achieved, last_month_target),
        "status": "active",
        "created_by": "admin",
        "updated_at": now_iso(),
    }
    idx = next((i for i, t in enumerate(targets) if t.get("id") == target_id), None)
    if idx is None:
        record["created_at"] = now_iso()
        targets.append(record)
    else:
        record["created_at"] = targets[idx].get("created_at", now_iso())
        targets[idx] = record
    save_store_targets(targets)
    return record


def recalculate_store_target(store_code: str, period_key: str) -> None:
    targets = read_store_targets()
    target_id = f"store-target-{store_code}-{period_key}"
    idx = next((i for i, t in enumerate(targets) if t.get("id") == target_id), None)
    if idx is None:
        return
    t = targets[idx]
    target_amount = float(t.get("target_amount") or 0)
    achieved_amount = get_store_achieved_amount(store_code, period_key)
    t.update({
        "achieved_amount": achieved_amount,
        "achievement_percentage": percentage(achieved_amount, target_amount),
        "shortfall_amount": max(target_amount - achieved_amount, 0),
        "updated_at": now_iso(),
    })
    targets[idx] = t
    save_store_targets(targets)


# ── Employee target ───────────────────────────────────────────────────────────

def create_or_update_employee_target(payload: dict) -> dict:
    staff = get_staff_by_employee_code(str(payload.get("employee_code")))
    period_key = payload.get("period_key")
    target_amount = float(payload.get("target_amount") or 0)
    target_orders = int(payload.get("target_orders") or 0)
    last_month_target = float(payload.get("last_month_target_amount") or 0)
    last_month_achieved = float(payload.get("last_month_achieved_amount") or 0)
    employee_code = str(staff.get("employee_code"))
    staff_id = staff.get("id")
    achieved_amount = get_employee_achieved_amount(staff_id, employee_code, period_key)
    achieved_orders = get_employee_achieved_orders(staff_id, employee_code, period_key)
    target_id = f"emp-target-{employee_code}-{period_key}"
    targets = read_employee_targets()
    record = {
        "id": target_id,
        "period_key": period_key,
        "staff_id": staff_id,
        "employee_code": employee_code,
        "staff_name": staff.get("full_name"),
        "store_id": staff.get("store_id"),
        "store_code": str(staff.get("store_code") or ""),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "department": staff.get("department"),
        "designation": staff.get("designation"),
        "role_key": staff.get("role_key"),
        "target_type": staff.get("target_type") or "sales_target",
        "target_amount": target_amount,
        "achieved_amount": achieved_amount,
        "achievement_percentage": percentage(achieved_amount, target_amount),
        "shortfall_amount": max(target_amount - achieved_amount, 0),
        "target_orders": target_orders,
        "achieved_orders": achieved_orders,
        "order_achievement_percentage": percentage(achieved_orders, target_orders),
        "last_month_target_amount": last_month_target,
        "last_month_achieved_amount": last_month_achieved,
        "last_month_achievement_percentage": percentage(last_month_achieved, last_month_target),
        "incentive_eligible": percentage(achieved_amount, target_amount) >= 100,
        "incentive_amount": calculate_incentive(achieved_amount, target_amount),
        "status": "active",
        "created_by": "admin",
        "updated_at": now_iso(),
    }
    idx = next((i for i, t in enumerate(targets) if t.get("id") == target_id), None)
    if idx is None:
        record["created_at"] = now_iso()
        targets.append(record)
    else:
        record["created_at"] = targets[idx].get("created_at", now_iso())
        targets[idx] = record
    save_employee_targets(targets)
    return record


def recalculate_employee_target(staff_id: str, employee_code: str, period_key: str) -> None:
    targets = read_employee_targets()
    target_id = f"emp-target-{employee_code}-{period_key}"
    idx = next((i for i, t in enumerate(targets) if t.get("id") == target_id), None)
    if idx is None:
        return
    t = targets[idx]
    target_amount = float(t.get("target_amount") or 0)
    target_orders = int(t.get("target_orders") or 0)
    achieved_amount = get_employee_achieved_amount(staff_id, employee_code, period_key)
    achieved_orders = get_employee_achieved_orders(staff_id, employee_code, period_key)
    t.update({
        "achieved_amount": achieved_amount,
        "achievement_percentage": percentage(achieved_amount, target_amount),
        "shortfall_amount": max(target_amount - achieved_amount, 0),
        "achieved_orders": achieved_orders,
        "order_achievement_percentage": percentage(achieved_orders, target_orders),
        "incentive_eligible": percentage(achieved_amount, target_amount) >= 100,
        "incentive_amount": calculate_incentive(achieved_amount, target_amount),
        "updated_at": now_iso(),
    })
    targets[idx] = t
    save_employee_targets(targets)


# ── Snapshot ──────────────────────────────────────────────────────────────────

def upsert_snapshot(
    staff_id: str,
    employee_code: str,
    store_code: str,
    manager_id: str,
    period_key: str,
    sales_date: str,
) -> None:
    snapshots = read_snapshots()
    snapshot_id = f"snapshot-{employee_code}-{sales_date}"
    targets = read_employee_targets()
    target = next((t for t in targets if t.get("id") == f"emp-target-{employee_code}-{period_key}"), None)
    target_amount = float(target.get("target_amount") or 0) if target else 0
    target_orders = int(target.get("target_orders") or 0) if target else 0
    achieved_amount = get_employee_achieved_amount(staff_id, employee_code, period_key)
    achieved_orders = get_employee_achieved_orders(staff_id, employee_code, period_key)
    pct = percentage(achieved_amount, target_amount)
    status = "on_track" if pct >= 70 else ("behind" if pct >= 30 else "at_risk")
    snap = {
        "id": snapshot_id,
        "snapshot_date": sales_date,
        "period_key": period_key,
        "staff_id": staff_id,
        "employee_code": str(employee_code),
        "store_code": str(store_code),
        "manager_id": manager_id,
        "target_amount": target_amount,
        "achieved_amount": achieved_amount,
        "achievement_percentage": pct,
        "shortfall_amount": max(target_amount - achieved_amount, 0),
        "target_orders": target_orders,
        "achieved_orders": achieved_orders,
        "order_achievement_percentage": percentage(achieved_orders, target_orders),
        "status": status,
        "created_at": now_iso(),
    }
    idx = next((i for i, s in enumerate(snapshots) if s.get("id") == snapshot_id), None)
    if idx is None:
        snapshots.append(snap)
    else:
        snapshots[idx] = snap
    save_snapshots(snapshots)


# ── Daily sale ────────────────────────────────────────────────────────────────

def create_daily_sale(payload: dict, actor: dict) -> dict:
    staff = get_staff_by_employee_code(str(payload.get("employee_code")))
    sales_date = payload.get("sales_date")
    period_key = period_key_from_date(sales_date)
    sale_id = f"sale-{staff.get('employee_code')}-{sales_date}-{datetime.utcnow().strftime('%H%M%S%f')}"
    sale = {
        "id": sale_id,
        "sales_date": sales_date,
        "period_key": period_key,
        "staff_id": staff.get("id"),
        "employee_code": str(staff.get("employee_code")),
        "staff_name": staff.get("full_name"),
        "store_id": staff.get("store_id"),
        "store_code": str(staff.get("store_code") or ""),
        "store_name": staff.get("store_name"),
        "manager_id": str(staff.get("manager_id") or ""),
        "manager_name": staff.get("manager_name"),
        "department": staff.get("department"),
        "role_key": staff.get("role_key"),
        "order_id": str(payload.get("order_id")),
        "customer_name": payload.get("customer_name") or "Walk-in Customer",
        "product_category": payload.get("product_category"),
        "order_amount": float(payload.get("order_amount") or 0),
        "quantity": int(payload.get("quantity") or 1),
        "payment_status": payload.get("payment_status") or "paid",
        "order_status": payload.get("order_status") or "confirmed",
        "source": "bulk_import",
        "created_by": actor.get("id"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    sales = read_daily_sales()
    sales.append(sale)
    save_daily_sales(sales)
    recalculate_employee_target(staff.get("id"), str(staff.get("employee_code")), period_key)
    recalculate_store_target(str(staff.get("store_code") or ""), period_key)
    upsert_snapshot(
        staff_id=staff.get("id"),
        employee_code=str(staff.get("employee_code")),
        store_code=str(staff.get("store_code") or ""),
        manager_id=str(staff.get("manager_id") or ""),
        period_key=period_key,
        sales_date=sales_date,
    )
    return sale


# ── Target action ─────────────────────────────────────────────────────────────

def create_target_action(payload: dict, manager: dict) -> dict:
    staff = get_staff_by_id(payload.get("staff_id"))
    if str(staff.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="Employee not in your store")
    actions = read_target_actions()
    action_id = f"taction-{staff.get('employee_code')}-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"
    action = {
        "id": action_id,
        "period_key": payload.get("period_key"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "staff_id": staff.get("id"),
        "employee_code": str(staff.get("employee_code")),
        "staff_name": staff.get("full_name"),
        "store_code": str(staff.get("store_code") or ""),
        "store_name": staff.get("store_name"),
        "action_type": payload.get("action_type"),
        "priority": payload.get("priority") or "medium",
        "title": payload.get("title"),
        "description": payload.get("description"),
        "due_date": payload.get("due_date"),
        "status": "open",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    actions.append(action)
    save_target_actions(actions)
    return action


# ── Query functions ───────────────────────────────────────────────────────────

def get_staff_targets(staff: dict) -> dict:
    period_key = current_period_key()
    my_targets = [
        t for t in read_employee_targets()
        if t.get("staff_id") == staff.get("id")
        or str(t.get("employee_code")) == str(staff.get("employee_code"))
    ]
    my_targets.sort(key=lambda t: t.get("period_key", ""), reverse=True)
    current = next((t for t in my_targets if t.get("period_key") == period_key), None)
    return {
        "period_key": period_key,
        "current": current,
        "history": my_targets,
    }


def get_manager_store_targets(manager: dict, period_key: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    store_code = str(manager.get("store_code") or "")
    store_target = next(
        (
            t for t in read_store_targets()
            if str(t.get("store_code")) == store_code and t.get("period_key") == period_key
        ),
        None,
    )
    team_targets = [
        t for t in read_employee_targets()
        if str(t.get("store_code")) == store_code and t.get("period_key") == period_key
    ]
    team_targets.sort(key=lambda t: float(t.get("achievement_percentage") or 0))
    total = len(team_targets)
    avg = round(sum(float(t.get("achievement_percentage") or 0) for t in team_targets) / total, 2) if total else 0.0
    return {
        "period_key": period_key,
        "store_target": store_target,
        "team_targets": team_targets,
        "summary": {
            "total_employees": total,
            "average_achievement": avg,
            "on_track": len([t for t in team_targets if float(t.get("achievement_percentage") or 0) >= 70]),
            "behind": len([t for t in team_targets if float(t.get("achievement_percentage") or 0) < 70]),
        },
    }


def get_admin_targets(period_key: str | None = None, store_code: str | None = None) -> dict:
    period_key = period_key or current_period_key()
    store_targets = read_store_targets()
    emp_targets = read_employee_targets()
    if store_code:
        store_targets = [t for t in store_targets if str(t.get("store_code")) == str(store_code)]
        emp_targets = [t for t in emp_targets if str(t.get("store_code")) == str(store_code)]
    store_targets = [t for t in store_targets if t.get("period_key") == period_key]
    emp_targets = [t for t in emp_targets if t.get("period_key") == period_key]
    return {
        "period_key": period_key,
        "store_targets": store_targets,
        "employee_targets": emp_targets,
        "summary": {
            "total_stores": len(store_targets),
            "total_employees": len(emp_targets),
        },
    }


# ── Bulk import ───────────────────────────────────────────────────────────────

def daily_sale_exists(order_id: str) -> bool:
    return any(str(s.get("order_id")) == str(order_id) for s in read_daily_sales())


def bulk_import_store_targets(period_key: str, items: list[dict]) -> dict:
    imported, updated, skipped, errors = [], [], [], []
    for idx, item in enumerate(items):
        try:
            store_code = str(item.get("store_code") or "").strip()
            if not store_code:
                skipped.append({"row": idx + 1, "reason": "missing_store_code", "item": item})
                continue
            existing = next(
                (
                    t for t in read_store_targets()
                    if t.get("period_key") == period_key and str(t.get("store_code")) == store_code
                ),
                None,
            )
            result = create_or_update_store_target({
                "period_key": period_key,
                "store_code": store_code,
                "target_amount": item.get("target_amount") or 0,
                "last_month_target_amount": item.get("last_month_target_amount") or 0,
                "last_month_achieved_amount": item.get("last_month_achieved_amount") or 0,
            })
            (updated if existing else imported).append(result)
        except Exception as exc:
            errors.append({"row": idx + 1, "item": item, "error": str(exc)})
    return {
        "module": "store_targets",
        "period_key": period_key,
        "total_rows": len(items),
        "imported_count": len(imported),
        "updated_count": len(updated),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "imported": imported,
        "updated": updated,
        "skipped": skipped,
        "errors": errors,
    }


def bulk_import_employee_targets(period_key: str, items: list[dict]) -> dict:
    imported, updated, skipped, errors = [], [], [], []
    for idx, item in enumerate(items):
        try:
            employee_code = str(item.get("employee_code") or "").strip()
            if not employee_code:
                skipped.append({"row": idx + 1, "reason": "missing_employee_code", "item": item})
                continue
            existing = next(
                (
                    t for t in read_employee_targets()
                    if t.get("period_key") == period_key and str(t.get("employee_code")) == employee_code
                ),
                None,
            )
            result = create_or_update_employee_target({
                "period_key": period_key,
                "employee_code": employee_code,
                "target_amount": item.get("target_amount") or 0,
                "target_orders": item.get("target_orders") or 0,
                "last_month_target_amount": item.get("last_month_target_amount") or 0,
                "last_month_achieved_amount": item.get("last_month_achieved_amount") or 0,
            })
            (updated if existing else imported).append(result)
        except Exception as exc:
            errors.append({"row": idx + 1, "item": item, "error": str(exc)})
    return {
        "module": "employee_targets",
        "period_key": period_key,
        "total_rows": len(items),
        "imported_count": len(imported),
        "updated_count": len(updated),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "imported": imported,
        "updated": updated,
        "skipped": skipped,
        "errors": errors,
    }


def bulk_import_daily_sales(items: list[dict], actor: dict) -> dict:
    imported, skipped, errors = [], [], []
    for idx, item in enumerate(items):
        try:
            order_id = str(item.get("order_id") or "").strip()
            if not order_id:
                skipped.append({"row": idx + 1, "reason": "missing_order_id", "item": item})
                continue
            if daily_sale_exists(order_id):
                skipped.append({"row": idx + 1, "reason": "duplicate_order_id", "order_id": order_id, "item": item})
                continue
            result = create_daily_sale(
                payload={
                    "sales_date": item.get("sales_date"),
                    "employee_code": item.get("employee_code"),
                    "order_id": order_id,
                    "order_amount": item.get("order_amount") or 0,
                    "product_category": item.get("product_category"),
                    "customer_name": item.get("customer_name"),
                    "quantity": item.get("quantity") or 1,
                    "payment_status": item.get("payment_status") or "paid",
                    "order_status": item.get("order_status") or "confirmed",
                },
                actor=actor,
            )
            imported.append(result)
        except Exception as exc:
            errors.append({"row": idx + 1, "item": item, "error": str(exc)})
    return {
        "module": "daily_sales",
        "total_rows": len(items),
        "imported_count": len(imported),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "imported": imported,
        "skipped": skipped,
        "errors": errors,
    }


def bulk_import_all_targets(payload: dict, actor: dict) -> dict:
    period_key = payload.get("period_key")
    store_result = bulk_import_store_targets(period_key=period_key, items=payload.get("store_targets") or [])
    employee_result = bulk_import_employee_targets(period_key=period_key, items=payload.get("employee_targets") or [])
    daily_result = bulk_import_daily_sales(items=payload.get("daily_sales") or [], actor=actor)
    return {
        "period_key": period_key,
        "store_targets": store_result,
        "employee_targets": employee_result,
        "daily_sales": daily_result,
        "summary": {
            "total_rows": store_result["total_rows"] + employee_result["total_rows"] + daily_result["total_rows"],
            "total_imported": store_result["imported_count"] + employee_result["imported_count"] + daily_result["imported_count"],
            "total_updated": store_result["updated_count"] + employee_result["updated_count"],
            "total_skipped": store_result["skipped_count"] + employee_result["skipped_count"] + daily_result["skipped_count"],
            "total_errors": store_result["error_count"] + employee_result["error_count"] + daily_result["error_count"],
        },
    }


# ── Import templates ──────────────────────────────────────────────────────────

def get_store_target_import_template() -> dict:
    return {
        "period_key": "2026-05",
        "items": [
            {
                "store_code": "6140",
                "target_amount": 2500000,
                "last_month_target_amount": 2200000,
                "last_month_achieved_amount": 2100000,
            }
        ],
        "required_columns": ["store_code", "target_amount"],
        "optional_columns": ["last_month_target_amount", "last_month_achieved_amount"],
    }


def get_employee_target_import_template() -> dict:
    return {
        "period_key": "2026-05",
        "items": [
            {
                "employee_code": "700417",
                "target_amount": 350000,
                "target_orders": 25,
                "last_month_target_amount": 320000,
                "last_month_achieved_amount": 300000,
            }
        ],
        "required_columns": ["employee_code", "target_amount"],
        "optional_columns": ["target_orders", "last_month_target_amount", "last_month_achieved_amount"],
    }


def get_daily_sales_import_template() -> dict:
    return {
        "items": [
            {
                "sales_date": "2026-05-25",
                "employee_code": "700417",
                "order_id": "ORD-20260525-001",
                "order_amount": 45000,
                "product_category": "Sofa",
                "customer_name": "Walk-in Customer",
                "quantity": 1,
                "payment_status": "paid",
                "order_status": "confirmed",
            }
        ],
        "required_columns": ["sales_date", "employee_code", "order_id", "order_amount"],
        "optional_columns": ["product_category", "customer_name", "quantity", "payment_status", "order_status"],
    }


# ── Staff target APIs (Step 58) ───────────────────────────────────────────────

def get_target_period_or_current(period_key: str | None = None) -> str:
    if period_key:
        return period_key
    today = date.today()
    return f"{today.year}-{today.month:02d}"


def get_staff_target_record(staff: dict, period_key: str) -> dict | None:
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


def get_staff_daily_sales_records(staff: dict, period_key: str) -> list[dict]:
    records = [
        item for item in read_daily_sales()
        if item.get("period_key") == period_key
        and (
            item.get("staff_id") == staff.get("id")
            or str(item.get("employee_code")) == str(staff.get("employee_code"))
        )
    ]
    return sorted(records, key=lambda item: item.get("sales_date") or "", reverse=True)


def get_previous_period_key(period_key: str) -> str:
    try:
        year, month = period_key.split("-")
        year, month = int(year), int(month)
        if month == 1:
            return f"{year - 1}-12"
        return f"{year}-{month - 1:02d}"
    except Exception:
        return period_key


def get_target_status_from_percentage(value: float) -> str:
    pct = float(value or 0)
    if pct >= 100:
        return "achieved"
    if pct >= 80:
        return "on_track"
    if pct >= 60:
        return "behind"
    return "critical"


def get_staff_target_incentive_preview_from_target(target: dict | None) -> dict:
    if not target:
        return {
            "eligible": False,
            "estimated_amount": 0,
            "slab": "no_target",
            "message": "No target assigned for this period.",
        }
    achievement = float(target.get("achievement_percentage") or 0)
    achieved_amount = float(target.get("achieved_amount") or 0)
    if achievement >= 120:
        return {
            "eligible": True,
            "estimated_amount": round(achieved_amount * 0.03, 2),
            "slab": "super_achiever_120_plus",
            "message": "Eligible for 3% super achiever incentive.",
        }
    if achievement >= 100:
        return {
            "eligible": True,
            "estimated_amount": round(achieved_amount * 0.02, 2),
            "slab": "target_achieved_100_plus",
            "message": "Eligible for 2% target achievement incentive.",
        }
    if achievement >= 90:
        return {
            "eligible": True,
            "estimated_amount": round(achieved_amount * 0.01, 2),
            "slab": "near_target_90_plus",
            "message": "Eligible for 1% near-target incentive.",
        }
    return {
        "eligible": False,
        "estimated_amount": 0,
        "slab": "not_eligible",
        "message": "Incentive unlocks after 90% achievement.",
    }


def get_staff_target_summary(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    target = get_staff_target_record(staff, period_key)
    daily_sales = get_staff_daily_sales_records(staff, period_key)
    staff_info = {
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "department": staff.get("department"),
        "designation": staff.get("designation"),
        "role_key": staff.get("role_key"),
        "target_type": staff.get("target_type"),
    }
    daily_total = sum(float(s.get("order_amount") or 0) for s in daily_sales)
    if not target:
        return {
            "period_key": period_key,
            "staff": staff_info,
            "target": None,
            "last_month": None,
            "daily_sales_count": len(daily_sales),
            "daily_sales_amount": daily_total,
            "incentive": get_staff_target_incentive_preview_from_target(None),
        }
    achievement_percentage = float(target.get("achievement_percentage") or 0)
    current_achieved = float(target.get("achieved_amount") or 0)
    last_month_target_amount = float(target.get("last_month_target_amount") or 0)
    last_month_achieved_amount = float(target.get("last_month_achieved_amount") or 0)
    difference_amount = current_achieved - last_month_achieved_amount
    difference_percentage = percentage(difference_amount, last_month_achieved_amount) if last_month_achieved_amount else 0.0
    return {
        "period_key": period_key,
        "staff": staff_info,
        "target": {
            "id": target.get("id"),
            "target_amount": float(target.get("target_amount") or 0),
            "achieved_amount": current_achieved,
            "achievement_percentage": achievement_percentage,
            "shortfall_amount": float(target.get("shortfall_amount") or 0),
            "target_orders": int(target.get("target_orders") or 0),
            "achieved_orders": int(target.get("achieved_orders") or 0),
            "order_achievement_percentage": float(target.get("order_achievement_percentage") or 0),
            "status": get_target_status_from_percentage(achievement_percentage),
        },
        "last_month": {
            "target_amount": last_month_target_amount,
            "achieved_amount": last_month_achieved_amount,
            "achievement_percentage": float(target.get("last_month_achievement_percentage") or 0),
            "difference_amount": round(difference_amount, 2),
            "difference_percentage": round(difference_percentage, 2),
        },
        "daily_sales_count": len(daily_sales),
        "daily_sales_amount": daily_total,
        "incentive": get_staff_target_incentive_preview_from_target(target),
    }


def get_staff_target_daily_sales(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    records = get_staff_daily_sales_records(staff, period_key)
    total_amount = sum(float(s.get("order_amount") or 0) for s in records)
    return {
        "period_key": period_key,
        "staff": {
            "staff_id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "staff_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
        },
        "summary": {
            "total_orders": len(records),
            "total_amount": total_amount,
        },
        "records": records,
    }


def get_staff_target_progress_graph(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    target = get_staff_target_record(staff, period_key)
    sales = get_staff_daily_sales_records(staff, period_key)
    target_amount = float(target.get("target_amount") or 0) if target else 0
    target_orders = int(target.get("target_orders") or 0) if target else 0
    sales_by_date: dict[str, dict] = {}
    for sale in sales:
        d = sale.get("sales_date")
        if not d:
            continue
        if d not in sales_by_date:
            sales_by_date[d] = {"date": d, "orders": 0, "amount": 0.0}
        sales_by_date[d]["orders"] += 1
        sales_by_date[d]["amount"] += float(sale.get("order_amount") or 0)
    rows = []
    running_amount = 0.0
    running_orders = 0
    for d in sorted(sales_by_date.keys()):
        row = sales_by_date[d]
        running_amount += row["amount"]
        running_orders += row["orders"]
        rows.append({
            "date": d,
            "daily_amount": round(row["amount"], 2),
            "daily_orders": row["orders"],
            "cumulative_amount": round(running_amount, 2),
            "cumulative_orders": running_orders,
            "achievement_percentage": percentage(running_amount, target_amount),
        })
    return {
        "period_key": period_key,
        "target_amount": target_amount,
        "target_orders": target_orders,
        "achieved_amount": round(running_amount, 2),
        "achieved_orders": running_orders,
        "achievement_percentage": percentage(running_amount, target_amount),
        "graph": rows,
    }


def get_staff_last_month_target(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    previous_period = get_previous_period_key(period_key)
    current_target = get_staff_target_record(staff, period_key)
    previous_target = get_staff_target_record(staff, previous_period)
    return {
        "current_period_key": period_key,
        "previous_period_key": previous_period,
        "current": current_target,
        "previous": previous_target,
        "stored_last_month": {
            "target_amount": float(current_target.get("last_month_target_amount") or 0) if current_target else 0,
            "achieved_amount": float(current_target.get("last_month_achieved_amount") or 0) if current_target else 0,
            "achievement_percentage": float(current_target.get("last_month_achievement_percentage") or 0) if current_target else 0,
        },
    }


def get_staff_target_actions(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    actions = [
        item for item in read_target_actions()
        if item.get("period_key") == period_key
        and (
            item.get("staff_id") == staff.get("id")
            or str(item.get("employee_code")) == str(staff.get("employee_code"))
        )
    ]
    actions.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return {
        "period_key": period_key,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "actions": actions,
    }


def get_staff_incentive_preview(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    target = get_staff_target_record(staff, period_key)
    return {
        "period_key": period_key,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "target": target,
        "incentive": get_staff_target_incentive_preview_from_target(target),
    }


# ── Manager target APIs (Step 59) ─────────────────────────────────────────────

def ensure_manager_store_access(manager: dict, store_code: str) -> None:
    if str(manager.get("store_code")) != str(store_code):
        raise HTTPException(status_code=403, detail="You can access targets only for your own store.")


def ensure_manager_staff_access(manager: dict, staff: dict) -> None:
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")


def get_manager_team_users(manager: dict) -> list[dict]:
    return [
        u for u in read_users()
        if u.get("role") == "STAFF"
        and u.get("status") == "active"
        and str(u.get("store_code")) == str(manager.get("store_code"))
    ]


def get_store_target_record_for_manager(manager: dict, period_key: str) -> dict | None:
    return next(
        (
            item for item in read_store_targets()
            if item.get("period_key") == period_key
            and str(item.get("store_code")) == str(manager.get("store_code"))
        ),
        None,
    )


def get_employee_target_records_for_manager(manager: dict, period_key: str) -> list[dict]:
    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
    ]
    return sorted(targets, key=lambda t: float(t.get("achievement_percentage") or 0), reverse=True)


def get_manager_target_summary(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    store_target = get_store_target_record_for_manager(manager, period_key)
    employee_targets = get_employee_target_records_for_manager(manager, period_key)
    team_users = get_manager_team_users(manager)
    employees_with_target_codes = {str(t.get("employee_code")) for t in employee_targets}
    achieved_count = sum(1 for t in employee_targets if float(t.get("achievement_percentage") or 0) >= 100)
    on_track_count = sum(1 for t in employee_targets if 80 <= float(t.get("achievement_percentage") or 0) < 100)
    behind_count = sum(1 for t in employee_targets if 60 <= float(t.get("achievement_percentage") or 0) < 80)
    critical_count = sum(1 for t in employee_targets if float(t.get("achievement_percentage") or 0) < 60)
    total_target_amount = sum(float(t.get("target_amount") or 0) for t in employee_targets)
    total_achieved_amount = sum(float(t.get("achieved_amount") or 0) for t in employee_targets)
    store_pct = float(store_target.get("achievement_percentage") or 0) if store_target else 0
    return {
        "period_key": period_key,
        "manager": {
            "id": manager.get("id"),
            "full_name": manager.get("full_name"),
            "store_code": manager.get("store_code"),
            "store_name": manager.get("store_name"),
            "city": manager.get("city"),
            "zone": manager.get("zone"),
        },
        "store_target": {**store_target, "status": get_target_status_from_percentage(store_pct)} if store_target else None,
        "team_summary": {
            "total_employees": len(team_users),
            "employees_with_target": len(employees_with_target_codes),
            "employees_without_target": max(len(team_users) - len(employees_with_target_codes), 0),
            "achieved_count": achieved_count,
            "on_track_count": on_track_count,
            "behind_count": behind_count,
            "critical_count": critical_count,
            "total_target_amount": total_target_amount,
            "total_achieved_amount": total_achieved_amount,
            "average_achievement_percentage": percentage(total_achieved_amount, total_target_amount),
        },
    }


def get_manager_store_target(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    store_target = get_store_target_record_for_manager(manager, period_key)
    if not store_target:
        return {
            "period_key": period_key,
            "store_code": manager.get("store_code"),
            "store_name": manager.get("store_name"),
            "target": None,
            "message": "No store target assigned for this period.",
        }
    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "target": {**store_target, "status": get_target_status_from_percentage(float(store_target.get("achievement_percentage") or 0))},
    }


def get_manager_employee_targets(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    team = get_manager_team_users(manager)
    targets = get_employee_target_records_for_manager(manager, period_key)
    target_by_staff_id = {t.get("staff_id"): t for t in targets}
    rows = []
    for emp in team:
        target = target_by_staff_id.get(emp.get("id"))
        rows.append({
            "staff_id": emp.get("id"),
            "employee_code": emp.get("employee_code"),
            "staff_name": emp.get("full_name"),
            "department": emp.get("department"),
            "designation": emp.get("designation"),
            "role_key": emp.get("role_key"),
            "target": target,
            "status": get_target_status_from_percentage(float(target.get("achievement_percentage") or 0)) if target else "no_target",
        })
    rows.sort(key=lambda r: float(r["target"].get("achievement_percentage", 0) if r["target"] else 0), reverse=True)
    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "employees": rows,
    }


def get_manager_employee_target_detail(manager: dict, staff_id: str, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    staff = get_staff_by_id(staff_id)
    ensure_manager_staff_access(manager, staff)
    target = get_staff_target_record(staff, period_key)
    daily_sales = get_staff_daily_sales_records(staff, period_key)
    progress_graph = get_staff_target_progress_graph(staff, period_key)
    actions = get_staff_target_actions(staff, period_key)
    incentive = get_staff_incentive_preview(staff, period_key)
    return {
        "period_key": period_key,
        "staff": {
            "staff_id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "staff_name": staff.get("full_name"),
            "department": staff.get("department"),
            "designation": staff.get("designation"),
            "role_key": staff.get("role_key"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
        },
        "target": target,
        "daily_sales": daily_sales,
        "progress_graph": progress_graph,
        "actions": actions.get("actions", []),
        "incentive": incentive.get("incentive"),
    }


def get_manager_target_leaderboard(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    targets = get_employee_target_records_for_manager(manager, period_key)
    leaderboard = []
    for idx, target in enumerate(targets, start=1):
        achievement = float(target.get("achievement_percentage") or 0)
        leaderboard.append({
            "rank": idx,
            "staff_id": target.get("staff_id"),
            "employee_code": target.get("employee_code"),
            "staff_name": target.get("staff_name"),
            "department": target.get("department"),
            "designation": target.get("designation"),
            "role_key": target.get("role_key"),
            "target_amount": float(target.get("target_amount") or 0),
            "achieved_amount": float(target.get("achieved_amount") or 0),
            "achievement_percentage": achievement,
            "target_orders": int(target.get("target_orders") or 0),
            "achieved_orders": int(target.get("achieved_orders") or 0),
            "status": get_target_status_from_percentage(achievement),
            "incentive_eligible": bool(target.get("incentive_eligible")),
            "incentive_amount": float(target.get("incentive_amount") or 0),
        })
    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "leaderboard": leaderboard,
    }


def get_recommended_target_action(target: dict) -> str:
    achievement = float(target.get("achievement_percentage") or 0)
    shortfall = float(target.get("shortfall_amount") or 0)
    if achievement < 30:
        return f"Urgent coaching required. Shortfall ₹{shortfall:,.0f}."
    if achievement < 60:
        return f"Assign follow-up task and review pending leads. Shortfall ₹{shortfall:,.0f}."
    if achievement < 80:
        return "Monitor daily. Employee can recover with focused selling."
    return "On track. Encourage upselling and premium category conversion."


def get_manager_low_performance_targets(manager: dict, period_key: str | None = None, threshold: float = 60) -> dict:
    period_key = get_target_period_or_current(period_key)
    targets = [
        t for t in get_employee_target_records_for_manager(manager, period_key)
        if float(t.get("achievement_percentage") or 0) < threshold
    ]
    targets.sort(key=lambda t: float(t.get("achievement_percentage") or 0))
    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "threshold": threshold,
        "count": len(targets),
        "employees": [
            {
                **t,
                "status": get_target_status_from_percentage(float(t.get("achievement_percentage") or 0)),
                "recommended_action": get_recommended_target_action(t),
            }
            for t in targets
        ],
    }


def get_manager_target_progress_graph(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    sales = [
        s for s in read_daily_sales()
        if s.get("period_key") == period_key
        and str(s.get("store_code")) == str(manager.get("store_code"))
    ]
    store_target = get_store_target_record_for_manager(manager, period_key)
    store_target_amount = float(store_target.get("target_amount") or 0) if store_target else 0
    sales_by_date: dict[str, dict] = {}
    for sale in sales:
        d = sale.get("sales_date")
        if not d:
            continue
        if d not in sales_by_date:
            sales_by_date[d] = {"date": d, "orders": 0, "amount": 0.0}
        sales_by_date[d]["orders"] += 1
        sales_by_date[d]["amount"] += float(sale.get("order_amount") or 0)
    rows = []
    cumulative_amount = 0.0
    cumulative_orders = 0
    for d in sorted(sales_by_date.keys()):
        row = sales_by_date[d]
        cumulative_amount += row["amount"]
        cumulative_orders += row["orders"]
        rows.append({
            "date": d,
            "daily_amount": round(row["amount"], 2),
            "daily_orders": row["orders"],
            "cumulative_amount": round(cumulative_amount, 2),
            "cumulative_orders": cumulative_orders,
            "store_achievement_percentage": percentage(cumulative_amount, store_target_amount),
        })
    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "store_target_amount": store_target_amount,
        "achieved_amount": round(cumulative_amount, 2),
        "achievement_percentage": percentage(cumulative_amount, store_target_amount),
        "graph": rows,
    }


def get_manager_target_actions(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)
    actions = [
        item for item in read_target_actions()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
    ]
    actions.sort(key=lambda a: a.get("created_at") or "", reverse=True)
    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "actions": actions,
    }


def update_manager_target_action(manager: dict, action_id: str, payload: dict) -> dict:
    actions = read_target_actions()
    idx = next((i for i, a in enumerate(actions) if a.get("id") == action_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Target action not found")
    action = actions[idx]
    if str(action.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This target action does not belong to your store.")
    clean = {k: v for k, v in payload.items() if v is not None}
    actions[idx] = {**action, **clean, "updated_at": now_iso()}
    save_target_actions(actions)
    return actions[idx]


# ── Admin target APIs (Step 60) ───────────────────────────────────────────────

def create_employee_target_snapshot(target: dict) -> None:
    upsert_snapshot(
        staff_id=target.get("staff_id") or "",
        employee_code=target.get("employee_code") or "",
        store_code=target.get("store_code") or "",
        manager_id=target.get("manager_id") or "",
        period_key=target.get("period_key") or "",
        sales_date=today_iso(),
    )


def get_admin_target_dashboard(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    store_targets = [
        item for item in read_store_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
    ]

    employee_targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
    ]

    daily_sales = [
        item for item in read_daily_sales()
        if item.get("period_key") == period_key
    ]

    total_store_target = sum(float(item.get("target_amount") or 0) for item in store_targets)
    total_store_achieved = sum(float(item.get("achieved_amount") or 0) for item in store_targets)

    total_employee_target = sum(float(item.get("target_amount") or 0) for item in employee_targets)
    total_employee_achieved = sum(float(item.get("achieved_amount") or 0) for item in employee_targets)

    achieved_count = len(
        [
            item for item in employee_targets
            if float(item.get("achievement_percentage") or 0) >= 100
        ]
    )

    on_track_count = len(
        [
            item for item in employee_targets
            if 80 <= float(item.get("achievement_percentage") or 0) < 100
        ]
    )

    behind_count = len(
        [
            item for item in employee_targets
            if 60 <= float(item.get("achievement_percentage") or 0) < 80
        ]
    )

    critical_count = len(
        [
            item for item in employee_targets
            if float(item.get("achievement_percentage") or 0) < 60
        ]
    )

    top_store = None
    if store_targets:
        top_store = max(
            store_targets,
            key=lambda item: float(item.get("achievement_percentage") or 0),
        )

    top_employee = None
    if employee_targets:
        top_employee = max(
            employee_targets,
            key=lambda item: float(item.get("achievement_percentage") or 0),
        )

    return {
        "period_key": period_key,
        "overall": {
            "total_store_target": total_store_target,
            "total_store_achieved": total_store_achieved,
            "store_achievement_percentage": percentage(total_store_achieved, total_store_target),

            "total_employee_target": total_employee_target,
            "total_employee_achieved": total_employee_achieved,
            "employee_achievement_percentage": percentage(total_employee_achieved, total_employee_target),

            "total_orders": len(daily_sales),
            "total_sales_amount": sum(float(item.get("order_amount") or 0) for item in daily_sales),

            "stores_count": len(store_targets),
            "employees_with_target": len(employee_targets),

            "achieved_count": achieved_count,
            "on_track_count": on_track_count,
            "behind_count": behind_count,
            "critical_count": critical_count,
        },
        "top_store": {
            "store_code": top_store.get("store_code"),
            "store_name": top_store.get("store_name"),
            "city": top_store.get("city"),
            "zone": top_store.get("zone"),
            "target_amount": top_store.get("target_amount"),
            "achieved_amount": top_store.get("achieved_amount"),
            "achievement_percentage": top_store.get("achievement_percentage"),
        } if top_store else None,
        "top_employee": {
            "staff_id": top_employee.get("staff_id"),
            "employee_code": top_employee.get("employee_code"),
            "staff_name": top_employee.get("staff_name"),
            "store_code": top_employee.get("store_code"),
            "store_name": top_employee.get("store_name"),
            "department": top_employee.get("department"),
            "target_amount": top_employee.get("target_amount"),
            "achieved_amount": top_employee.get("achieved_amount"),
            "achievement_percentage": top_employee.get("achievement_percentage"),
        } if top_employee else None,
    }


def get_admin_store_target_summary(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    store_targets = [
        item for item in read_store_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
    ]

    rows = []

    for target in store_targets:
        achievement = float(target.get("achievement_percentage") or 0)

        rows.append(
            {
                **target,
                "status_label": get_target_status_from_percentage(achievement),
            }
        )

    rows.sort(
        key=lambda item: float(item.get("achievement_percentage") or 0),
        reverse=True,
    )

    return {
        "period_key": period_key,
        "count": len(rows),
        "stores": rows,
    }


def get_admin_employee_target_summary(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
    ]

    rows = []

    for target in targets:
        achievement = float(target.get("achievement_percentage") or 0)

        rows.append(
            {
                **target,
                "status_label": get_target_status_from_percentage(achievement),
            }
        )

    rows.sort(
        key=lambda item: float(item.get("achievement_percentage") or 0),
        reverse=True,
    )

    return {
        "period_key": period_key,
        "count": len(rows),
        "employees": rows,
    }


def get_admin_department_target_summary(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
    ]

    department_map: dict[str, dict] = {}

    for target in targets:
        department = target.get("department") or "UNKNOWN"

        if department not in department_map:
            department_map[department] = {
                "department": department,
                "employee_count": 0,
                "target_amount": 0.0,
                "achieved_amount": 0.0,
                "target_orders": 0,
                "achieved_orders": 0,
            }

        department_map[department]["employee_count"] += 1
        department_map[department]["target_amount"] += float(target.get("target_amount") or 0)
        department_map[department]["achieved_amount"] += float(target.get("achieved_amount") or 0)
        department_map[department]["target_orders"] += int(target.get("target_orders") or 0)
        department_map[department]["achieved_orders"] += int(target.get("achieved_orders") or 0)

    rows = []

    for row in department_map.values():
        rows.append(
            {
                **row,
                "achievement_percentage": percentage(
                    row["achieved_amount"],
                    row["target_amount"],
                ),
                "order_achievement_percentage": percentage(
                    row["achieved_orders"],
                    row["target_orders"],
                ),
            }
        )

    rows.sort(
        key=lambda item: float(item.get("achievement_percentage") or 0),
        reverse=True,
    )

    return {
        "period_key": period_key,
        "departments": rows,
    }


def get_admin_manager_target_summary(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
    ]

    manager_map: dict[str, dict] = {}

    for target in targets:
        manager_id = target.get("manager_id") or "unassigned"

        if manager_id not in manager_map:
            manager_map[manager_id] = {
                "manager_id": manager_id,
                "manager_name": target.get("manager_name"),
                "store_code": target.get("store_code"),
                "store_name": target.get("store_name"),
                "employee_count": 0,
                "target_amount": 0.0,
                "achieved_amount": 0.0,
                "target_orders": 0,
                "achieved_orders": 0,
            }

        manager_map[manager_id]["employee_count"] += 1
        manager_map[manager_id]["target_amount"] += float(target.get("target_amount") or 0)
        manager_map[manager_id]["achieved_amount"] += float(target.get("achieved_amount") or 0)
        manager_map[manager_id]["target_orders"] += int(target.get("target_orders") or 0)
        manager_map[manager_id]["achieved_orders"] += int(target.get("achieved_orders") or 0)

    rows = []

    for row in manager_map.values():
        rows.append(
            {
                **row,
                "achievement_percentage": percentage(row["achieved_amount"], row["target_amount"]),
                "order_achievement_percentage": percentage(row["achieved_orders"], row["target_orders"]),
            }
        )

    rows.sort(
        key=lambda item: float(item.get("achievement_percentage") or 0),
        reverse=True,
    )

    return {
        "period_key": period_key,
        "managers": rows,
    }


def get_admin_target_leaderboard(period_key: str | None = None, limit: int = 50) -> dict:
    period_key = get_target_period_or_current(period_key)

    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
    ]

    targets.sort(
        key=lambda item: float(item.get("achievement_percentage") or 0),
        reverse=True,
    )

    leaderboard = []

    for index, target in enumerate(targets[:limit], start=1):
        achievement = float(target.get("achievement_percentage") or 0)

        leaderboard.append(
            {
                "rank": index,
                **target,
                "status_label": get_target_status_from_percentage(achievement),
            }
        )

    return {
        "period_key": period_key,
        "limit": limit,
        "leaderboard": leaderboard,
    }


def get_admin_low_performance_targets(
    period_key: str | None = None,
    threshold: float = 60,
) -> dict:
    period_key = get_target_period_or_current(period_key)

    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and item.get("status") == "active"
        and float(item.get("achievement_percentage") or 0) < threshold
    ]

    targets.sort(
        key=lambda item: float(item.get("achievement_percentage") or 0)
    )

    return {
        "period_key": period_key,
        "threshold": threshold,
        "count": len(targets),
        "employees": [
            {
                **target,
                "status_label": get_target_status_from_percentage(
                    float(target.get("achievement_percentage") or 0)
                ),
                "recommended_action": get_recommended_target_action(target),
            }
            for target in targets
        ],
    }


def get_admin_target_progress_graph(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    sales = [
        item for item in read_daily_sales()
        if item.get("period_key") == period_key
    ]

    sales_by_date: dict[str, dict] = {}

    for sale in sales:
        sales_date = sale.get("sales_date")

        if not sales_date:
            continue

        if sales_date not in sales_by_date:
            sales_by_date[sales_date] = {
                "date": sales_date,
                "orders": 0,
                "amount": 0.0,
            }

        sales_by_date[sales_date]["orders"] += 1
        sales_by_date[sales_date]["amount"] += float(sale.get("order_amount") or 0)

    dashboard = get_admin_target_dashboard(period_key)
    total_store_target = float(dashboard["overall"]["total_store_target"] or 0)
    total_employee_target = float(dashboard["overall"]["total_employee_target"] or 0)

    rows = []
    cumulative_amount = 0.0
    cumulative_orders = 0

    for sales_date in sorted(sales_by_date.keys()):
        row = sales_by_date[sales_date]
        cumulative_amount += row["amount"]
        cumulative_orders += row["orders"]

        rows.append(
            {
                "date": sales_date,
                "daily_amount": round(row["amount"], 2),
                "daily_orders": row["orders"],
                "cumulative_amount": round(cumulative_amount, 2),
                "cumulative_orders": cumulative_orders,
                "store_achievement_percentage": percentage(cumulative_amount, total_store_target),
                "employee_achievement_percentage": percentage(cumulative_amount, total_employee_target),
            }
        )

    return {
        "period_key": period_key,
        "total_store_target": total_store_target,
        "total_employee_target": total_employee_target,
        "achieved_amount": round(cumulative_amount, 2),
        "achievement_percentage": percentage(cumulative_amount, total_store_target),
        "graph": rows,
    }


def get_admin_daily_sales(
    period_key: str | None = None,
    store_code: str | None = None,
    employee_code: str | None = None,
) -> dict:
    period_key = get_target_period_or_current(period_key)

    sales = [
        item for item in read_daily_sales()
        if item.get("period_key") == period_key
    ]

    if store_code:
        sales = [
            item for item in sales
            if str(item.get("store_code")) == str(store_code)
        ]

    if employee_code:
        sales = [
            item for item in sales
            if str(item.get("employee_code")) == str(employee_code)
        ]

    sales.sort(key=lambda item: item.get("sales_date") or "", reverse=True)

    return {
        "period_key": period_key,
        "store_code": store_code,
        "employee_code": employee_code,
        "summary": {
            "total_orders": len(sales),
            "total_amount": sum(float(item.get("order_amount") or 0) for item in sales),
        },
        "records": sales,
    }


def get_admin_target_actions(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    actions = [
        item for item in read_target_actions()
        if item.get("period_key") == period_key
    ]

    actions.sort(key=lambda item: item.get("created_at") or "", reverse=True)

    return {
        "period_key": period_key,
        "count": len(actions),
        "actions": actions,
    }


def get_admin_store_target_detail(store_code: str, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    store_target = next(
        (
            item for item in read_store_targets()
            if item.get("period_key") == period_key
            and str(item.get("store_code")) == str(store_code)
        ),
        None,
    )

    employee_targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(store_code)
    ]

    daily_sales = [
        item for item in read_daily_sales()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(store_code)
    ]

    actions = [
        item for item in read_target_actions()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(store_code)
    ]

    return {
        "period_key": period_key,
        "store_code": store_code,
        "store_target": store_target,
        "employee_targets": employee_targets,
        "daily_sales": daily_sales,
        "actions": actions,
    }


def get_admin_employee_target_detail(staff_id: str, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    staff = get_staff_by_id(staff_id)

    target = get_staff_target_record(staff, period_key)
    daily_sales = get_staff_daily_sales_records(staff, period_key)
    progress_graph = get_staff_target_progress_graph(staff, period_key)
    actions = get_staff_target_actions(staff, period_key)
    incentive = get_staff_incentive_preview(staff, period_key)

    return {
        "period_key": period_key,
        "staff": {
            "staff_id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "staff_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
            "manager_id": staff.get("manager_id"),
            "manager_name": staff.get("manager_name"),
            "department": staff.get("department"),
            "designation": staff.get("designation"),
            "role_key": staff.get("role_key"),
        },
        "target": target,
        "daily_sales": daily_sales,
        "progress_graph": progress_graph,
        "actions": actions.get("actions", []),
        "incentive": incentive.get("incentive"),
    }


def get_admin_manager_target_detail(manager_id: str, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    manager = next(
        (
            user for user in read_users()
            if user.get("id") == manager_id
            and user.get("role") == "MANAGER"
        ),
        None,
    )

    if not manager:
        raise HTTPException(status_code=404, detail="Manager not found")

    store_code = manager.get("store_code")

    return {
        "period_key": period_key,
        "manager": {
            "id": manager.get("id"),
            "full_name": manager.get("full_name"),
            "store_code": manager.get("store_code"),
            "store_name": manager.get("store_name"),
            "city": manager.get("city"),
            "zone": manager.get("zone"),
        },
        "store_detail": get_admin_store_target_detail(store_code, period_key),
    }


def update_admin_store_target(target_id: str, payload: dict) -> dict:
    targets = read_store_targets()

    index = next(
        (
            i for i, item in enumerate(targets)
            if item.get("id") == target_id
        ),
        None,
    )

    if index is None:
        raise HTTPException(status_code=404, detail="Store target not found")

    clean_payload = {
        key: value
        for key, value in payload.items()
        if value is not None
    }

    current = targets[index]

    target_amount = float(clean_payload.get("target_amount", current.get("target_amount") or 0))
    achieved_amount = float(clean_payload.get("achieved_amount", current.get("achieved_amount") or 0))
    last_month_target = float(clean_payload.get("last_month_target_amount", current.get("last_month_target_amount") or 0))
    last_month_achieved = float(clean_payload.get("last_month_achieved_amount", current.get("last_month_achieved_amount") or 0))

    updated = {
        **current,
        **clean_payload,
        "target_amount": target_amount,
        "achieved_amount": achieved_amount,
        "achievement_percentage": percentage(achieved_amount, target_amount),
        "shortfall_amount": max(target_amount - achieved_amount, 0),
        "last_month_target_amount": last_month_target,
        "last_month_achieved_amount": last_month_achieved,
        "last_month_achievement_percentage": percentage(last_month_achieved, last_month_target),
        "updated_at": now_iso(),
    }

    targets[index] = updated
    save_store_targets(targets)

    return updated


def update_admin_employee_target(target_id: str, payload: dict) -> dict:
    targets = read_employee_targets()

    index = next(
        (
            i for i, item in enumerate(targets)
            if item.get("id") == target_id
        ),
        None,
    )

    if index is None:
        raise HTTPException(status_code=404, detail="Employee target not found")

    clean_payload = {
        key: value
        for key, value in payload.items()
        if value is not None
    }

    current = targets[index]

    target_amount = float(clean_payload.get("target_amount", current.get("target_amount") or 0))
    achieved_amount = float(clean_payload.get("achieved_amount", current.get("achieved_amount") or 0))
    target_orders = int(clean_payload.get("target_orders", current.get("target_orders") or 0))
    achieved_orders = int(clean_payload.get("achieved_orders", current.get("achieved_orders") or 0))

    last_month_target = float(clean_payload.get("last_month_target_amount", current.get("last_month_target_amount") or 0))
    last_month_achieved = float(clean_payload.get("last_month_achieved_amount", current.get("last_month_achieved_amount") or 0))

    achievement_percentage = percentage(achieved_amount, target_amount)

    updated = {
        **current,
        **clean_payload,
        "target_amount": target_amount,
        "achieved_amount": achieved_amount,
        "achievement_percentage": achievement_percentage,
        "shortfall_amount": max(target_amount - achieved_amount, 0),
        "target_orders": target_orders,
        "achieved_orders": achieved_orders,
        "order_achievement_percentage": percentage(achieved_orders, target_orders),
        "last_month_target_amount": last_month_target,
        "last_month_achieved_amount": last_month_achieved,
        "last_month_achievement_percentage": percentage(last_month_achieved, last_month_target),
        "incentive_eligible": clean_payload.get(
            "incentive_eligible",
            achievement_percentage >= 100,
        ),
        "incentive_amount": clean_payload.get(
            "incentive_amount",
            calculate_incentive(achieved_amount, target_amount),
        ),
        "updated_at": now_iso(),
    }

    targets[index] = updated
    save_employee_targets(targets)
    create_employee_target_snapshot(updated)

    return updated


def deactivate_admin_store_target(target_id: str) -> dict:
    return update_admin_store_target(
        target_id,
        {
            "status": "inactive",
        },
    )


def deactivate_admin_employee_target(target_id: str) -> dict:
    return update_admin_employee_target(
        target_id,
        {
            "status": "inactive",
        },
    )
