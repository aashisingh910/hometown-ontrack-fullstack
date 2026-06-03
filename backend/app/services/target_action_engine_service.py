from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json
from app.services.target_service import (
    get_staff_by_id,
    get_staff_target_record,
    get_target_period_or_current,
    get_target_status_from_percentage,
    read_employee_targets,
)


VALID_ACTION_TYPES = {
    "urgent_coaching",
    "target_recovery",
    "customer_followup",
    "premium_upsell",
    "daily_checkin",
    "product_training",
    "lead_conversion",
    "store_walkin_focus",
    "reward_recognition",
    "manager_review",
}

VALID_PRIORITIES = {"low", "medium", "high", "urgent"}

VALID_STATUSES = {
    "open",
    "acknowledged",
    "in_progress",
    "submitted",
    "completed",
    "reviewed",
    "closed",
    "overdue",
    "cancelled",
}


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def read_actions() -> list[dict]:
    return read_json("target_actions.json")


def save_actions(actions: list[dict]) -> None:
    write_json("target_actions.json", actions)


def ensure_manager_staff_access(manager: dict, staff: dict) -> None:
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(
            status_code=403,
            detail="This employee does not belong to your store.",
        )


def ensure_staff_action_access(staff: dict, action: dict) -> None:
    if (
        action.get("staff_id") != staff.get("id")
        and str(action.get("employee_code")) != str(staff.get("employee_code"))
    ):
        raise HTTPException(
            status_code=403,
            detail="This action does not belong to you.",
        )


def ensure_manager_action_access(manager: dict, action: dict) -> None:
    if str(action.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(
            status_code=403,
            detail="This action does not belong to your store.",
        )


def get_action_by_id(action_id: str) -> dict:
    action = next(
        (item for item in read_actions() if item.get("id") == action_id),
        None,
    )
    if not action:
        raise HTTPException(status_code=404, detail="Target action not found")
    return action


def calculate_action_recommendation(target: dict) -> dict:
    achievement = float(target.get("achievement_percentage") or 0)
    shortfall = float(target.get("shortfall_amount") or 0)
    staff_name = target.get("staff_name") or "Employee"

    if achievement >= 120:
        return {
            "action_type": "reward_recognition",
            "priority": "low",
            "title": f"Recognize {staff_name} as super achiever",
            "description": "Employee has crossed 120% target. Assign recognition badge and share best practices with the team.",
        }

    if achievement >= 100:
        return {
            "action_type": "reward_recognition",
            "priority": "low",
            "title": f"Reward target achievement for {staff_name}",
            "description": "Employee has achieved monthly target. Encourage premium upselling and maintain performance.",
        }

    if achievement >= 80:
        return {
            "action_type": "premium_upsell",
            "priority": "medium",
            "title": f"Push final conversion for {staff_name}",
            "description": "Employee is close to target. Focus on premium upsell, pending leads, and add-on sales.",
        }

    if achievement >= 60:
        return {
            "action_type": "target_recovery",
            "priority": "medium",
            "title": f"Create recovery plan for {staff_name}",
            "description": f"Employee is behind target. Shortfall is ₹{shortfall:,.0f}. Assign daily follow-ups and conversion goals.",
        }

    if achievement >= 30:
        return {
            "action_type": "customer_followup",
            "priority": "high",
            "title": f"Assign customer follow-up task to {staff_name}",
            "description": f"Employee is significantly behind. Shortfall is ₹{shortfall:,.0f}. Focus on pending walk-ins, quotes, and hot leads.",
        }

    return {
        "action_type": "urgent_coaching",
        "priority": "urgent",
        "title": f"Urgent coaching required for {staff_name}",
        "description": f"Achievement is critically low. Shortfall is ₹{shortfall:,.0f}. Manager must conduct 1:1 coaching and daily review.",
    }


def build_action_from_target(
    manager: dict,
    staff: dict,
    target: dict | None,
    payload: dict,
    recommended_by_engine: bool = False,
) -> dict:
    if payload.get("action_type") not in VALID_ACTION_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid action_type. Allowed: {sorted(VALID_ACTION_TYPES)}",
        )

    if payload.get("priority") not in VALID_PRIORITIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid priority. Allowed: {sorted(VALID_PRIORITIES)}",
        )

    stamp = datetime.utcnow().strftime("%Y-%m-%d-%H%M%S%f")

    return {
        "id": f"target-action-{staff.get('employee_code')}-{stamp}",
        "period_key": payload.get("period_key"),

        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),

        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),

        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),

        "department": staff.get("department"),
        "designation": staff.get("designation"),
        "role_key": staff.get("role_key"),

        "action_type": payload.get("action_type"),
        "priority": payload.get("priority"),
        "title": payload.get("title"),
        "description": payload.get("description"),
        "recommended_by_engine": recommended_by_engine,

        "target_amount": float(target.get("target_amount") or 0) if target else 0,
        "achieved_amount": float(target.get("achieved_amount") or 0) if target else 0,
        "achievement_percentage": float(target.get("achievement_percentage") or 0) if target else 0,
        "shortfall_amount": float(target.get("shortfall_amount") or 0) if target else 0,

        "due_date": payload.get("due_date"),

        "status": "open",
        "staff_acknowledged": False,
        "acknowledged_at": None,

        "progress_percentage": 0,
        "staff_progress_note": None,
        "last_progress_at": None,

        "manager_review_status": None,
        "manager_review_note": None,
        "reviewed_at": None,

        "completed_at": None,
        "closed_at": None,

        "created_at": now_iso(),
        "updated_at": now_iso(),
    }


