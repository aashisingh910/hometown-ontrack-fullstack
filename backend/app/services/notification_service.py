from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException

from app.core.json_store import append_item, read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def make_ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def read_users() -> list[dict]:
    return read_json("users.json")


def read_notifications() -> list[dict]:
    return read_json("notifications.json")


def save_notifications(data: list[dict]):
    write_json("notifications.json", data)


def read_tokens() -> list[dict]:
    return read_json("notification_tokens.json")


def save_tokens(data: list[dict]):
    write_json("notification_tokens.json", data)


def read_audit_logs() -> list[dict]:
    return read_json("notification_audit_logs.json")


def save_audit_logs(data: list[dict]):
    write_json("notification_audit_logs.json", data)


def get_user_by_id(user_id: str) -> dict:
    user = next((u for u in read_users() if u.get("id") == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def _log(actor: dict | None, action_type: str, entity_id: str, details: dict | None = None):
    logs = read_audit_logs()
    logs.append({
        "id": f"notif-audit-{entity_id}-{make_ts()}",
        "action_type": action_type,
        "entity_id": entity_id,
        "actor_id": actor.get("id") if actor else None,
        "actor_name": actor.get("full_name") if actor else None,
        "actor_role": actor.get("role") if actor else None,
        "details": details or {},
        "created_at": now_iso(),
    })
    save_audit_logs(logs)


def create_notification(payload: dict, sender: dict | None = None) -> dict:
    recipient = get_user_by_id(payload["recipient_id"])
    notification = append_item(
        "notifications.json",
        {
            "recipient_id": recipient.get("id"),
            "recipient_role": recipient.get("role"),
            "recipient_name": recipient.get("full_name"),
            "store_code": recipient.get("store_code"),
            "store_name": recipient.get("store_name"),
            "sender_id": sender.get("id") if sender else None,
            "sender_role": sender.get("role") if sender else None,
            "sender_name": sender.get("full_name") if sender else "System",
            "notification_type": payload.get("notification_type"),
            "title": payload.get("title"),
            "message": payload.get("message"),
            "priority": payload.get("priority") or "medium",
            "entity_type": payload.get("entity_type"),
            "entity_id": payload.get("entity_id"),
            "deep_link": payload.get("deep_link"),
            # use is_read for compat with existing notifications.json data
            "is_read": False,
            "read_at": None,
            "push_sent": False,
            "push_sent_at": None,
            "status": "active",
        },
        id_prefix="notification",
    )
    try:
        _log(sender, "notification_created", notification["id"], {"type": payload.get("notification_type")})
    except Exception:
        pass
    return notification


def create_bulk_notifications(recipients: list[dict], payload: dict, sender: dict | None = None) -> dict:
    created = []
    for recipient in recipients:
        try:
            created.append(create_notification({**payload, "recipient_id": recipient.get("id")}, sender))
        except Exception:
            pass
    return {"created_count": len(created), "notifications": created}


def register_push_token(user: dict, payload: dict) -> dict:
    tokens = read_tokens()
    token_id = f"push-token-{user.get('id')}-{payload.get('device_id')}"
    record = {
        "id": token_id,
        "user_id": user.get("id"),
        "employee_code": user.get("employee_code"),
        "role": user.get("role"),
        "device_id": payload.get("device_id"),
        "expo_push_token": payload.get("expo_push_token"),
        "platform": payload.get("platform") or "android",
        "status": "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    idx = next((i for i, t in enumerate(tokens) if t.get("id") == token_id), None)
    if idx is None:
        tokens.append(record)
    else:
        record["created_at"] = tokens[idx].get("created_at")
        tokens[idx] = record
    save_tokens(tokens)
    return record


def get_my_notifications(user: dict, unread_only: bool = False, priority: str | None = None) -> dict:
    rows = [n for n in read_notifications() if n.get("recipient_id") == user.get("id") and n.get("status", "active") == "active"]
    if unread_only:
        rows = [n for n in rows if not n.get("is_read")]
    if priority:
        rows = [n for n in rows if n.get("priority") == priority]
    rows.sort(key=lambda n: n.get("created_at") or "", reverse=True)
    return {
        "user_id": user.get("id"),
        "unread_count": sum(1 for n in rows if not n.get("is_read")),
        "count": len(rows),
        "notifications": rows,
    }


def mark_notifications_read(user: dict, notification_ids: list[str]) -> dict:
    notifications = read_notifications()
    updated = []
    for i, n in enumerate(notifications):
        if n.get("id") in notification_ids and n.get("recipient_id") == user.get("id"):
            notifications[i] = {**n, "is_read": True, "read_at": now_iso()}
            updated.append(notifications[i])
    save_notifications(notifications)
    return {"updated_count": len(updated), "notifications": updated}


def mark_all_read(user: dict) -> dict:
    notifications = read_notifications()
    count = 0
    for i, n in enumerate(notifications):
        if n.get("recipient_id") == user.get("id") and not n.get("is_read"):
            notifications[i] = {**n, "is_read": True, "read_at": now_iso()}
            count += 1
    save_notifications(notifications)
    return {"updated_count": count}


def get_admin_notification_summary() -> dict:
    rows = read_notifications()
    return {
        "total_notifications": len(rows),
        "unread": sum(1 for n in rows if not n.get("is_read")),
        "urgent": sum(1 for n in rows if n.get("priority") == "urgent"),
        "high": sum(1 for n in rows if n.get("priority") == "high"),
        "push_sent": sum(1 for n in rows if n.get("push_sent")),
        "by_type": _count_map(rows, "notification_type"),
        "by_role": _count_map(rows, "recipient_role"),
    }


def _count_map(rows: list[dict], key: str) -> dict:
    result: dict[str, int] = {}
    for row in rows:
        v = row.get(key) or "unknown"
        result[v] = result.get(v, 0) + 1
    return result


# ── Module-specific helpers ────────────────────────────────────────────────────

def notify_task_assigned(task: dict, sender: dict | None = None) -> dict:
    return create_notification({
        "recipient_id": task.get("staff_id"),
        "recipient_role": "STAFF",
        "notification_type": "task_assigned",
        "title": "New task assigned",
        "message": task.get("title"),
        "priority": task.get("priority") or "medium",
        "entity_type": "manager_task",
        "entity_id": task.get("id"),
        "deep_link": f"/staff/tasks/my/{task.get('id')}",
    }, sender)


def notify_assignment_assigned(assignment: dict, sender: dict | None = None) -> dict:
    return create_notification({
        "recipient_id": assignment.get("staff_id"),
        "recipient_role": "STAFF",
        "notification_type": "assignment_assigned",
        "title": "New assignment assigned",
        "message": assignment.get("template_title") or assignment.get("title") or "Assignment",
        "priority": assignment.get("priority") or "medium",
        "entity_type": "assignment",
        "entity_id": assignment.get("id"),
        "deep_link": f"/staff/assignments/my/{assignment.get('id')}",
    }, sender)


def notify_checklist_assigned(assignment: dict, sender: dict | None = None) -> dict:
    return create_notification({
        "recipient_id": assignment.get("staff_id"),
        "recipient_role": "STAFF",
        "notification_type": "checklist_assigned",
        "title": "New checklist assigned",
        "message": assignment.get("template_title") or assignment.get("title") or "Checklist",
        "priority": "medium",
        "entity_type": "checklist",
        "entity_id": assignment.get("id"),
        "deep_link": f"/staff/checklists/my/{assignment.get('id')}",
    }, sender)


def notify_coaching_plan(plan: dict, sender: dict | None = None) -> dict:
    return create_notification({
        "recipient_id": plan.get("staff_id"),
        "recipient_role": "STAFF",
        "notification_type": "coaching_plan",
        "title": "New coaching plan created",
        "message": plan.get("coaching_title") or plan.get("title") or "Coaching Plan",
        "priority": plan.get("priority") or "medium",
        "entity_type": "coaching_plan",
        "entity_id": plan.get("id"),
        "deep_link": f"/staff/coaching/my/{plan.get('id')}",
    }, sender)
