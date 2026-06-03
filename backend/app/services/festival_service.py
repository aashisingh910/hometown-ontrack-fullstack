from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def _now() -> str:
    return datetime.utcnow().isoformat()


def _today() -> date:
    return date.today()


def _ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def _slug(value: str) -> str:
    return str(value).lower().replace(" ", "-").replace("_", "-")


def _read_festivals() -> list[dict]:
    return read_json("indian_festivals.json") or []


def _save_festivals(data: list[dict]) -> None:
    write_json("indian_festivals.json", data)


def _read_templates() -> list[dict]:
    return read_json("festival_readiness_templates.json") or []


def _save_templates(data: list[dict]) -> None:
    write_json("festival_readiness_templates.json", data)


def _read_tasks() -> list[dict]:
    return read_json("festival_readiness_tasks.json") or []


def _save_tasks(data: list[dict]) -> None:
    write_json("festival_readiness_tasks.json", data)


def _read_users() -> list[dict]:
    return read_json("users.json") or []


def _read_stores() -> list[dict]:
    return read_json("stores.json") or []


def _get_festival(festival_id: str) -> dict:
    festival = next((f for f in _read_festivals() if f.get("id") == festival_id), None)
    if not festival:
        raise HTTPException(status_code=404, detail="Festival not found")
    return festival


# ── Admin CRUD ─────────────────────────────────────────────────────────────────

def create_festival(admin: dict, payload: dict) -> dict:
    festivals = _read_festivals()
    festival_id = f"festival-{_slug(payload.get('festival_name', ''))}-{payload.get('festival_date', '')}"
    existing = next((f for f in festivals if f.get("id") == festival_id), None)
    if existing:
        return existing
    festival = {
        "id": festival_id,
        "festival_name": payload.get("festival_name"),
        "festival_date": payload.get("festival_date"),
        "category": payload.get("category") or "national",
        "region": payload.get("region") or "India",
        "applicable_states": payload.get("applicable_states") or [],
        "campaign_theme": payload.get("campaign_theme"),
        "suggested_offer": payload.get("suggested_offer"),
        "readiness_start_days_before": int(payload.get("readiness_start_days_before") or 14),
        "priority": payload.get("priority") or "medium",
        "status": payload.get("status") or "active",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": _now(),
        "updated_at": _now(),
    }
    festivals.append(festival)
    _save_festivals(festivals)
    return festival