def update_action(action_id: str, update_data: dict) -> dict:
    actions = read_actions()

    index = next(
        (i for i, item in enumerate(actions) if item.get("id") == action_id),
        None,
    )

    if index is None:
        raise HTTPException(status_code=404, detail="Target action not found")

    actions[index] = {**actions[index], **update_data, "updated_at": now_iso()}
    save_actions(actions)

    return actions[index]


def create_manager_target_action(manager: dict, payload: dict) -> dict:
    staff = get_staff_by_id(payload.get("staff_id"))
    ensure_manager_staff_access(manager, staff)

    period_key = get_target_period_or_current(payload.get("period_key"))
    payload["period_key"] = period_key

    target = get_staff_target_record(staff, period_key)

    action = build_action_from_target(
        manager=manager,
        staff=staff,
        target=target,
        payload=payload,
        recommended_by_engine=False,
    )

    actions = read_actions()
    actions.append(action)
    save_actions(actions)

    return action


def list_staff_target_actions(staff: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    actions = [
        item for item in read_actions()
        if item.get("period_key") == period_key
        and (
            item.get("staff_id") == staff.get("id")
            or str(item.get("employee_code")) == str(staff.get("employee_code"))
        )
    ]

    actions.sort(key=lambda item: item.get("created_at") or "", reverse=True)

    return {
        "period_key": period_key,
        "staff": {
            "id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "full_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
        },
        "count": len(actions),
        "actions": actions,
    }


def get_staff_target_action_summary(staff: dict, period_key: str | None = None) -> dict:
    data = list_staff_target_actions(staff, period_key)
    actions = data["actions"]

    return {
        "period_key": data["period_key"],
        "total_actions": len(actions),
        "open": len([item for item in actions if item.get("status") == "open"]),
        "acknowledged": len([item for item in actions if item.get("status") == "acknowledged"]),
        "in_progress": len([item for item in actions if item.get("status") == "in_progress"]),
        "completed": len([item for item in actions if item.get("status") == "completed"]),
        "reviewed": len([item for item in actions if item.get("status") == "reviewed"]),
        "closed": len([item for item in actions if item.get("status") == "closed"]),
        "urgent": len([item for item in actions if item.get("priority") == "urgent"]),
        "high": len([item for item in actions if item.get("priority") == "high"]),
    }


def list_manager_target_actions(manager: dict, period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    actions = [
        item for item in read_actions()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
    ]

    actions.sort(key=lambda item: item.get("created_at") or "", reverse=True)

    return {
        "period_key": period_key,
        "store_code": manager.get("store_code"),
        "count": len(actions),
        "actions": actions,
    }


def get_manager_target_action_summary(manager: dict, period_key: str | None = None) -> dict:
    data = list_manager_target_actions(manager, period_key)
    return summarize_actions(data["actions"], data["period_key"])


def get_manager_action_recommendations(
    manager: dict,
    period_key: str | None = None,
    threshold: float = 80,
) -> dict:
    period_key = get_target_period_or_current(period_key)

    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
        and item.get("status") == "active"
        and float(item.get("achievement_percentage") or 0) < threshold
    ]

    recommendations = []

    for target in targets:
        recommendation = calculate_action_recommendation(target)

        recommendations.append(
            {
                "staff_id": target.get("staff_id"),
                "employee_code": target.get("employee_code"),
                "staff_name": target.get("staff_name"),
                "store_code": target.get("store_code"),
                "department": target.get("department"),
                "role_key": target.get("role_key"),
                "target_amount": target.get("target_amount"),
                "achieved_amount": target.get("achieved_amount"),
                "achievement_percentage": target.get("achievement_percentage"),
                "shortfall_amount": target.get("shortfall_amount"),
                "target_status": get_target_status_from_percentage(
                    float(target.get("achievement_percentage") or 0)
                ),
                "recommended_action": recommendation,
            }
        )

    recommendations.sort(
        key=lambda item: float(item.get("achievement_percentage") or 0)
    )

    return {
        "period_key": period_key,
        "threshold": threshold,
        "count": len(recommendations),
        "recommendations": recommendations,
    }


def update_manager_target_action(manager: dict, action_id: str, payload: dict) -> dict:
    action = get_action_by_id(action_id)
    ensure_manager_action_access(manager, action)

    clean_payload = {key: value for key, value in payload.items() if value is not None}

    if "action_type" in clean_payload and clean_payload["action_type"] not in VALID_ACTION_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid action_type. Allowed: {sorted(VALID_ACTION_TYPES)}",
        )

    if "priority" in clean_payload and clean_payload["priority"] not in VALID_PRIORITIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid priority. Allowed: {sorted(VALID_PRIORITIES)}",
        )

    if "status" in clean_payload and clean_payload["status"] not in VALID_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {sorted(VALID_STATUSES)}",
        )

    return update_action(action_id, clean_payload)


