"""
Admin Target Control — Head Office target management layer.

Provides command-centre summary, store/staff target CRUD,
change-log tracking, manager/staff notifications, and CSV export.
"""
from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff, get_current_user
from app.core.json_store import read_json, write_json
from app.services.target_service import (
    current_period_key,
    percentage,
    read_employee_targets,
    read_store_targets,
    save_employee_targets,
    save_store_targets,
    now_iso,
)

router = APIRouter(tags=["Admin Target Control"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _safe(v) -> str:
    return str(v) if v is not None else ""


def _fmt_inr(v) -> str:
    try:
        return f"₹{int(float(v)):,}"
    except Exception:
        return "₹0"


def _risk_status(pct: float) -> str:
    if pct >= 120:
        return "Super Achiever"
    if pct >= 100:
        return "Achieved"
    if pct >= 80:
        return "On Track"
    if pct >= 60:
        return "Needs Push"
    return "Critical"


def _save_change_log(entry: dict) -> None:
    logs = read_json("target_change_logs.json")
    logs.append(entry)
    write_json("target_change_logs.json", logs)


def _push_notification(recipient_id: str, recipient_role: str, title: str,
                       message: str, module: str = "TARGET",
                       note: str = "", target_id: str = "") -> None:
    notifications = read_json("notifications.json")
    notif = {
        "id": f"notif-{uuid.uuid4().hex[:12]}",
        "recipient_id": recipient_id,
        "recipient_role": recipient_role,
        "module": module,
        "title": title,
        "message": message,
        "note": note,
        "target_id": target_id,
        "read": False,
        "created_at": now_iso(),
    }
    notifications.append(notif)
    write_json("notifications.json", notifications)


def _get_period_label(period_key: str) -> str:
    try:
        from datetime import date
        y, m = map(int, period_key.split("-"))
        return date(y, m, 1).strftime("%B %Y")
    except Exception:
        return period_key


# ── Command Centre ────────────────────────────────────────────────────────────

@router.get("/admin/targets/command-center")
def admin_target_command_center(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    pk = period_key or current_period_key()

    def _match_period(t: dict) -> bool:
        """Match record by period_key or period_id field."""
        return t.get("period_key") == pk or t.get("period_id") == pk

    def _match_status(t: dict) -> bool:
        """Accept any active/in_progress/seeded status."""
        s = (t.get("status") or "active").lower()
        return s in ("active", "in_progress", "seeded", "completed")

    store_targets = [
        t for t in read_store_targets()
        if _match_period(t) and _match_status(t)
    ]
    if not store_targets:
        # Fallback: try to load all store targets for this period regardless of status
        store_targets = [t for t in read_store_targets() if _match_period(t)]
    if store_code:
        store_targets = [t for t in store_targets if _safe(t.get("store_code") or t.get("site_code")) == store_code]
    if zone:
        store_targets = [t for t in store_targets if (t.get("zone") or "").lower() == zone.lower()]

    emp_targets = [
        t for t in read_employee_targets()
        if _match_period(t) and _match_status(t)
    ]
    if not emp_targets:
        emp_targets = [t for t in read_employee_targets() if _match_period(t)]
    if store_code:
        emp_targets = [t for t in emp_targets if _safe(t.get("store_code") or t.get("site_code")) == store_code]
    if zone:
        emp_targets = [t for t in emp_targets if (t.get("zone") or "").lower() == zone.lower()]
    if department:
        emp_targets = [t for t in emp_targets if (t.get("department") or "").lower() == department.lower()]

    # Normalise field names for store_targets (period_id → period_key, site_code → store_code)
    for t in store_targets:
        if not t.get("period_key") and t.get("period_id"):
            t["period_key"] = t["period_id"]
        if not t.get("store_code") and t.get("site_code"):
            t["store_code"] = t["site_code"]
        if not t.get("manager_name"):
            t["manager_name"] = ""
        if not t.get("city"):
            t["city"] = ""
        if not t.get("zone"):
            t["zone"] = ""
        if not t.get("admin_remark"):
            t["admin_remark"] = ""
        if not t.get("updated_by"):
            t["updated_by"] = "system"
        if not t.get("updated_at"):
            t["updated_at"] = ""

    for t in emp_targets:
        if not t.get("period_key") and t.get("period_id"):
            t["period_key"] = t["period_id"]
        if not t.get("store_code") and t.get("site_code"):
            t["store_code"] = t["site_code"]
        if not t.get("staff_id"):
            t["staff_id"] = t.get("employee_number") or t.get("id") or ""
        if not t.get("staff_name"):
            t["staff_name"] = t.get("employee_name") or ""
        if not t.get("employee_code"):
            t["employee_code"] = t.get("employee_number") or ""
        if not t.get("designation"):
            t["designation"] = t.get("job_title") or t.get("role") or ""
        if not t.get("manager_name"):
            t["manager_name"] = ""
        if not t.get("admin_remark"):
            t["admin_remark"] = ""
        if not t.get("last_update_source"):
            t["last_update_source"] = "IMPORT"
        if not t.get("risk_status"):
            pct = float(t.get("achievement_percentage") or 0)
            t["risk_status"] = "critical" if pct < 60 else "needs_push" if pct < 80 else "on_track"

    total_store_target = sum(float(t.get("target_amount") or 0) for t in store_targets)
    total_store_achieved = sum(float(t.get("achieved_amount") or 0) for t in store_targets)
    total_staff_target = sum(float(t.get("target_amount") or 0) for t in emp_targets)
    total_staff_achieved = sum(float(t.get("achieved_amount") or 0) for t in emp_targets)
    total_achieved = total_store_achieved or total_staff_achieved
    total_target = total_store_target or total_staff_target
    shortfall = max(total_target - total_achieved, 0)
    achievement_pct = round(percentage(total_achieved, total_target), 1)

    achievers = sum(1 for t in emp_targets if float(t.get("achievement_percentage") or 0) >= 100)
    low_performers = sum(1 for t in emp_targets if float(t.get("achievement_percentage") or 0) < 60)
    stores_below_60 = sum(1 for t in store_targets if float(t.get("achievement_percentage") or 0) < 60)
    staff_below_60 = sum(1 for t in emp_targets if float(t.get("achievement_percentage") or 0) < 60)

    notifications = read_json("notifications.json")
    pending_mgr_notif = sum(
        1 for n in notifications
        if not n.get("read") and n.get("module") == "TARGET"
        and n.get("recipient_role") == "MANAGER"
    )

    logs = read_json("target_change_logs.json")
    recent_changes = sorted(logs, key=lambda x: x.get("changed_at", ""), reverse=True)[:10]

    return {
        "period_key": pk,
        "period_label": _get_period_label(pk),
        "summary": {
            "total_store_target": total_store_target,
            "total_staff_target": total_staff_target,
            "total_achieved": total_achieved,
            "shortfall": shortfall,
            "achievement_percentage": achievement_pct,
            "target_achievers": achievers,
            "low_performers": low_performers,
            "stores_below_60": stores_below_60,
            "staff_below_60": staff_below_60,
            "pending_manager_notifications": pending_mgr_notif,
            "store_count": len(store_targets),
            "staff_count": len(emp_targets),
        },
        "store_targets": store_targets,
        "staff_targets": emp_targets,
        "recent_changes": recent_changes,
    }


# ── Store target CRUD ─────────────────────────────────────────────────────────

class StoreTargetUpsertPayload(BaseModel):
    store_code: str
    period_key: str
    target_amount: float
    achieved_amount: Optional[float] = None
    admin_remark: Optional[str] = None
    notify_manager: bool = True


@router.post("/admin/targets/store-plan")
def admin_upsert_store_target(payload: StoreTargetUpsertPayload, admin=Depends(get_current_admin)):
    targets = read_store_targets()
    target_id = f"store-target-{payload.store_code}-{payload.period_key}"
    existing = next((t for t in targets if t.get("id") == target_id), None)

    stores = read_json("stores.json")
    store = next((s for s in stores if _safe(s.get("store_code")) == _safe(payload.store_code)), {})
    users = read_json("users.json")
    manager = next((u for u in users if u.get("role") == "MANAGER" and _safe(u.get("store_code")) == _safe(payload.store_code)), {})

    old_amount = float(existing.get("target_amount") or 0) if existing else 0
    achieved = float(payload.achieved_amount or (existing or {}).get("achieved_amount") or 0)
    target_amt = float(payload.target_amount)

    record = {
        "id": target_id,
        "period_key": payload.period_key,
        "store_code": _safe(payload.store_code),
        "store_name": store.get("store_name", ""),
        "city": store.get("city", ""),
        "zone": store.get("zone", ""),
        "manager_id": manager.get("id", store.get("manager_id", "")),
        "manager_name": manager.get("full_name", store.get("manager_name", "")),
        "target_amount": target_amt,
        "achieved_amount": achieved,
        "achievement_percentage": round(percentage(achieved, target_amt), 1),
        "shortfall_amount": max(target_amt - achieved, 0),
        "admin_remark": payload.admin_remark or "",
        "status": "active",
        "created_by": admin.get("id", "admin"),
        "updated_by": admin.get("id", "admin"),
        "updated_at": now_iso(),
        "created_at": (existing or {}).get("created_at", now_iso()),
    }

    idx = next((i for i, t in enumerate(targets) if t.get("id") == target_id), None)
    if idx is None:
        targets.append(record)
    else:
        targets[idx] = record
    save_store_targets(targets)

    # Change log
    if old_amount != target_amt:
        _save_change_log({
            "id": f"cl-{uuid.uuid4().hex[:10]}",
            "target_id": target_id,
            "target_scope": "STORE",
            "period_key": payload.period_key,
            "store_code": _safe(payload.store_code),
            "store_name": record["store_name"],
            "old_target_amount": old_amount,
            "new_target_amount": target_amt,
            "remark": payload.admin_remark or "",
            "changed_by": admin.get("id", "admin"),
            "changed_by_role": "ADMIN",
            "changed_at": now_iso(),
        })

    # Notify manager
    if payload.notify_manager and record.get("manager_id"):
        period_label = _get_period_label(payload.period_key)
        _push_notification(
            recipient_id=record["manager_id"],
            recipient_role="MANAGER",
            title="Store target updated by Head Office",
            message=f"Your store target for {period_label} has been updated to {_fmt_inr(target_amt)}.",
            note=payload.admin_remark or "",
            target_id=target_id,
        )

    return record


class StoreTargetUpdatePayload(BaseModel):
    target_amount: Optional[float] = None
    achieved_amount: Optional[float] = None
    admin_remark: Optional[str] = None
    notify_manager: bool = True


@router.put("/admin/targets/store-plan/{target_id}")
def admin_update_store_target(target_id: str, payload: StoreTargetUpdatePayload, admin=Depends(get_current_admin)):
    targets = read_store_targets()
    idx = next((i for i, t in enumerate(targets) if t.get("id") == target_id), None)
    if idx is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Store target not found")

    current = targets[idx]
    old_amount = float(current.get("target_amount") or 0)
    target_amt = float(payload.target_amount or old_amount)
    achieved = float(payload.achieved_amount if payload.achieved_amount is not None else current.get("achieved_amount") or 0)

    updated = {
        **current,
        "target_amount": target_amt,
        "achieved_amount": achieved,
        "achievement_percentage": round(percentage(achieved, target_amt), 1),
        "shortfall_amount": max(target_amt - achieved, 0),
        "updated_by": admin.get("id", "admin"),
        "updated_at": now_iso(),
    }
    if payload.admin_remark is not None:
        updated["admin_remark"] = payload.admin_remark

    targets[idx] = updated
    save_store_targets(targets)

    if old_amount != target_amt:
        _save_change_log({
            "id": f"cl-{uuid.uuid4().hex[:10]}",
            "target_id": target_id,
            "target_scope": "STORE",
            "period_key": current.get("period_key", ""),
            "store_code": current.get("store_code", ""),
            "store_name": current.get("store_name", ""),
            "old_target_amount": old_amount,
            "new_target_amount": target_amt,
            "remark": payload.admin_remark or "",
            "changed_by": admin.get("id", "admin"),
            "changed_by_role": "ADMIN",
            "changed_at": now_iso(),
        })

    if payload.notify_manager and current.get("manager_id"):
        period_label = _get_period_label(current.get("period_key", ""))
        _push_notification(
            recipient_id=current["manager_id"],
            recipient_role="MANAGER",
            title="Store target updated by Head Office",
            message=f"Your store target for {period_label} has been updated to {_fmt_inr(target_amt)}.",
            note=payload.admin_remark or "",
            target_id=target_id,
        )

    return updated


# ── Staff target CRUD ─────────────────────────────────────────────────────────

class StaffTargetAdminUpdatePayload(BaseModel):
    target_amount: Optional[float] = None
    achieved_amount: Optional[float] = None
    admin_remark: Optional[str] = None
    notify_staff: bool = True
    notify_manager: bool = True


@router.get("/admin/targets/staff-targets")
def admin_list_staff_targets(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    manager_id: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    pk = period_key or current_period_key()
    all_emp = read_employee_targets()
    targets = [t for t in all_emp if (t.get("period_key") == pk or t.get("period_id") == pk)]
    if not targets:
        targets = all_emp  # fallback: return all if period filter finds nothing
    if store_code:
        targets = [t for t in targets if _safe(t.get("store_code") or t.get("site_code")) == store_code]
    if department:
        targets = [t for t in targets if (t.get("department") or "").lower() == department.lower()]
    if zone:
        targets = [t for t in targets if (t.get("zone") or "").lower() == zone.lower()]
    if manager_id:
        targets = [t for t in targets if t.get("manager_id") == manager_id]
    if status_filter:
        targets = [t for t in targets if _risk_status(float(t.get("achievement_percentage") or 0)).lower() == status_filter.lower()]

    for t in targets:
        t["risk_status"] = _risk_status(float(t.get("achievement_percentage") or 0))
        if not t.get("period_key") and t.get("period_id"):
            t["period_key"] = t["period_id"]
        if not t.get("store_code") and t.get("site_code"):
            t["store_code"] = t["site_code"]
        if not t.get("staff_id"):
            t["staff_id"] = t.get("employee_number") or t.get("id") or ""
        if not t.get("staff_name"):
            t["staff_name"] = t.get("employee_name") or ""
        if not t.get("employee_code"):
            t["employee_code"] = t.get("employee_number") or ""
        if not t.get("designation"):
            t["designation"] = t.get("job_title") or t.get("role") or ""
        if not t.get("manager_name"):
            t["manager_name"] = ""
        if not t.get("admin_remark"):
            t["admin_remark"] = ""
        if not t.get("last_update_source"):
            t["last_update_source"] = "IMPORT"

    targets.sort(key=lambda t: float(t.get("achievement_percentage") or 0))
    return targets


@router.put("/admin/targets/staff/{target_id}/admin-update")
def admin_update_staff_target(
    target_id: str,
    payload: StaffTargetAdminUpdatePayload,
    admin=Depends(get_current_admin),
):
    targets = read_employee_targets()
    idx = next((i for i, t in enumerate(targets) if t.get("id") == target_id), None)
    if idx is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Staff target not found")

    current = targets[idx]
    old_amount = float(current.get("target_amount") or 0)
    target_amt = float(payload.target_amount or old_amount)
    achieved = float(payload.achieved_amount if payload.achieved_amount is not None else current.get("achieved_amount") or 0)
    pct = round(percentage(achieved, target_amt), 1)

    updated = {
        **current,
        "target_amount": target_amt,
        "achieved_amount": achieved,
        "achievement_percentage": pct,
        "shortfall_amount": max(target_amt - achieved, 0),
        "admin_remark": payload.admin_remark or current.get("admin_remark", ""),
        "last_updated_by": admin.get("id", "admin"),
        "last_update_source": "ADMIN_OVERRIDE",
        "updated_at": now_iso(),
        "risk_status": _risk_status(pct),
    }
    targets[idx] = updated
    save_employee_targets(targets)

    if old_amount != target_amt:
        _save_change_log({
            "id": f"cl-{uuid.uuid4().hex[:10]}",
            "target_id": target_id,
            "target_scope": "STAFF",
            "period_key": current.get("period_key", ""),
            "store_code": current.get("store_code", ""),
            "store_name": current.get("store_name", ""),
            "staff_id": current.get("staff_id", ""),
            "staff_name": current.get("staff_name", ""),
            "employee_code": current.get("employee_code", ""),
            "old_target_amount": old_amount,
            "new_target_amount": target_amt,
            "remark": payload.admin_remark or "",
            "changed_by": admin.get("id", "admin"),
            "changed_by_role": "ADMIN",
            "changed_at": now_iso(),
        })

    period_label = _get_period_label(current.get("period_key", ""))
    if payload.notify_staff and current.get("staff_id"):
        _push_notification(
            recipient_id=current["staff_id"],
            recipient_role="STAFF",
            title="Your target has been updated by Head Office",
            message=f"Your target for {period_label} has been updated to {_fmt_inr(target_amt)}.",
            note=payload.admin_remark or "",
            target_id=target_id,
        )
    if payload.notify_manager and current.get("manager_id"):
        _push_notification(
            recipient_id=current["manager_id"],
            recipient_role="MANAGER",
            title=f"{current.get('staff_name','Staff')}'s target updated by Head Office",
            message=f"{current.get('staff_name','Staff')}'s target for {period_label} has been updated to {_fmt_inr(target_amt)}.",
            note=payload.admin_remark or "",
            target_id=target_id,
        )

    return updated


# ── Change logs ───────────────────────────────────────────────────────────────

@router.get("/admin/targets/change-logs")
def admin_target_change_logs(
    period_key: Optional[str] = Query(None),
    scope: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    logs = read_json("target_change_logs.json")
    if period_key:
        logs = [l for l in logs if l.get("period_key") == period_key]
    if scope:
        logs = [l for l in logs if l.get("target_scope", "").upper() == scope.upper()]
    if store_code:
        logs = [l for l in logs if _safe(l.get("store_code")) == store_code]
    return sorted(logs, key=lambda x: x.get("changed_at", ""), reverse=True)


# ── Target notifications for manager/staff ────────────────────────────────────

@router.get("/manager/target/notifications")
def manager_target_notifications(manager=Depends(get_current_manager)):
    notifications = read_json("notifications.json")
    mgr_id = manager.get("id", "")
    my = [n for n in notifications if n.get("recipient_id") == mgr_id and n.get("module") == "TARGET"]
    return sorted(my, key=lambda n: n.get("created_at", ""), reverse=True)


@router.get("/staff/target/notifications")
def staff_target_notifications(staff=Depends(get_current_staff)):
    notifications = read_json("notifications.json")
    staff_id = staff.get("id", "")
    my = [n for n in notifications if n.get("recipient_id") == staff_id and n.get("module") == "TARGET"]
    return sorted(my, key=lambda n: n.get("created_at", ""), reverse=True)


@router.post("/target/notifications/{notif_id}/read")
def mark_notification_read(notif_id: str, current=Depends(get_current_user)):
    notifications = read_json("notifications.json")
    idx = next((i for i, n in enumerate(notifications) if n.get("id") == notif_id), None)
    if idx is not None:
        notifications[idx]["read"] = True
        write_json("notifications.json", notifications)
    return {"success": True}


# ── Sync staff targets ────────────────────────────────────────────────────────

@router.post("/admin/targets/sync-staff")
def admin_sync_staff_targets(
    period_key: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    """Backfill placeholder target records for any staff who have no entry for the given period."""
    from app.core.json_store import read_json
    pk = period_key or current_period_key()
    users = read_json("users.json")
    staff_list = [u for u in users if u.get("role") == "STAFF" and u.get("status") != "inactive"]
    targets = read_employee_targets()
    existing_ids = {t.get("id") for t in targets}
    added = []
    for emp in staff_list:
        employee_code = str(emp.get("employee_code") or "")
        target_id = f"emp-target-{employee_code}-{pk}"
        if target_id in existing_ids:
            continue
        record = {
            "id": target_id,
            "period_key": pk,
            "staff_id": emp.get("id"),
            "employee_code": employee_code,
            "staff_name": emp.get("full_name"),
            "store_id": emp.get("store_id"),
            "store_code": str(emp.get("store_code") or ""),
            "store_name": emp.get("store_name"),
            "manager_id": emp.get("manager_id"),
            "manager_name": emp.get("manager_name"),
            "department": emp.get("department"),
            "designation": emp.get("designation"),
            "role_key": emp.get("role_key"),
            "target_type": "sales_target",
            "target_amount": 0.0,
            "achieved_amount": 0.0,
            "achievement_percentage": 0.0,
            "shortfall_amount": 0.0,
            "target_orders": 0,
            "achieved_orders": 0,
            "order_achievement_percentage": 0.0,
            "last_month_target_amount": 0.0,
            "last_month_achieved_amount": 0.0,
            "last_month_achievement_percentage": 0.0,
            "incentive_eligible": False,
            "incentive_amount": 0.0,
            "status": "active",
            "created_by": "admin",
            "created_at": now_iso(),
            "updated_at": now_iso(),
        }
        targets.append(record)
        existing_ids.add(target_id)
        added.append({"employee_code": employee_code, "staff_name": emp.get("full_name"), "store_code": str(emp.get("store_code") or "")})
    save_employee_targets(targets)
    return {
        "period_key": pk,
        "synced_count": len(added),
        "synced": added,
        "message": f"Synced {len(added)} new staff target record(s) for {pk}.",
    }


# ── Export CSV ────────────────────────────────────────────────────────────────

@router.get("/admin/targets/export-csv")
def admin_export_targets_csv(
    scope: str = Query("store"),
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    pk = period_key or current_period_key()

    if scope == "staff":
        records = [
            t for t in read_employee_targets()
            if t.get("period_key") == pk and t.get("status") == "active"
        ]
        if store_code:
            records = [r for r in records if _safe(r.get("store_code")) == store_code]
        if department:
            records = [r for r in records if (r.get("department") or "").lower() == department.lower()]
        if zone:
            records = [r for r in records if (r.get("zone") or "").lower() == zone.lower()]
        fieldnames = ["Staff Name", "Employee Code", "Store", "Zone", "Department", "Manager",
                      "Period", "Target (₹)", "Achieved (₹)", "Shortfall (₹)", "Achievement %",
                      "Risk Status", "Admin Remark", "Last Updated By"]
        rows = []
        for r in records:
            pct = float(r.get("achievement_percentage") or 0)
            rows.append({
                "Staff Name": r.get("staff_name", ""),
                "Employee Code": r.get("employee_code", ""),
                "Store": r.get("store_name", "") or r.get("store_code", ""),
                "Zone": r.get("zone", ""),
                "Department": r.get("department", ""),
                "Manager": r.get("manager_name", ""),
                "Period": r.get("period_key", ""),
                "Target (₹)": int(float(r.get("target_amount") or 0)),
                "Achieved (₹)": int(float(r.get("achieved_amount") or 0)),
                "Shortfall (₹)": int(float(r.get("shortfall_amount") or 0)),
                "Achievement %": f"{round(pct, 1)}%",
                "Risk Status": _risk_status(pct),
                "Admin Remark": r.get("admin_remark", ""),
                "Last Updated By": r.get("last_updated_by") or r.get("created_by", ""),
            })
    elif scope == "change-logs":
        records = read_json("target_change_logs.json")
        if period_key:
            records = [r for r in records if r.get("period_key") == period_key]
        if store_code:
            records = [r for r in records if _safe(r.get("store_code")) == store_code]
        fieldnames = ["Scope", "Store", "Staff Name", "Period", "Old Target (₹)", "New Target (₹)",
                      "Change Amount", "Remark", "Changed By", "Changed At"]
        rows = []
        for r in sorted(records, key=lambda x: x.get("changed_at", ""), reverse=True):
            old_t = int(float(r.get("old_target_amount") or 0))
            new_t = int(float(r.get("new_target_amount") or 0))
            rows.append({
                "Scope": r.get("target_scope", ""),
                "Store": r.get("store_name", "") or r.get("store_code", ""),
                "Staff Name": r.get("staff_name", ""),
                "Period": r.get("period_key", ""),
                "Old Target (₹)": old_t,
                "New Target (₹)": new_t,
                "Change Amount": new_t - old_t,
                "Remark": r.get("remark", ""),
                "Changed By": r.get("changed_by", ""),
                "Changed At": r.get("changed_at", "")[:16],
            })
    else:
        records = [
            t for t in read_store_targets()
            if t.get("period_key") == pk and t.get("status") == "active"
        ]
        if store_code:
            records = [r for r in records if _safe(r.get("store_code")) == store_code]
        if zone:
            records = [r for r in records if (r.get("zone") or "").lower() == zone.lower()]
        fieldnames = ["Store", "Store Code", "City", "Zone", "Manager",
                      "Period", "Target (₹)", "Achieved (₹)", "Shortfall (₹)", "Achievement %",
                      "Risk Status", "Admin Remark"]
        rows = []
        for r in records:
            pct = float(r.get("achievement_percentage") or 0)
            rows.append({
                "Store": r.get("store_name", "") or r.get("store_code", ""),
                "Store Code": r.get("store_code", ""),
                "City": r.get("city", ""),
                "Zone": r.get("zone", ""),
                "Manager": r.get("manager_name", ""),
                "Period": r.get("period_key", ""),
                "Target (₹)": int(float(r.get("target_amount") or 0)),
                "Achieved (₹)": int(float(r.get("achieved_amount") or 0)),
                "Shortfall (₹)": int(float(r.get("shortfall_amount") or 0)),
                "Achievement %": f"{round(pct, 1)}%",
                "Risk Status": _risk_status(pct),
                "Admin Remark": r.get("admin_remark", ""),
            })

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    output.seek(0)

    from datetime import date
    filename = f"targets_{scope}_{pk}_{date.today().isoformat()}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


