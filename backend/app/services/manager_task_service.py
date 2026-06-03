from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


VALID_PRIORITIES = {"urgent", "high", "medium", "low"}
VALID_STATUSES = {"assigned", "in_progress", "completed", "reviewed", "reopened", "cancelled"}
VALID_REVIEW_STATUSES = {"approved", "rejected", "needs_correction"}

SLA_HOURS = {"urgent": 6, "high": 24, "medium": 72, "low": 168}


def now_dt() -> datetime:
    return datetime.utcnow()


def now_iso() -> str:
    return now_dt().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


# ── Storage helpers ────────────────────────────────────────────────────────────

def read_users() -> list[dict]:
    return read_json("users.json")

def read_tasks() -> list[dict]:
    return read_json("manager_tasks.json")

def save_tasks(d: list[dict]):
    write_json("manager_tasks.json", d)

def read_updates() -> list[dict]:
    return read_json("manager_task_updates.json")

def save_updates(d: list[dict]):
    write_json("manager_task_updates.json", d)

def read_reviews() -> list[dict]:
    return read_json("manager_task_reviews.json")

def save_reviews(d: list[dict]):
    write_json("manager_task_reviews.json", d)

def read_timeline() -> list[dict]:
    return read_json("manager_task_timeline.json")

def save_timeline(d: list[dict]):
    write_json("manager_task_timeline.json", d)

def read_audit_logs() -> list[dict]:
    return read_json("manager_task_audit_logs.json")

def save_audit_logs(d: list[dict]):
    write_json("manager_task_audit_logs.json", d)


# ── Helpers ────────────────────────────────────────────────────────────────────

