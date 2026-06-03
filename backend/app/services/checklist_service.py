from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


VALID_ITEM_TYPES = {"yes_no", "done_not_done", "rating", "text", "number", "photo_required"}
VALID_REVIEW_STATUS = {"approved", "rejected", "needs_correction"}


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def make_ts() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def make_slug(value: str) -> str:
    return (
        str(value).lower()
        .replace("&", "and").replace("/", "-")
        .replace("_", "-").replace(" ", "-")
    )


def read_templates() -> list[dict]:
    return read_json("checklist_templates.json")


def save_templates(data: list[dict]):
    write_json("checklist_templates.json", data)


def read_items() -> list[dict]:
    return read_json("checklist_items.json")


def save_items(data: list[dict]):
    write_json("checklist_items.json", data)


def read_assignments() -> list[dict]:
    return read_json("checklist_assignments.json")


def save_assignments(data: list[dict]):
    write_json("checklist_assignments.json", data)


def read_submissions() -> list[dict]:
    return read_json("checklist_submissions.json")


def save_submissions(data: list[dict]):
    write_json("checklist_submissions.json", data)


def read_reviews() -> list[dict]:
    return read_json("checklist_reviews.json")


def save_reviews(data: list[dict]):
    write_json("checklist_reviews.json", data)


def read_audit_logs() -> list[dict]:
    return read_json("checklist_audit_logs.json")


def save_audit_logs(data: list[dict]):
    write_json("checklist_audit_logs.json", data)


def read_users() -> list[dict]:
    return read_json("users.json")


def get_template(template_id: str) -> dict:
    t = next((x for x in read_templates() if x.get("id") == template_id), None)
    if not t:
        raise HTTPException(status_code=404, detail="Checklist template not found")
    return t


def get_staff_by_id(staff_id: str) -> dict:
    staff = next(
        (u for u in read_users() if u.get("id") == staff_id and u.get("role") in ("STAFF", "staff")),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail=f"Staff not found: {staff_id}")
    return staff


def ensure_manager_staff_access(manager: dict, staff: dict):
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(status_code=403, detail="Employee does not belong to your store.")


def ensure_manager_assignment_access(manager: dict, assignment: dict):
    if str(manager.get("store_code")) != str(assignment.get("store_code")):
        raise HTTPException(status_code=403, detail="Assignment does not belong to your store.")


def ensure_staff_assignment_access(staff: dict, assignment: dict):
    if assignment.get("staff_id") != staff.get("id") and str(assignment.get("employee_code")) != str(staff.get("employee_code")):
        raise HTTPException(status_code=403, detail="This assignment does not belong to you.")


def get_template_items(template_id: str) -> list[dict]:
    items = [x for x in read_items() if x.get("template_id") == template_id and x.get("status") == "active"]
    return sorted(items, key=lambda x: int(x.get("item_order") or 0))


def log_action(actor: dict | None, action_type: str, entity_type: str, entity_id: str, details: dict | None = None):
    logs = read_audit_logs()
    record = {
        "id": f"clog-{make_ts()}",
        "action_type": action_type,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "actor_id": (actor or {}).get("id"),
        "actor_name": (actor or {}).get("full_name"),
        "actor_role": (actor or {}).get("role"),
        "details": details or {},
        "created_at": now_iso(),
    }
    logs.append(record)
    save_audit_logs(logs)
    return record


# ── Template CRUD ──────────────────────────────────────────────────────────────