def manager_review_action(manager: dict, action_id: str, payload: dict) -> dict:
    action = get_action_by_id(action_id)
    ensure_manager_action_access(manager, action)

    update_data = {
        "manager_review_status": payload.get("manager_review_status") or "reviewed",
        "manager_review_note": payload.get("manager_review_note"),
        "reviewed_at": now_iso(),
        "status": "closed" if payload.get("close_action") else "reviewed",
        "closed_at": now_iso() if payload.get("close_action") else action.get("closed_at"),
    }

    return update_action(action_id, update_data)


def staff_acknowledge_action(staff: dict, action_id: str) -> dict:
    action = get_action_by_id(action_id)
    ensure_staff_action_access(staff, action)

    if action.get("status") not in ["open"]:
        raise HTTPException(
            status_code=400,
            detail="Only open actions can be acknowledged.",
        )

    return update_action(
        action_id,
        {
            "status": "acknowledged",
            "staff_acknowledged": True,
            "acknowledged_at": now_iso(),
        },
    )


def staff_update_action_progress(staff: dict, action_id: str, payload: dict) -> dict:
    action = get_action_by_id(action_id)
    ensure_staff_action_access(staff, action)

    if action.get("status") in ["closed", "cancelled", "reviewed"]:
        raise HTTPException(
            status_code=400,
            detail="This action can no longer be updated.",
        )

    progress_percentage = int(payload.get("progress_percentage") or 0)
    status = "completed" if progress_percentage >= 100 else "in_progress"

    return update_action(
        action_id,
        {
            "status": status,
            "progress_percentage": progress_percentage,
            "staff_progress_note": payload.get("staff_progress_note"),
            "last_progress_at": now_iso(),
            "completed_at": now_iso() if progress_percentage >= 100 else action.get("completed_at"),
        },
    )


