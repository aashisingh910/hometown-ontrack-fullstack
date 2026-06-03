from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


VALID_REVIEW_STATUS = {"approved", "rejected", "needs_correction"}


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def make_timestamp_id() -> str:
    return datetime.utcnow().strftime("%Y%m%d%H%M%S%f")


def make_slug(value: str) -> str:
    return (
        str(value)
        .lower()
        .replace("&", "and")
        .replace("/", "-")
        .replace("_", "-")
        .replace(" ", "-")
    )


def read_users() -> list[dict]:
    return read_json("users.json")


def read_templates() -> list[dict]:
    return read_json("assignment_templates.json")


def save_templates(data: list[dict]):
    write_json("assignment_templates.json", data)


def read_instances() -> list[dict]:
    return read_json("assignment_instances.json")


def save_instances(data: list[dict]):
    write_json("assignment_instances.json", data)


def read_submissions() -> list[dict]:
    return read_json("assignment_submissions.json")


def save_submissions(data: list[dict]):
    write_json("assignment_submissions.json", data)


def read_reviews() -> list[dict]:
    return read_json("assignment_reviews.json")


def save_reviews(data: list[dict]):
    write_json("assignment_reviews.json", data)


def read_audit_logs() -> list[dict]:
    return read_json("assignment_audit_logs.json")


def save_audit_logs(data: list[dict]):
    write_json("assignment_audit_logs.json", data)


def get_template(template_id: str) -> dict:
    template = next((item for item in read_templates() if item.get("id") == template_id), None)
    if not template:
        raise HTTPException(status_code=404, detail="Assignment template not found")
    return template


def get_instance(assignment_id: str) -> dict:
    instance = next((item for item in read_instances() if item.get("id") == assignment_id), None)
    if not instance:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return instance