def create_template(admin: dict, payload: dict) -> dict:
    templates = read_templates()
    template = {
        "id": f"clt-{make_slug(payload.get('title') or 'checklist')}-{make_ts()}",
        "title": payload.get("title"),
        "description": payload.get("description"),
        "checklist_type": payload.get("checklist_type") or "general",
        "frequency": payload.get("frequency") or "daily",
        "role_keys": payload.get("role_keys") or [],
        "departments": payload.get("departments") or [],
        "store_codes": payload.get("store_codes") or [],
        "zones": payload.get("zones") or [],
        "requires_manager_review": bool(payload.get("requires_manager_review", True)),
        "requires_photo": bool(payload.get("requires_photo", False)),
        "allow_remarks": bool(payload.get("allow_remarks", True)),
        "priority": payload.get("priority") or "medium",
        "estimated_minutes": int(payload.get("estimated_minutes") or 10),
        "status": payload.get("status") or "draft",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    templates.append(template)
    save_templates(templates)
    log_action(admin, "template_created", "template", template["id"])
    return template


def update_template(template_id: str, payload: dict, actor: dict | None = None) -> dict:
    templates = read_templates()
    idx = next((i for i, x in enumerate(templates) if x.get("id") == template_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Checklist template not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    templates[idx] = {**templates[idx], **clean, "updated_at": now_iso()}
    save_templates(templates)
    log_action(actor, "template_updated", "template", template_id, clean)
    return templates[idx]


def delete_template(template_id: str, actor: dict | None = None) -> dict:
    return update_template(template_id, {"status": "archived"}, actor)


def publish_template(template_id: str, actor: dict | None = None) -> dict:
    if not get_template_items(template_id):
        raise HTTPException(status_code=400, detail="Cannot publish template with no active items.")
    return update_template(template_id, {"status": "published"}, actor)


def list_templates() -> list[dict]:
    templates = sorted(read_templates(), key=lambda x: x.get("created_at") or "", reverse=True)
    return [{**t, "items_count": len(get_template_items(t.get("id")))} for t in templates]


def list_templates_enriched() -> list[dict]:
    templates = sorted(read_templates(), key=lambda x: x.get("created_at") or "", reverse=True)
    assignments = read_assignments()

    result = []
    for t in templates:
        tid = t.get("id", "")

        # Item count: inline items array takes priority over checklist_items.json
        inline_items = t.get("items") or []
        if isinstance(inline_items, list):
            item_count = len(inline_items)
        else:
            item_count = len(get_template_items(tid))
        if item_count == 0:
            item_count = len(get_template_items(tid))

        # Compute completion from assignments
        related = [a for a in assignments if a.get("template_id") == tid]
        unique_stores = len({str(a.get("store_code")) for a in related})
        completed = [a for a in related if a.get("status") in ("completed", "approved") or int(a.get("completion_percentage") or 0) >= 100]
        avg_completion = 0
        if related:
            avg_completion = round(sum(int(a.get("completion_percentage") or 0) for a in related) / len(related))

        result.append({
            **t,
            "item_count": item_count,
            "assigned_stores": unique_stores,
            "completion": avg_completion,
        })

    return result


def get_past_completions() -> list[dict]:
    assignments = sorted(
        read_assignments(),
        key=lambda a: a.get("submitted_at") or a.get("assigned_date") or "",
        reverse=True,
    )

    TYPE_MAP = {
        "store_opening": "Store Opening",
        "store_closing": "Store Closing",
        "festive_ready": "Festive Ready",
        "big_event": "Big Event / Anniversary",
        "offers_promotion": "Offers / Promotion",
        "daily_sop": "Daily SOP",
        "safety_compliance": "Safety & Compliance",
    }

    rows = []
    for a in assignments:
        checklist_type = a.get("checklist_type", "")
        display_type = TYPE_MAP.get(checklist_type, checklist_type)
        total = int(a.get("total_items") or len(a.get("items") or []))
        completed = int(a.get("completed_items") or 0)
        pct = int(a.get("completion_percentage") or (round(completed / total * 100) if total else 0))
        rows.append({
            "id": a.get("id", ""),
            "date": str(a.get("assigned_date") or "")[:10],
            "store": a.get("store_name", ""),
            "title": a.get("template_title", ""),
            "type": display_type,
            "completed": completed,
            "total": total,
            "pct": pct,
        })

    return rows


def get_template_detail(template_id: str) -> dict:
    return {"template": get_template(template_id), "items": get_template_items(template_id)}


# ── Item CRUD ──────────────────────────────────────────────────────────────────

def create_template_item(template_id: str, payload: dict, actor: dict | None = None) -> dict:
    get_template(template_id)
    item_type = payload.get("item_type") or "yes_no"
    if item_type not in VALID_ITEM_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid item_type. Allowed: {sorted(VALID_ITEM_TYPES)}")
    items = read_items()
    item = {
        "id": f"cli-{make_ts()}",
        "template_id": template_id,
        "item_text": payload.get("item_text"),
        "item_type": item_type,
        "item_order": int(payload.get("item_order") or 1),
        "is_required": bool(payload.get("is_required", True)),
        "requires_photo": bool(payload.get("requires_photo", False)),
        "allow_remarks": bool(payload.get("allow_remarks", True)),
        "status": payload.get("status") or "active",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    items.append(item)
    save_items(items)
    log_action(actor, "item_created", "item", item["id"])
    return item


def update_template_item(template_id: str, item_id: str, payload: dict, actor: dict | None = None) -> dict:
    items = read_items()
    idx = next((i for i, x in enumerate(items) if x.get("id") == item_id and x.get("template_id") == template_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Checklist item not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    if "item_type" in clean and clean["item_type"] not in VALID_ITEM_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid item_type. Allowed: {sorted(VALID_ITEM_TYPES)}")
    items[idx] = {**items[idx], **clean, "updated_at": now_iso()}
    save_items(items)
    log_action(actor, "item_updated", "item", item_id, clean)
    return items[idx]


def delete_template_item(template_id: str, item_id: str, actor: dict | None = None) -> dict:
    return update_template_item(template_id, item_id, {"status": "inactive"}, actor)


# ── Assignment ─────────────────────────────────────────────────────────────────

def template_matches_staff(template: dict, staff: dict) -> bool:
    if template.get("status") != "published":
        return False
    role_keys = template.get("role_keys") or []
    departments = template.get("departments") or []
    store_codes = template.get("store_codes") or []
    zones = template.get("zones") or []
    if role_keys and staff.get("role_key") not in role_keys:
        return False
    if departments and staff.get("department") not in departments:
        return False
    if store_codes and str(staff.get("store_code")) not in [str(x) for x in store_codes]:
        return False
    if zones and staff.get("zone") not in zones:
        return False
    return True


def get_manager_templates(manager: dict) -> dict:
    team = [u for u in read_users() if u.get("role") in ("STAFF", "staff") and str(u.get("store_code")) == str(manager.get("store_code"))]
    matching_ids = {t.get("id") for t in read_templates() for s in team if template_matches_staff(t, s)}
    templates = [{**t, "items_count": len(get_template_items(t.get("id")))} for t in read_templates() if t.get("id") in matching_ids]
    return {"store_code": manager.get("store_code"), "count": len(templates), "templates": templates}


def assign_checklist(manager: dict, payload: dict) -> dict:
    template = get_template(payload.get("template_id"))
    if template.get("status") != "published":
        raise HTTPException(status_code=400, detail="Only published templates can be assigned.")
    staff_ids = payload.get("staff_ids") or []
    if not staff_ids:
        raise HTTPException(status_code=400, detail="Select at least one staff member.")
    assignments = read_assignments()
    assigned_date = payload.get("assigned_date") or today_iso()
    due_date = payload.get("due_date") or assigned_date
    created, skipped, errors = [], [], []
    for staff_id in staff_ids:
        try:
            staff = get_staff_by_id(staff_id)
            ensure_manager_staff_access(manager, staff)
            if not template_matches_staff(template, staff):
                skipped.append({"staff_id": staff_id, "reason": "template_not_matching_role_department"})
                continue
            dup = next(
                (x for x in assignments
                 if x.get("template_id") == template.get("id")
                 and x.get("staff_id") == staff.get("id")
                 and x.get("assigned_date") == assigned_date
                 and x.get("status") != "cancelled"),
                None,
            )
            if dup:
                skipped.append({"staff_id": staff_id, "reason": "already_assigned", "assignment_id": dup.get("id")})
                continue
            assignment = {
                "id": f"cla-{staff.get('employee_code')}-{assigned_date}-{make_ts()}",
                "template_id": template.get("id"),
                "template_title": template.get("title"),
                "checklist_type": template.get("checklist_type"),
                "staff_id": staff.get("id"),
                "employee_code": staff.get("employee_code"),
                "staff_name": staff.get("full_name"),
                "store_code": staff.get("store_code"),
                "store_name": staff.get("store_name"),
                "manager_id": manager.get("id"),
                "manager_name": manager.get("full_name"),
                "assigned_date": assigned_date,
                "due_date": due_date,
                "status": "assigned",
                "completion_percentage": 0,
                "submitted_at": None,
                "review_status": None,
                "reviewed_at": None,
                "created_at": now_iso(),
                "updated_at": now_iso(),
            }
            assignments.append(assignment)
            created.append(assignment)
        except Exception as exc:
            errors.append({"staff_id": staff_id, "error": str(exc)})
    save_assignments(assignments)
    log_action(manager, "checklist_assigned", "template", template.get("id"), {"created": len(created), "skipped": len(skipped)})
    try:
        from app.services.notification_service import notify_checklist_assigned
        for assignment in created:
            notify_checklist_assigned(assignment, manager)
    except Exception:
        pass
    return {
        "template_id": template.get("id"),
        "created_count": len(created),
        "skipped_count": len(skipped),
        "error_count": len(errors),
        "created": created,
        "skipped": skipped,
        "errors": errors,
    }


def get_assignment(assignment_id: str) -> dict:
    a = next((x for x in read_assignments() if x.get("id") == assignment_id), None)
    if not a:
        raise HTTPException(status_code=404, detail="Checklist assignment not found")
    return a


def get_assignment_detail(assignment_id: str) -> dict:
    assignment = get_assignment(assignment_id)
    template = get_template(assignment.get("template_id"))
    items = get_template_items(template.get("id"))
    submissions = [x for x in read_submissions() if x.get("assignment_id") == assignment_id]
    return {"assignment": assignment, "template": template, "items": items, "submissions": submissions}


def get_manager_assignments(manager: dict, status: str | None = None, assigned_date: str | None = None) -> dict:
    rows = [x for x in read_assignments() if str(x.get("store_code")) == str(manager.get("store_code"))]
    if status:
        rows = [x for x in rows if x.get("status") == status]
    if assigned_date:
        rows = [x for x in rows if x.get("assigned_date") == assigned_date]
    rows.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    return {"store_code": manager.get("store_code"), "count": len(rows), "assignments": rows}


def get_staff_assignments(staff: dict, status: str | None = None, assigned_date: str | None = None) -> dict:
    rows = [
        x for x in read_assignments()
        if x.get("staff_id") == staff.get("id") or str(x.get("employee_code")) == str(staff.get("employee_code"))
    ]
    if status:
        rows = [x for x in rows if x.get("status") == status]
    if assigned_date:
        rows = [x for x in rows if x.get("assigned_date") == assigned_date]
    rows.sort(key=lambda x: x.get("due_date") or "", reverse=True)
    return {"staff_id": staff.get("id"), "employee_code": staff.get("employee_code"), "count": len(rows), "assignments": rows}


# ── Submission ─────────────────────────────────────────────────────────────────

def _validate_item_response(item: dict, response_value, photo_url: str | None):
    if item.get("requires_photo") and not photo_url:
        raise HTTPException(status_code=400, detail=f"Photo required for: {item.get('item_text')}")
    if item.get("item_type") in ("yes_no", "done_not_done"):
        if response_value not in ("yes", "no", "done", "not_done", True, False):
            raise HTTPException(status_code=400, detail=f"Invalid response for: {item.get('item_text')}")
    if item.get("item_type") == "rating":
        try:
            r = float(response_value)
            if not (1 <= r <= 5):
                raise ValueError
        except (ValueError, TypeError):
            raise HTTPException(status_code=400, detail="Rating must be 1–5")


def _upsert_submission(staff: dict, assignment: dict, item: dict, payload: dict) -> dict:
    submissions = read_submissions()
    rv = payload.get("response_value")
    remarks = payload.get("remarks")
    photo_url = payload.get("photo_url")
    _validate_item_response(item, rv, photo_url)
    sub_id = f"cls-{assignment.get('id')}-{item.get('id')}"
    existing_idx = next((i for i, x in enumerate(submissions) if x.get("id") == sub_id), None)
    sub = {
        "id": sub_id,
        "assignment_id": assignment.get("id"),
        "template_id": assignment.get("template_id"),
        "item_id": item.get("id"),
        "item_text": item.get("item_text"),
        "item_type": item.get("item_type"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": assignment.get("store_code"),
        "store_name": assignment.get("store_name"),
        "manager_id": assignment.get("manager_id"),
        "manager_name": assignment.get("manager_name"),
        "response_value": rv,
        "remarks": remarks,
        "photo_url": photo_url,
        "submitted_at": now_iso(),
        "updated_at": now_iso(),
    }
    if existing_idx is None:
        submissions.append(sub)
    else:
        sub["submitted_at"] = submissions[existing_idx].get("submitted_at")
        submissions[existing_idx] = sub
    save_submissions(submissions)
    return sub


def _recalc_completion(assignment_id: str) -> dict:
    assignments = read_assignments()
    idx = next((i for i, x in enumerate(assignments) if x.get("id") == assignment_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    a = assignments[idx]
    required_items = [x for x in get_template_items(a.get("template_id")) if x.get("is_required")]
    submitted_ids = {x.get("item_id") for x in read_submissions() if x.get("assignment_id") == assignment_id}
    total = len(required_items)
    done = sum(1 for x in required_items if x.get("id") in submitted_ids)
    pct = round((done / total) * 100, 2) if total else 100
    status = a.get("status")
    if pct >= 100:
        status = "submitted"
    elif pct > 0:
        status = "in_progress"
    assignments[idx] = {
        **a,
        "completion_percentage": pct,
        "status": status,
        "submitted_at": now_iso() if status == "submitted" and not a.get("submitted_at") else a.get("submitted_at"),
        "updated_at": now_iso(),
    }
    save_assignments(assignments)
    return assignments[idx]


def submit_assignment_item(staff: dict, assignment_id: str, item_id: str, payload: dict) -> dict:
    assignment = get_assignment(assignment_id)
    ensure_staff_assignment_access(staff, assignment)
    item = next((x for x in get_template_items(assignment.get("template_id")) if x.get("id") == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")
    sub = _upsert_submission(staff, assignment, item, payload)
    updated = _recalc_completion(assignment_id)
    log_action(staff, "item_submitted", "assignment", assignment_id, {"item_id": item_id})
    return {"submission": sub, "assignment": updated}


def submit_full_assignment(staff: dict, assignment_id: str, payload: dict) -> dict:
    assignment = get_assignment(assignment_id)
    ensure_staff_assignment_access(staff, assignment)
    item_map = {x.get("id"): x for x in get_template_items(assignment.get("template_id"))}
    submitted = []
    for item_payload in payload.get("items") or []:
        item = item_map.get(item_payload.get("item_id"))
        if item:
            submitted.append(_upsert_submission(staff, assignment, item, item_payload))
    updated = _recalc_completion(assignment_id)
    if payload.get("final_remarks"):
        assignments = read_assignments()
        for a in assignments:
            if a.get("id") == assignment_id:
                a["final_remarks"] = payload.get("final_remarks")
                break
        save_assignments(assignments)
    log_action(staff, "assignment_submitted", "assignment", assignment_id, {"items_submitted": len(submitted)})
    return {"assignment": updated, "submitted_items": submitted}


# ── Review ─────────────────────────────────────────────────────────────────────

def review_assignment(manager: dict, assignment_id: str, payload: dict) -> dict:
    assignment = get_assignment(assignment_id)
    ensure_manager_assignment_access(manager, assignment)
    review_status = payload.get("review_status") or "approved"
    if review_status not in VALID_REVIEW_STATUS:
        raise HTTPException(status_code=400, detail=f"Invalid review_status. Allowed: {sorted(VALID_REVIEW_STATUS)}")
    reviews = read_reviews()
    review = {
        "id": f"clr-{assignment_id}-{make_ts()}",
        "assignment_id": assignment_id,
        "template_id": assignment.get("template_id"),
        "template_title": assignment.get("template_title"),
        "staff_id": assignment.get("staff_id"),
        "employee_code": assignment.get("employee_code"),
        "staff_name": assignment.get("staff_name"),
        "store_code": assignment.get("store_code"),
        "store_name": assignment.get("store_name"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "review_status": review_status,
        "manager_remarks": payload.get("manager_remarks"),
        "reviewed_at": now_iso(),
        "created_at": now_iso(),
    }
    reviews.append(review)
    save_reviews(reviews)
    final_status = "reviewed" if review_status == "approved" else review_status
    assignments = read_assignments()
    for i, a in enumerate(assignments):
        if a.get("id") == assignment_id:
            assignments[i] = {
                **a,
                "status": final_status,
                "review_status": review_status,
                "reviewed_at": now_iso(),
                "manager_remarks": payload.get("manager_remarks"),
                "updated_at": now_iso(),
            }
            break
    save_assignments(assignments)
    log_action(manager, "assignment_reviewed", "assignment", assignment_id, review)
    return {"assignment": next(a for a in assignments if a.get("id") == assignment_id), "review": review}


# ── Compliance ─────────────────────────────────────────────────────────────────

def _build_summary(assignments: list[dict], meta: dict) -> dict:
    total = len(assignments)
    def count(statuses):
        return sum(1 for a in assignments if a.get("status") in statuses)
    submitted = count(["submitted", "reviewed"])
    reviewed = count(["reviewed"])
    rejected = count(["rejected"])
    needs_correction = count(["needs_correction"])
    in_progress = count(["in_progress"])
    assigned = count(["assigned"])
    avg_pct = round(sum(float(a.get("completion_percentage") or 0) for a in assignments) / total, 2) if total else 0
    return {
        **meta,
        "total_assignments": total,
        "assigned": assigned,
        "in_progress": in_progress,
        "submitted": submitted,
        "reviewed": reviewed,
        "rejected": rejected,
        "needs_correction": needs_correction,
        "average_completion_percentage": avg_pct,
        "submission_rate": round((submitted / total) * 100, 2) if total else 0,
        "review_rate": round((reviewed / total) * 100, 2) if total else 0,
    }


def get_manager_compliance_summary(manager: dict) -> dict:
    rows = [a for a in read_assignments() if str(a.get("store_code")) == str(manager.get("store_code"))]
    return _build_summary(rows, {"scope": "store", "store_code": manager.get("store_code"), "store_name": manager.get("store_name")})


def get_admin_compliance_summary() -> dict:
    all_assignments = read_assignments()
    summary = _build_summary(all_assignments, {"scope": "admin_all"})
    store_map: dict[str, list] = {}
    for a in all_assignments:
        sc = str(a.get("store_code") or "unknown")
        store_map.setdefault(sc, []).append(a)
    summary["stores"] = [
        _build_summary(rows, {"store_code": sc, "store_name": rows[0].get("store_name") if rows else None})
        for sc, rows in store_map.items()
    ]
    return summary