def staff_complete_action(staff: dict, action_id: str) -> dict:
    action = get_action_by_id(action_id)
    ensure_staff_action_access(staff, action)

    if action.get("status") in ["closed", "cancelled", "reviewed"]:
        raise HTTPException(
            status_code=400,
            detail="This action can no longer be completed.",
        )

    return update_action(
        action_id,
        {
            "status": "completed",
            "progress_percentage": 100,
            "completed_at": now_iso(),
        },
    )


def existing_engine_action_for_target(staff_id: str, period_key: str) -> bool:
    return any(
        item.get("staff_id") == staff_id
        and item.get("period_key") == period_key
        and item.get("recommended_by_engine") is True
        and item.get("status") not in ["closed", "cancelled"]
        for item in read_actions()
    )


def generate_low_performance_actions(manager: dict, payload: dict) -> dict:
    period_key = get_target_period_or_current(payload.get("period_key"))
    threshold = float(payload.get("threshold") or 60)
    create_duplicate = bool(payload.get("create_duplicate"))

    targets = [
        item for item in read_employee_targets()
        if item.get("period_key") == period_key
        and str(item.get("store_code")) == str(manager.get("store_code"))
        and item.get("status") == "active"
        and float(item.get("achievement_percentage") or 0) < threshold
    ]

    created = []
    skipped = []
    errors = []

    for target in targets:
        try:
            if not create_duplicate and existing_engine_action_for_target(
                target.get("staff_id"), period_key
            ):
                skipped.append(
                    {
                        "staff_id": target.get("staff_id"),
                        "employee_code": target.get("employee_code"),
                        "reason": "existing_engine_action_found",
                    }
                )
                continue

            staff = get_staff_by_id(target.get("staff_id"))
            ensure_manager_staff_access(manager, staff)

            recommendation = calculate_action_recommendation(target)

            action_payload = {
                "staff_id": staff.get("id"),
                "period_key": period_key,
                "action_type": recommendation["action_type"],
                "priority": recommendation["priority"],
                "title": recommendation["title"],
                "description": recommendation["description"],
                "due_date": payload.get("due_date"),
            }

            action = build_action_from_target(
                manager=manager,
                staff=staff,
                target=target,
                payload=action_payload,
                recommended_by_engine=True,
            )

            actions = read_actions()
            actions.append(action)
            save_actions(actions)

            created.append(action)

        except Exception as exc:
            errors.append(
                {
                    "staff_id": target.get("staff_id"),
                    "employee_code": target.get("employee_code"),
                    "error": str(exc),
                }
            )

    return {
        "period_key": period_key,
        "threshold": threshold,
        "created_count": len(created),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "created": created,
        "skipped": skipped,
        "errors": errors,
    }


def summarize_actions(actions: list[dict], period_key: str) -> dict:
    return {
        "period_key": period_key,
        "total_actions": len(actions),
        "open": len([item for item in actions if item.get("status") == "open"]),
        "acknowledged": len([item for item in actions if item.get("status") == "acknowledged"]),
        "in_progress": len([item for item in actions if item.get("status") == "in_progress"]),
        "completed": len([item for item in actions if item.get("status") == "completed"]),
        "reviewed": len([item for item in actions if item.get("status") == "reviewed"]),
        "closed": len([item for item in actions if item.get("status") == "closed"]),
        "overdue": len([item for item in actions if item.get("status") == "overdue"]),
        "cancelled": len([item for item in actions if item.get("status") == "cancelled"]),
        "urgent": len([item for item in actions if item.get("priority") == "urgent"]),
        "high": len([item for item in actions if item.get("priority") == "high"]),
        "engine_recommended": len([item for item in actions if item.get("recommended_by_engine") is True]),
        "manual": len([item for item in actions if item.get("recommended_by_engine") is not True]),
    }