def get_staff_by_id(staff_id: str) -> dict:
    staff = next(
        (u for u in read_users() if u.get("id") == staff_id and u.get("role") in ("STAFF", "staff")),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    return staff


def ensure_manager_staff_access(manager: dict, staff: dict):
    if str(manager.get("store_code")) != str(staff.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")


def ensure_manager_assignment_access(manager: dict, assignment: dict):
    if str(manager.get("store_code")) != str(assignment.get("store_code")):
        raise HTTPException(status_code=403, detail="This assignment does not belong to your store.")


def ensure_staff_assignment_access(staff: dict, assignment: dict):
    if (
        assignment.get("staff_id") != staff.get("id")
        and str(assignment.get("employee_code")) != str(staff.get("employee_code"))
    ):
        raise HTTPException(status_code=403, detail="This assignment does not belong to you.")


def log_assignment_action(
    actor: dict | None,
    action_type: str,
    entity_type: str,
    entity_id: str,
    details: dict | None = None,
):
    logs = read_audit_logs()
    record = {
        "id": f"assignment-audit-{entity_type}-{entity_id}-{make_timestamp_id()}",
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


def template_matches_staff(template: dict, staff: dict) -> bool:
    if template.get("status") != "published":
        return False
    role_keys = template.get("role_keys") or []
    departments = template.get("departments") or []
    skill_levels = template.get("skill_levels") or []
    store_codes = template.get("store_codes") or []
    zones = template.get("zones") or []
    if role_keys and staff.get("role_key") not in role_keys:
        return False
    if departments and staff.get("department") not in departments:
        return False
    if skill_levels and staff.get("skill_level") not in skill_levels:
        return False
    if store_codes and str(staff.get("store_code")) not in [str(x) for x in store_codes]:
        return False
    if zones and staff.get("zone") not in zones:
        return False
    return True


def create_template(admin: dict, payload: dict) -> dict:
    templates = read_templates()
    template = {
        "id": f"assignment-template-{make_slug(payload.get('title') or 'template')}-{make_timestamp_id()}",
        "title": payload.get("title"),
        "description": payload.get("description"),
        "assignment_type": payload.get("assignment_type") or "general",
        "difficulty": payload.get("difficulty") or "medium",
        "priority": payload.get("priority") or "medium",
        "role_keys": payload.get("role_keys") or [],
        "departments": payload.get("departments") or [],
        "skill_levels": payload.get("skill_levels") or [],
        "store_codes": payload.get("store_codes") or [],
        "zones": payload.get("zones") or [],
        "requires_file": bool(payload.get("requires_file", False)),
        "requires_photo": bool(payload.get("requires_photo", False)),
        "requires_link": bool(payload.get("requires_link", False)),
        "requires_text_response": bool(payload.get("requires_text_response", True)),
        "max_marks": float(payload.get("max_marks") or 10),
        "pass_marks": float(payload.get("pass_marks") or 6),
        "estimated_minutes": int(payload.get("estimated_minutes") or 20),
        "status": payload.get("status") or "draft",
        "created_by": admin.get("id"),
        "created_by_name": admin.get("full_name"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    templates.append(template)
    save_templates(templates)
    log_assignment_action(admin, "template_created", "template", template["id"], template)
    return template


def update_template(template_id: str, payload: dict, actor: dict | None = None) -> dict:
    templates = read_templates()
    index = next((i for i, item in enumerate(templates) if item.get("id") == template_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Assignment template not found")
    clean = {k: v for k, v in payload.items() if v is not None}
    templates[index] = {**templates[index], **clean, "updated_at": now_iso()}
    save_templates(templates)
    log_assignment_action(actor, "template_updated", "template", template_id, clean)
    return templates[index]


def delete_template(template_id: str, actor: dict | None = None) -> dict:
    return update_template(template_id, {"status": "archived"}, actor)


def publish_template(template_id: str, actor: dict | None = None) -> dict:
    get_template(template_id)
    return update_template(template_id, {"status": "published"}, actor)


def list_admin_templates() -> dict:
    templates = sorted(read_templates(), key=lambda x: x.get("created_at") or "", reverse=True)
    return {"count": len(templates), "templates": templates}


def get_template_detail(template_id: str) -> dict:
    template = get_template(template_id)
    instances = [x for x in read_instances() if x.get("template_id") == template_id]
    return {"template": template, "assigned_count": len(instances), "instances": instances}


def get_manager_templates(manager: dict) -> dict:
    team = [
        u for u in read_users()
        if u.get("role") in ("STAFF", "staff")
        and str(u.get("store_code")) == str(manager.get("store_code"))
    ]
    matching_ids = {t.get("id") for t in read_templates() for s in team if template_matches_staff(t, s)}
    templates = [t for t in read_templates() if t.get("id") in matching_ids]
    return {"store_code": manager.get("store_code"), "count": len(templates), "templates": templates}


def assign_to_staff(manager: dict, payload: dict) -> dict:
    template = get_template(payload.get("template_id"))
    if template.get("status") != "published":
        raise HTTPException(status_code=400, detail="Only published templates can be assigned.")
    staff_ids = payload.get("staff_ids") or []
    if not staff_ids:
        raise HTTPException(status_code=400, detail="Select at least one staff member.")
    assigned_date = payload.get("assigned_date") or today_iso()
    due_date = payload.get("due_date") or assigned_date
    instances = read_instances()
    created, skipped, errors = [], [], []
    for staff_id in staff_ids:
        try:
            staff = get_staff_by_id(staff_id)
            ensure_manager_staff_access(manager, staff)
            if not template_matches_staff(template, staff):
                skipped.append({"staff_id": staff_id, "reason": "template_not_matching_staff_role_department_skill_store"})
                continue
            dup = next(
                (x for x in instances
                 if x.get("template_id") == template.get("id")
                 and x.get("staff_id") == staff.get("id")
                 and x.get("assigned_date") == assigned_date
                 and x.get("status") != "cancelled"),
                None,
            )
            if dup:
                skipped.append({"staff_id": staff_id, "reason": "already_assigned_for_date", "assignment_id": dup.get("id")})
                continue
            instance = {
                "id": f"assignment-{staff.get('employee_code')}-{assigned_date}-{make_timestamp_id()}",
                "template_id": template.get("id"),
                "template_title": template.get("title"),
                "assignment_type": template.get("assignment_type"),
                "priority": template.get("priority"),
                "difficulty": template.get("difficulty"),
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
                "submission_status": "not_submitted",
                "review_status": None,
                "marks_awarded": None,
                "result": None,
                "submitted_at": None,
                "reviewed_at": None,
                "created_at": now_iso(),
                "updated_at": now_iso(),
            }
            instances.append(instance)
            created.append(instance)
        except Exception as exc:
            errors.append({"staff_id": staff_id, "error": str(exc)})
    save_instances(instances)
    log_assignment_action(manager, "assignments_created", "template", template.get("id"), {
        "created_count": len(created), "skipped_count": len(skipped), "error_count": len(errors),
    })
    try:
        from app.services.notification_service import notify_assignment_assigned
        for instance in created:
            notify_assignment_assigned(instance, manager)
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


def get_manager_assigned(manager: dict, status: str | None = None, assigned_date: str | None = None) -> dict:
    rows = [x for x in read_instances() if str(x.get("store_code")) == str(manager.get("store_code"))]
    if status:
        rows = [x for x in rows if x.get("status") == status]
    if assigned_date:
        rows = [x for x in rows if x.get("assigned_date") == assigned_date]
    rows.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    return {"store_code": manager.get("store_code"), "count": len(rows), "assignments": rows}


def get_staff_assignments(staff: dict, status: str | None = None) -> dict:
    rows = [
        x for x in read_instances()
        if x.get("staff_id") == staff.get("id")
        or str(x.get("employee_code")) == str(staff.get("employee_code"))
    ]
    if status:
        rows = [x for x in rows if x.get("status") == status]
    rows.sort(key=lambda x: x.get("due_date") or "", reverse=True)
    return {
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "count": len(rows),
        "assignments": rows,
    }


def get_assignment_detail_for_staff(staff: dict, assignment_id: str) -> dict:
    assignment = get_instance(assignment_id)
    ensure_staff_assignment_access(staff, assignment)
    template = get_template(assignment.get("template_id"))
    submission = next((x for x in read_submissions() if x.get("assignment_id") == assignment_id), None)
    review = next((x for x in read_reviews() if x.get("assignment_id") == assignment_id), None)
    return {"assignment": assignment, "template": template, "submission": submission, "review": review}


def get_assignment_detail_for_manager(manager: dict, assignment_id: str) -> dict:
    assignment = get_instance(assignment_id)
    ensure_manager_assignment_access(manager, assignment)
    template = get_template(assignment.get("template_id"))
    submission = next((x for x in read_submissions() if x.get("assignment_id") == assignment_id), None)
    review = next((x for x in read_reviews() if x.get("assignment_id") == assignment_id), None)
    return {"assignment": assignment, "template": template, "submission": submission, "review": review}


def validate_submission_requirements(template: dict, payload: dict):
    if template.get("requires_text_response") and not payload.get("text_response"):
        raise HTTPException(status_code=400, detail="Text response is required.")
    if template.get("requires_file") and not payload.get("file_url"):
        raise HTTPException(status_code=400, detail="File upload is required.")
    if template.get("requires_photo") and not payload.get("photo_url"):
        raise HTTPException(status_code=400, detail="Photo upload is required.")
    if template.get("requires_link") and not payload.get("link_url"):
        raise HTTPException(status_code=400, detail="Link is required.")


def submit_assignment(staff: dict, assignment_id: str, payload: dict) -> dict:
    assignment = get_instance(assignment_id)
    ensure_staff_assignment_access(staff, assignment)
    template = get_template(assignment.get("template_id"))
    validate_submission_requirements(template, payload)
    submissions = read_submissions()
    existing_idx = next(
        (i for i, x in enumerate(submissions) if x.get("assignment_id") == assignment_id),
        None,
    )
    submission = {
        "id": f"assignment-submission-{assignment_id}",
        "assignment_id": assignment_id,
        "template_id": template.get("id"),
        "template_title": template.get("title"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": assignment.get("store_code"),
        "store_name": assignment.get("store_name"),
        "manager_id": assignment.get("manager_id"),
        "manager_name": assignment.get("manager_name"),
        "text_response": payload.get("text_response"),
        "file_url": payload.get("file_url"),
        "photo_url": payload.get("photo_url"),
        "link_url": payload.get("link_url"),
        "submitted_at": now_iso(),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    if existing_idx is None:
        submissions.append(submission)
    else:
        submission["created_at"] = submissions[existing_idx].get("created_at")
        submissions[existing_idx] = submission
    save_submissions(submissions)
    instances = read_instances()
    idx = next((i for i, x in enumerate(instances) if x.get("id") == assignment_id), None)
    if idx is not None:
        instances[idx] = {
            **instances[idx],
            "status": "submitted",
            "submission_status": "submitted",
            "submitted_at": now_iso(),
            "updated_at": now_iso(),
        }
        save_instances(instances)
    log_assignment_action(staff, "assignment_submitted", "assignment", assignment_id, submission)
    return {"assignment": get_instance(assignment_id), "submission": submission}


def review_assignment(manager: dict, assignment_id: str, payload: dict) -> dict:
    assignment = get_instance(assignment_id)
    ensure_manager_assignment_access(manager, assignment)
    template = get_template(assignment.get("template_id"))
    review_status = payload.get("review_status") or "approved"
    if review_status not in VALID_REVIEW_STATUS:
        raise HTTPException(status_code=400, detail=f"Invalid review_status. Allowed: {sorted(VALID_REVIEW_STATUS)}")
    marks_awarded = payload.get("marks_awarded")
    if marks_awarded is not None:
        marks_awarded = float(marks_awarded)
        if marks_awarded < 0 or marks_awarded > float(template.get("max_marks") or 10):
            raise HTTPException(status_code=400, detail="Marks awarded must be within max_marks.")
    result = None
    if marks_awarded is not None:
        result = "pass" if marks_awarded >= float(template.get("pass_marks") or 0) else "fail"
    reviews = read_reviews()
    review = {
        "id": f"assignment-review-{assignment_id}-{make_timestamp_id()}",
        "assignment_id": assignment_id,
        "template_id": template.get("id"),
        "template_title": template.get("title"),
        "staff_id": assignment.get("staff_id"),
        "employee_code": assignment.get("employee_code"),
        "staff_name": assignment.get("staff_name"),
        "store_code": assignment.get("store_code"),
        "store_name": assignment.get("store_name"),
        "manager_id": manager.get("id"),
        "manager_name": manager.get("full_name"),
        "review_status": review_status,
        "marks_awarded": marks_awarded,
        "max_marks": template.get("max_marks"),
        "pass_marks": template.get("pass_marks"),
        "result": result,
        "manager_remarks": payload.get("manager_remarks"),
        "reviewed_at": now_iso(),
        "created_at": now_iso(),
    }
    reviews.append(review)
    save_reviews(reviews)
    instances = read_instances()
    idx = next((i for i, x in enumerate(instances) if x.get("id") == assignment_id), None)
    if idx is not None:
        final_status = "reviewed"
        if review_status == "rejected":
            final_status = "rejected"
        elif review_status == "needs_correction":
            final_status = "needs_correction"
        instances[idx] = {
            **instances[idx],
            "status": final_status,
            "review_status": review_status,
            "marks_awarded": marks_awarded,
            "result": result,
            "manager_remarks": payload.get("manager_remarks"),
            "reviewed_at": now_iso(),
            "updated_at": now_iso(),
        }
        save_instances(instances)
    log_assignment_action(manager, "assignment_reviewed", "assignment", assignment_id, review)
    return {"assignment": get_instance(assignment_id), "review": review}


def _build_analytics(rows: list[dict], meta: dict) -> dict:
    total = len(rows)
    def cnt(statuses: list[str]) -> int:
        return sum(1 for x in rows if x.get("status") in statuses)
    assigned = cnt(["assigned"])
    submitted = cnt(["submitted"])
    reviewed = cnt(["reviewed"])
    rejected = cnt(["rejected"])
    needs_correction = cnt(["needs_correction"])
    passed = sum(1 for x in rows if x.get("result") == "pass")
    failed = sum(1 for x in rows if x.get("result") == "fail")
    completed = submitted + reviewed + rejected + needs_correction
    return {
        **meta,
        "total_assignments": total,
        "assigned": assigned,
        "submitted": submitted,
        "reviewed": reviewed,
        "rejected": rejected,
        "needs_correction": needs_correction,
        "passed": passed,
        "failed": failed,
        "submission_rate": round(completed / total * 100, 2) if total else 0,
        "review_rate": round((reviewed + rejected + needs_correction) / total * 100, 2) if total else 0,
        "pass_rate": round(passed / (passed + failed) * 100, 2) if (passed + failed) else 0,
    }


def get_manager_analytics(manager: dict) -> dict:
    rows = [x for x in read_instances() if str(x.get("store_code")) == str(manager.get("store_code"))]
    return _build_analytics(rows, {
        "scope": "manager_store",
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
    })


def get_admin_analytics() -> dict:
    rows = read_instances()
    summary = _build_analytics(rows, {"scope": "admin_all"})
    store_map: dict[str, list] = {}
    for x in rows:
        sc = str(x.get("store_code") or "unknown")
        store_map.setdefault(sc, []).append(x)
    summary["stores"] = [
        _build_analytics(items, {"store_code": sc, "store_name": (items[0].get("store_name") if items else None)})
        for sc, items in store_map.items()
    ]
    return summary


def get_admin_submissions() -> dict:
    submissions = sorted(read_submissions(), key=lambda x: x.get("submitted_at") or "", reverse=True)
    return {"count": len(submissions), "submissions": submissions}