def get_staff_by_id(staff_id: str) -> dict:
    staff = next(
        (u for u in read_users() if u.get("id") == staff_id and u.get("role") in ("STAFF", "staff")),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    return staff


def get_raw_task(task_id: str) -> dict:
    task = next((t for t in read_tasks() if t.get("id") == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


def get_task(task_id: str) -> dict:
    return enrich_task(get_raw_task(task_id))


def ensure_manager_staff_access(manager: dict, staff: dict):
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")


def ensure_manager_task_access(manager: dict, task: dict):
    if str(task.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This task does not belong to your store.")


def ensure_staff_task_access(staff: dict, task: dict):
    if task.get("staff_id") != staff.get("id") and str(task.get("employee_code")) != str(staff.get("employee_code")):
        raise HTTPException(status_code=403, detail="This task does not belong to you.")


def calculate_sla(priority: str, due_date: str | None = None, due_time: str | None = None) -> dict:
    priority = priority if priority in VALID_PRIORITIES else "medium"
    sla_hours = SLA_HOURS.get(priority, 72)
    if due_date:
        time_part = due_time or "23:59"
        try:
            deadline = datetime.fromisoformat(f"{due_date}T{time_part}:00")
        except Exception:
            deadline = now_dt() + timedelta(hours=sla_hours)
    else:
        deadline = now_dt() + timedelta(hours=sla_hours)
    return {"sla_hours": sla_hours, "sla_deadline": deadline.isoformat()}


def enrich_task(task: dict) -> dict:
    deadline_raw = task.get("sla_deadline")
    is_overdue = False
    overdue_hours = 0.0
    if deadline_raw and task.get("status") not in ("completed", "reviewed", "cancelled"):
        try:
            deadline = datetime.fromisoformat(deadline_raw)
            if now_dt() > deadline:
                is_overdue = True
                overdue_hours = round((now_dt() - deadline).total_seconds() / 3600, 2)
        except Exception:
            pass
    return {**task, "is_overdue": is_overdue, "overdue_hours": overdue_hours}


def add_timeline_event(actor: dict | None, task_id: str, event_type: str, message: str, details: dict | None = None):
    timeline = read_timeline()
    event = {
        "id": f"task-timeline-{task_id}-{ts()}",
        "task_id": task_id,
        "event_type": event_type,
        "message": message,
        "details": details or {},
        "actor_id": actor.get("id") if actor else None,
        "actor_name": actor.get("full_name") if actor else None,
        "actor_role": actor.get("role") if actor else None,
        "created_at": now_iso(),
    }
    timeline.append(event)
    save_timeline(timeline)
    return event


def log_audit(actor: dict | None, action_type: str, task_id: str, details: dict | None = None):
    logs = read_audit_logs()
    logs.append({
        "id": f"task-audit-{task_id}-{ts()}",
        "action_type": action_type,
        "task_id": task_id,
        "actor_id": actor.get("id") if actor else None,
        "actor_name": actor.get("full_name") if actor else None,
        "details": details or {},
        "created_at": now_iso(),
    })
    save_audit_logs(logs)


# ── Manager CRUD ───────────────────────────────────────────────────────────────

def create_manager_task(manager: dict, payload: dict) -> dict:
    staff = get_staff_by_id(payload.get("staff_id"))
    ensure_manager_staff_access(manager, staff)

    priority = payload.get("priority") or "medium"
    if priority not in VALID_PRIORITIES:
        raise HTTPException(status_code=400, detail=f"Invalid priority. Allowed: {sorted(VALID_PRIORITIES)}")

    assigned_date = payload.get("assigned_date") or today_iso()
    due_date = payload.get("due_date") or assigned_date
    due_time = payload.get("due_time")
    sla = calculate_sla(priority, due_date, due_time)

    tasks = read_tasks()
    task = {
        "id": f"manager-task-{staff.get('employee_code')}-{assigned_date}-{ts()}",
        "task_type": payload.get("task_type") or "daily_duty",
        "source_type": payload.get("source_type") or "manual",
        "source_id": payload.get("source_id"),
        "priority": priority,
        "title": payload.get("title"),
        "description": payload.get("description"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "assigned_date": assigned_date,
        "due_date": due_date,
        "due_time": due_time,
        "sla_hours": sla["sla_hours"],
        "sla_deadline": sla["sla_deadline"],
        "is_overdue": False,
        "overdue_hours": 0,
        "is_recurring": bool(payload.get("is_recurring", False)),
        "recurrence": payload.get("recurrence"),
        "proof_required": bool(payload.get("proof_required", False)),
        "completion_note_required": bool(payload.get("completion_note_required", False)),
        "status": "assigned",
        "progress_percentage": 0,
        "staff_note": None,
        "proof_url": None,
        "completion_note": None,
        "review_status": None,
        "manager_remarks": None,
        "rating": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "completed_at": None,
        "reviewed_at": None,
    }
    tasks.append(task)
    save_tasks(tasks)
    add_timeline_event(manager, task["id"], "task_created", f"Task created and assigned to {staff.get('full_name')}.", task)
    log_audit(manager, "task_created", task["id"], task)
    try:
        from app.services.notification_service import notify_task_assigned
        notify_task_assigned(task, manager)
    except Exception:
        pass
    return task


def update_manager_task(manager: dict, task_id: str, payload: dict) -> dict:
    task = get_task(task_id)
    ensure_manager_task_access(manager, task)

    if "priority" in payload and payload["priority"] not in VALID_PRIORITIES:
        raise HTTPException(status_code=400, detail=f"Invalid priority.")
    if "status" in payload and payload["status"] not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status.")

    tasks = read_tasks()
    idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
    updated = {**tasks[idx], **payload, "updated_at": now_iso()}

    if "priority" in payload or "due_date" in payload or "due_time" in payload:
        sla = calculate_sla(updated.get("priority"), updated.get("due_date"), updated.get("due_time"))
        updated["sla_hours"] = sla["sla_hours"]
        updated["sla_deadline"] = sla["sla_deadline"]

    tasks[idx] = updated
    save_tasks(tasks)
    add_timeline_event(manager, task_id, "task_updated", "Task updated by manager.", payload)
    log_audit(manager, "task_updated", task_id, payload)
    return enrich_task(updated)


def list_manager_tasks(manager: dict, status: str | None = None, priority: str | None = None, staff_id: str | None = None) -> dict:
    rows = [enrich_task(t) for t in read_tasks() if str(t.get("store_code")) == str(manager.get("store_code"))]
    if status:
        rows = [r for r in rows if r.get("status") == status]
    if priority:
        rows = [r for r in rows if r.get("priority") == priority]
    if staff_id:
        rows = [r for r in rows if r.get("staff_id") == staff_id]
    rows.sort(key=lambda r: r.get("created_at") or "", reverse=True)
    return {"store_code": manager.get("store_code"), "count": len(rows), "tasks": rows}


def get_manager_task_detail(manager: dict, task_id: str) -> dict:
    task = get_task(task_id)
    ensure_manager_task_access(manager, task)
    updates = [u for u in read_updates() if u.get("task_id") == task_id]
    reviews = [r for r in read_reviews() if r.get("task_id") == task_id]
    tl = sorted([e for e in read_timeline() if e.get("task_id") == task_id], key=lambda x: x.get("created_at") or "")
    return {"task": task, "updates": updates, "reviews": reviews, "timeline": tl}


def manager_review_task(manager: dict, task_id: str, payload: dict) -> dict:
    task = get_task(task_id)
    ensure_manager_task_access(manager, task)

    review_status = payload.get("review_status") or "approved"
    if review_status not in VALID_REVIEW_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid review_status. Allowed: {sorted(VALID_REVIEW_STATUSES)}")

    reviews = read_reviews()
    review = {
        "id": f"task-review-{task_id}-{ts()}",
        "task_id": task_id,
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "review_status": review_status,
        "manager_remarks": payload.get("manager_remarks"),
        "rating": payload.get("rating"),
        "created_at": now_iso(),
    }
    reviews.append(review)
    save_reviews(reviews)

    final_status = "reviewed" if review_status == "approved" else "reopened"
    tasks = read_tasks()
    idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
    tasks[idx] = {
        **tasks[idx],
        "status": final_status,
        "review_status": review_status,
        "manager_remarks": payload.get("manager_remarks"),
        "rating": payload.get("rating"),
        "reviewed_at": now_iso(),
        "updated_at": now_iso(),
        **({"progress_percentage": min(float(tasks[idx].get("progress_percentage") or 0), 80)} if final_status == "reopened" else {}),
    }
    save_tasks(tasks)
    add_timeline_event(manager, task_id, "task_reviewed", f"Manager reviewed: {review_status}.", review)
    log_audit(manager, "task_reviewed", task_id, review)
    return {"task": get_task(task_id), "review": review}


def manager_reopen_task(manager: dict, task_id: str, payload: dict) -> dict:
    task = get_task(task_id)
    ensure_manager_task_access(manager, task)
    tasks = read_tasks()
    idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
    tasks[idx] = {
        **tasks[idx],
        "status": "reopened",
        "progress_percentage": min(float(tasks[idx].get("progress_percentage") or 0), 80),
        "manager_remarks": payload.get("manager_remarks"),
        "updated_at": now_iso(),
    }
    save_tasks(tasks)
    add_timeline_event(manager, task_id, "task_reopened", "Manager reopened the task.", payload)
    return get_task(task_id)


# ── Staff task ops ─────────────────────────────────────────────────────────────

def list_staff_tasks(staff: dict, status: str | None = None, priority: str | None = None) -> dict:
    rows = [
        enrich_task(t) for t in read_tasks()
        if t.get("staff_id") == staff.get("id") or str(t.get("employee_code")) == str(staff.get("employee_code"))
    ]
    if status:
        rows = [r for r in rows if r.get("status") == status]
    if priority:
        rows = [r for r in rows if r.get("priority") == priority]
    rows.sort(key=lambda r: r.get("sla_deadline") or "")
    return {"staff_id": staff.get("id"), "employee_code": staff.get("employee_code"), "count": len(rows), "tasks": rows}


def get_staff_task_detail(staff: dict, task_id: str) -> dict:
    task = get_task(task_id)
    ensure_staff_task_access(staff, task)
    updates = [u for u in read_updates() if u.get("task_id") == task_id]
    reviews = [r for r in read_reviews() if r.get("task_id") == task_id]
    tl = sorted([e for e in read_timeline() if e.get("task_id") == task_id], key=lambda x: x.get("created_at") or "")
    return {"task": task, "updates": updates, "reviews": reviews, "timeline": tl}


def staff_update_task(staff: dict, task_id: str, payload: dict) -> dict:
    task = get_task(task_id)
    ensure_staff_task_access(staff, task)
    if task.get("status") in ("reviewed", "cancelled"):
        raise HTTPException(status_code=400, detail="This task can no longer be updated.")

    progress = float(payload.get("progress_percentage") or 0)
    updates = read_updates()
    update = {
        "id": f"task-update-{task_id}-{ts()}",
        "task_id": task_id,
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "progress_percentage": progress,
        "staff_note": payload.get("staff_note"),
        "proof_url": payload.get("proof_url"),
        "created_at": now_iso(),
    }
    updates.append(update)
    save_updates(updates)

    tasks = read_tasks()
    idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
    new_status = "in_progress" if progress < 100 else "completed"
    tasks[idx] = {
        **tasks[idx],
        "status": new_status,
        "progress_percentage": progress,
        "staff_note": payload.get("staff_note") or tasks[idx].get("staff_note"),
        "proof_url": payload.get("proof_url") or tasks[idx].get("proof_url"),
        "completed_at": now_iso() if progress >= 100 else tasks[idx].get("completed_at"),
        "updated_at": now_iso(),
    }
    save_tasks(tasks)
    add_timeline_event(staff, task_id, "task_progress_updated", f"Progress updated to {progress}%.", update)
    log_audit(staff, "task_progress_updated", task_id, update)
    return {"task": get_task(task_id), "update": update}


def staff_complete_task(staff: dict, task_id: str, payload: dict) -> dict:
    task = get_task(task_id)
    ensure_staff_task_access(staff, task)

    if task.get("proof_required") and not payload.get("proof_url"):
        raise HTTPException(status_code=400, detail="Proof URL is required to complete this task.")
    if task.get("completion_note_required") and not payload.get("completion_note"):
        raise HTTPException(status_code=400, detail="Completion note is required to complete this task.")

    tasks = read_tasks()
    idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
    tasks[idx] = {
        **tasks[idx],
        "status": "completed",
        "progress_percentage": 100,
        "completion_note": payload.get("completion_note"),
        "proof_url": payload.get("proof_url") or tasks[idx].get("proof_url"),
        "completed_at": now_iso(),
        "updated_at": now_iso(),
    }
    save_tasks(tasks)
    add_timeline_event(staff, task_id, "task_completed", "Staff marked task as completed.", payload)
    log_audit(staff, "task_completed", task_id, payload)
    return get_task(task_id)


# ── Analytics helpers ──────────────────────────────────────────────────────────

def build_analytics(rows: list[dict], meta: dict) -> dict:
    rows = [enrich_task(r) for r in rows]
    total = len(rows)
    completed = sum(1 for r in rows if r.get("status") == "completed")
    reviewed = sum(1 for r in rows if r.get("status") == "reviewed")
    overdue = sum(1 for r in rows if r.get("is_overdue"))
    return {
        **meta,
        "total_tasks": total,
        "assigned": sum(1 for r in rows if r.get("status") == "assigned"),
        "in_progress": sum(1 for r in rows if r.get("status") == "in_progress"),
        "completed": completed,
        "reviewed": reviewed,
        "reopened": sum(1 for r in rows if r.get("status") == "reopened"),
        "overdue": overdue,
        "urgent": sum(1 for r in rows if r.get("priority") == "urgent"),
        "high_priority": sum(1 for r in rows if r.get("priority") == "high"),
        "completion_rate": round((completed + reviewed) / total * 100, 2) if total else 0,
        "review_rate": round(reviewed / total * 100, 2) if total else 0,
        "overdue_rate": round(overdue / total * 100, 2) if total else 0,
    }


# ── Manager analytics ──────────────────────────────────────────────────────────

def get_manager_task_analytics(manager: dict) -> dict:
    rows = [t for t in read_tasks() if str(t.get("store_code")) == str(manager.get("store_code"))]
    return build_analytics(rows, {"scope": "manager_store", "store_code": manager.get("store_code"), "store_name": manager.get("store_name")})


def get_manager_workload(manager: dict) -> dict:
    rows = [enrich_task(t) for t in read_tasks() if str(t.get("store_code")) == str(manager.get("store_code"))]
    workload: dict[str, list] = defaultdict(list)
    for r in rows:
        workload[r.get("staff_id", "")].append(r)
    staff_rows = []
    for sid, tasks in workload.items():
        staff_rows.append({
            "staff_id": sid,
            "employee_code": tasks[0].get("employee_code"),
            "staff_name": tasks[0].get("staff_name"),
            **build_analytics(tasks, {}),
        })
    staff_rows.sort(key=lambda x: x.get("total_tasks") or 0, reverse=True)
    return {"store_code": manager.get("store_code"), "staff_workload": staff_rows}


def get_manager_overdue_tasks(manager: dict) -> dict:
    rows = [enrich_task(t) for t in read_tasks() if str(t.get("store_code")) == str(manager.get("store_code"))]
    overdue = sorted([r for r in rows if r.get("is_overdue")], key=lambda x: x.get("overdue_hours") or 0, reverse=True)
    return {"store_code": manager.get("store_code"), "count": len(overdue), "tasks": overdue}


# ── Admin analytics ────────────────────────────────────────────────────────────

def get_admin_task_analytics() -> dict:
    return build_analytics(read_tasks(), {"scope": "admin_all"})


def get_admin_workload() -> dict:
    rows = [enrich_task(t) for t in read_tasks()]
    workload: dict[str, list] = defaultdict(list)
    for r in rows:
        workload[r.get("staff_id", "")].append(r)
    staff_rows = []
    for sid, tasks in workload.items():
        staff_rows.append({
            "staff_id": sid,
            "employee_code": tasks[0].get("employee_code"),
            "staff_name": tasks[0].get("staff_name"),
            "store_code": tasks[0].get("store_code"),
            "store_name": tasks[0].get("store_name"),
            **build_analytics(tasks, {}),
        })
    staff_rows.sort(key=lambda x: x.get("total_tasks") or 0, reverse=True)
    return {"staff_workload": staff_rows}


def get_admin_overdue_tasks() -> dict:
    rows = [enrich_task(t) for t in read_tasks()]
    overdue = sorted([r for r in rows if r.get("is_overdue")], key=lambda x: x.get("overdue_hours") or 0, reverse=True)
    return {"count": len(overdue), "tasks": overdue}


def list_admin_tasks(status: str | None = None, store_code: str | None = None, manager_id: str | None = None) -> dict:
    rows = [enrich_task(t) for t in read_tasks()]
    if status:
        rows = [r for r in rows if r.get("status") == status]
    if store_code:
        rows = [r for r in rows if str(r.get("store_code")) == str(store_code)]
    if manager_id:
        rows = [r for r in rows if r.get("manager_id") == manager_id]
    rows.sort(key=lambda r: r.get("created_at") or "", reverse=True)
    return {"count": len(rows), "tasks": rows}


def get_admin_manager_insights() -> dict:
    rows = read_tasks()
    mgr_map: dict[str, list] = defaultdict(list)
    for t in rows:
        mgr_map[t.get("manager_id", "unknown")].append(t)
    managers = []
    for mid, tasks in mgr_map.items():
        managers.append({
            "manager_id": mid,
            "manager_name": tasks[0].get("manager_name"),
            "store_code": tasks[0].get("store_code"),
            "store_name": tasks[0].get("store_name"),
            **build_analytics(tasks, {}),
        })
    managers.sort(key=lambda x: x.get("total_tasks") or 0, reverse=True)
    return {"manager_count": len(managers), "managers": managers}


def get_admin_store_insights() -> dict:
    rows = read_tasks()
    store_map: dict[str, list] = defaultdict(list)
    for t in rows:
        store_map[str(t.get("store_code", "unknown"))].append(t)
    stores = []
    for sc, tasks in store_map.items():
        stores.append({
            "store_code": sc,
            "store_name": tasks[0].get("store_name"),
            **build_analytics(tasks, {}),
        })
    stores.sort(key=lambda x: x.get("overdue_rate") or 0, reverse=True)
    return {"store_count": len(stores), "stores": stores}