def list_admin_target_actions(period_key: str | None = None) -> dict:
    period_key = get_target_period_or_current(period_key)

    actions = [
        item for item in read_actions()
        if item.get("period_key") == period_key
    ]

    actions.sort(key=lambda item: item.get("created_at") or "", reverse=True)

    return {
        "period_key": period_key,
        "count": len(actions),
        "actions": actions,
    }


def get_admin_target_action_summary(period_key: str | None = None) -> dict:
    data = list_admin_target_actions(period_key)
    return summarize_actions(data["actions"], data["period_key"])


def get_admin_manager_action_insights(period_key: str | None = None) -> dict:
    data = list_admin_target_actions(period_key)
    actions = data["actions"]

    manager_map: dict[str, dict] = {}

    for action in actions:
        manager_id = action.get("manager_id") or "unassigned"

        if manager_id not in manager_map:
            manager_map[manager_id] = {
                "manager_id": manager_id,
                "manager_name": action.get("manager_name"),
                "store_code": action.get("store_code"),
                "store_name": action.get("store_name"),
                "total_actions": 0,
                "open": 0,
                "completed": 0,
                "closed": 0,
                "urgent": 0,
                "engine_recommended": 0,
            }

        row = manager_map[manager_id]
        row["total_actions"] += 1

        if action.get("status") == "open":
            row["open"] += 1
        if action.get("status") == "completed":
            row["completed"] += 1
        if action.get("status") == "closed":
            row["closed"] += 1
        if action.get("priority") == "urgent":
            row["urgent"] += 1
        if action.get("recommended_by_engine") is True:
            row["engine_recommended"] += 1

    rows = list(manager_map.values())
    rows.sort(key=lambda item: item["total_actions"], reverse=True)

    return {
        "period_key": data["period_key"],
        "managers": rows,
    }


def get_admin_store_action_insights(period_key: str | None = None) -> dict:
    data = list_admin_target_actions(period_key)
    actions = data["actions"]

    store_map: dict[str, dict] = {}

    for action in actions:
        store_code = action.get("store_code") or "unknown"

        if store_code not in store_map:
            store_map[store_code] = {
                "store_code": store_code,
                "store_name": action.get("store_name"),
                "total_actions": 0,
                "open": 0,
                "completed": 0,
                "closed": 0,
                "urgent": 0,
                "high": 0,
            }

        row = store_map[store_code]
        row["total_actions"] += 1

        if action.get("status") == "open":
            row["open"] += 1
        if action.get("status") == "completed":
            row["completed"] += 1
        if action.get("status") == "closed":
            row["closed"] += 1
        if action.get("priority") == "urgent":
            row["urgent"] += 1
        if action.get("priority") == "high":
            row["high"] += 1

    rows = list(store_map.values())
    rows.sort(key=lambda item: item["total_actions"], reverse=True)

    return {
        "period_key": data["period_key"],
        "stores": rows,
    }


def get_admin_employee_action_insights(period_key: str | None = None) -> dict:
    data = list_admin_target_actions(period_key)
    actions = data["actions"]

    employee_map: dict[str, dict] = {}

    for action in actions:
        staff_id = action.get("staff_id") or "unknown"

        if staff_id not in employee_map:
            employee_map[staff_id] = {
                "staff_id": staff_id,
                "employee_code": action.get("employee_code"),
                "staff_name": action.get("staff_name"),
                "store_code": action.get("store_code"),
                "store_name": action.get("store_name"),
                "department": action.get("department"),
                "total_actions": 0,
                "open": 0,
                "completed": 0,
                "closed": 0,
                "urgent": 0,
                "high": 0,
            }

        row = employee_map[staff_id]
        row["total_actions"] += 1

        if action.get("status") == "open":
            row["open"] += 1
        if action.get("status") == "completed":
            row["completed"] += 1
        if action.get("status") == "closed":
            row["closed"] += 1
        if action.get("priority") == "urgent":
            row["urgent"] += 1
        if action.get("priority") == "high":
            row["high"] += 1

    rows = list(employee_map.values())
    rows.sort(key=lambda item: item["total_actions"], reverse=True)

    return {
        "period_key": data["period_key"],
        "employees": rows,
    }