def update_festival(festival_id: str, payload: dict) -> dict:
    festivals = _read_festivals()
    idx = next((i for i, f in enumerate(festivals) if f.get("id") == festival_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Festival not found")
    festivals[idx] = {**festivals[idx], **{k: v for k, v in payload.items() if v is not None}, "updated_at": _now()}
    _save_festivals(festivals)
    return festivals[idx]


def delete_festival(festival_id: str) -> dict:
    return update_festival(festival_id, {"status": "inactive"})


def list_festivals() -> dict:
    rows = sorted(_read_festivals(), key=lambda f: f.get("festival_date") or "")
    return {"count": len(rows), "festivals": rows}


def list_upcoming_festivals(days: int = 60) -> dict:
    today = _today()
    till = today + timedelta(days=days)
    rows = []
    for f in _read_festivals():
        if f.get("status") != "active":
            continue
        try:
            fdate = datetime.fromisoformat(f.get("festival_date")).date()
        except Exception:
            continue
        if today <= fdate <= till:
            rows.append({**f, "days_remaining": (fdate - today).days})
    rows.sort(key=lambda f: f.get("festival_date") or "")
    return {"count": len(rows), "festivals": rows}


# ── Readiness templates ────────────────────────────────────────────────────────

def create_readiness_template(festival_id: str, payload: dict) -> dict:
    festival = _get_festival(festival_id)
    templates = _read_templates()
    template = {
        "id": f"readiness-template-{festival_id}-{_ts()}",
        "festival_id": festival_id,
        "festival_name": festival.get("festival_name"),
        "tasks": payload.get("tasks") or [],
        "status": payload.get("status") or "active",
        "created_at": _now(),
        "updated_at": _now(),
    }
    templates.append(template)
    _save_templates(templates)
    return template


def get_readiness_templates(festival_id: str) -> dict:
    templates = [t for t in _read_templates() if t.get("festival_id") == festival_id and t.get("status") == "active"]
    return {"festival_id": festival_id, "templates": templates}


# ── Assign readiness tasks ─────────────────────────────────────────────────────

def _find_staff(store_code: str, role_key: str | None = None) -> dict | None:
    staff = [u for u in _read_users() if u.get("role") == "STAFF" and str(u.get("store_code")) == str(store_code)]
    if role_key:
        match = next((s for s in staff if s.get("role_key") == role_key), None)
        if match:
            return match
    return staff[0] if staff else None


def _find_manager(store_code: str) -> dict | None:
    return next((u for u in _read_users() if u.get("role") == "MANAGER" and str(u.get("store_code")) == str(store_code)), None)


def assign_festival_readiness(festival_id: str, payload: dict, admin: dict) -> dict:
    festival = _get_festival(festival_id)
    templates = [t for t in _read_templates() if t.get("festival_id") == festival_id and t.get("status") == "active"]
    if not templates:
        raise HTTPException(status_code=400, detail="No active readiness template found for this festival.")

    store_codes: list[str] = payload.get("store_codes") or []
    if not store_codes:
        stores = _read_stores()
        store_codes = [str(s.get("store_code")) for s in stores if s.get("store_code")]

    festival_date_obj: date
    try:
        festival_date_obj = datetime.fromisoformat(festival.get("festival_date")).date()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid festival date")

    tasks = _read_tasks()
    created: list[dict] = []

    for sc in store_codes:
        manager = _find_manager(sc)
        for tmpl in templates:
            for task_tmpl in tmpl.get("tasks") or []:
                staff = _find_staff(sc, task_tmpl.get("assigned_to_role"))
                if not staff:
                    continue
                due_date = festival_date_obj - timedelta(days=int(task_tmpl.get("days_before") or 7))
                task: dict = {
                    "id": f"festival-task-{festival_id}-{sc}-{staff.get('employee_code')}-{_ts()}",
                    "festival_id": festival_id,
                    "festival_name": festival.get("festival_name"),
                    "task_title": task_tmpl.get("task_title"),
                    "task_type": task_tmpl.get("task_type") or "festival_preparation",
                    "priority": task_tmpl.get("priority") or festival.get("priority") or "medium",
                    "staff_id": staff.get("id"),
                    "employee_code": staff.get("employee_code"),
                    "staff_name": staff.get("full_name"),
                    "store_code": str(sc),
                    "store_name": staff.get("store_name"),
                    "manager_id": manager.get("id") if manager else staff.get("manager_id"),
                    "manager_name": manager.get("full_name") if manager else staff.get("manager_name"),
                    "due_date": due_date.isoformat(),
                    "status": "assigned",
                    "manager_note": None,
                    "completion_note": None,
                    "proof_url": None,
                    "completed_at": None,
                    "created_by": admin.get("id"),
                    "created_at": _now(),
                    "updated_at": _now(),
                }
                tasks.append(task)
                created.append(task)

    _save_tasks(tasks)
    return {"festival_id": festival_id, "created_count": len(created), "tasks": created}


# ── Manager ────────────────────────────────────────────────────────────────────

def get_readiness_tasks_for_manager(manager: dict) -> dict:
    store_code = str(manager.get("store_code") or "")
    rows = [t for t in _read_tasks() if str(t.get("store_code") or "") == store_code]
    rows.sort(key=lambda t: t.get("due_date") or "")
    return {"store_code": store_code, "count": len(rows), "tasks": rows}


def manager_update_readiness_task(manager: dict, task_id: str, payload: dict) -> dict:
    tasks = _read_tasks()
    idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if str(tasks[idx].get("store_code") or "") != str(manager.get("store_code") or ""):
        raise HTTPException(status_code=403, detail="Task does not belong to your store")
    tasks[idx] = {**tasks[idx], "status": payload.get("status") or tasks[idx].get("status"), "manager_note": payload.get("manager_note"), "updated_at": _now()}
    _save_tasks(tasks)
    return tasks[idx]


# ── Staff ──────────────────────────────────────────────────────────────────────

def get_readiness_tasks_for_staff(staff: dict) -> dict:
    staff_id = staff.get("id")
    emp_code = str(staff.get("employee_code") or "")
    rows = [t for t in _read_tasks() if t.get("staff_id") == staff_id or str(t.get("employee_code") or "") == emp_code]
    rows.sort(key=lambda t: t.get("due_date") or "")
    return {"staff_id": staff_id, "employee_code": emp_code, "count": len(rows), "tasks": rows}


def staff_complete_readiness_task(staff: dict, task_id: str, payload: dict) -> dict:
    tasks = _read_tasks()
    idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if tasks[idx].get("staff_id") != staff.get("id"):
        raise HTTPException(status_code=403, detail="Task does not belong to you")
    tasks[idx] = {**tasks[idx], "status": "completed", "completion_note": payload.get("completion_note"), "proof_url": payload.get("proof_url"), "completed_at": _now(), "updated_at": _now()}
    _save_tasks(tasks)
    return tasks[idx]


# ── Summary ────────────────────────────────────────────────────────────────────

def readiness_summary(store_code: str | None = None) -> dict:
    rows = _read_tasks()
    if store_code:
        rows = [t for t in rows if str(t.get("store_code") or "") == str(store_code)]
    total = len(rows)
    completed = sum(1 for t in rows if t.get("status") == "completed")
    in_progress = sum(1 for t in rows if t.get("status") == "in_progress")
    assigned = sum(1 for t in rows if t.get("status") == "assigned")
    store_map: dict[str, list[dict]] = defaultdict(list)
    for t in rows:
        store_map[str(t.get("store_code") or "")].append(t)
    stores = []
    for sc, stasks in store_map.items():
        st = len(stasks)
        sc_done = sum(1 for t in stasks if t.get("status") == "completed")
        stores.append({"store_code": sc, "store_name": stasks[0].get("store_name") if stasks else None, "total_tasks": st, "completed": sc_done, "readiness_percentage": round((sc_done / st) * 100, 1) if st else 0.0})
    return {"total_tasks": total, "assigned": assigned, "in_progress": in_progress, "completed": completed, "readiness_percentage": round((completed / total) * 100, 1) if total else 0.0, "stores": stores}


# ── Seed 2026 festivals ────────────────────────────────────────────────────────

FESTIVALS_2026 = [
    {"festival_name": "Republic Day", "festival_date": "2026-01-26", "category": "national", "campaign_theme": "Republic Day Home Upgrade Sale", "suggested_offer": "Special furniture and decor deals", "readiness_start_days_before": 10, "priority": "medium"},
    {"festival_name": "Holi", "festival_date": "2026-03-04", "category": "religious", "campaign_theme": "Colour Your Home Festive Sale", "suggested_offer": "Decor and furnishings festive offers", "readiness_start_days_before": 14, "priority": "high"},
    {"festival_name": "Akshaya Tritiya", "festival_date": "2026-04-20", "category": "religious", "campaign_theme": "Auspicious Home Upgrade", "suggested_offer": "Premium furniture purchase offers", "readiness_start_days_before": 14, "priority": "medium"},
    {"festival_name": "Independence Day", "festival_date": "2026-08-15", "category": "national", "campaign_theme": "Freedom to Redesign Your Home", "suggested_offer": "Independence Day sale", "readiness_start_days_before": 14, "priority": "high"},
    {"festival_name": "Ganesh Chaturthi", "festival_date": "2026-09-14", "category": "regional", "campaign_theme": "Festive Home Decor Setup", "suggested_offer": "Decor, lighting and furnishing offers", "readiness_start_days_before": 14, "priority": "high"},
    {"festival_name": "Navratri", "festival_date": "2026-10-11", "category": "religious", "campaign_theme": "Nine Nights of Home Celebration", "suggested_offer": "Festive home makeover deals", "readiness_start_days_before": 21, "priority": "high"},
    {"festival_name": "Dussehra", "festival_date": "2026-10-20", "category": "religious", "campaign_theme": "New Beginnings Home Sale", "suggested_offer": "Furniture and decor festive offers", "readiness_start_days_before": 21, "priority": "high"},
    {"festival_name": "Diwali", "festival_date": "2026-11-08", "category": "religious", "campaign_theme": "Festival of Lights Home Makeover", "suggested_offer": "Up to 50% off on furniture and decor", "readiness_start_days_before": 30, "priority": "urgent"},
    {"festival_name": "Christmas", "festival_date": "2026-12-25", "category": "religious", "campaign_theme": "Christmas Home Celebration", "suggested_offer": "Decor and gifting offers", "readiness_start_days_before": 21, "priority": "medium"},
]


def seed_indian_festivals_2026(admin: dict) -> dict:
    created = [create_festival(admin, {**f, "status": "active"}) for f in FESTIVALS_2026]
    return {"created_count": len(created), "festivals": created}
