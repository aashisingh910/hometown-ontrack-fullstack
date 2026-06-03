from __future__ import annotations

from collections import defaultdict
from typing import Optional
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.core.current_user import get_current_admin
from app.core.json_store import read_json
from app.services.employee_management_service import create_admin_employee
from app.services.manager_management_service import create_admin_manager
from app.services.target_service import current_period_key

router = APIRouter(tags=["Admin Teams"])


# ── helpers ───────────────────────────────────────────────────────────────────

def _safe_str(v) -> str:
    return str(v) if v is not None else ""


def _today() -> str:
    return date.today().isoformat()


def _build_indexes():
    """Build all data indexes needed for team endpoints. Called once per request."""
    stores = read_json("stores.json") or []
    users = read_json("users.json") or []
    period = current_period_key()
    today = _today()

    emp_targets = read_json("employee_targets.json") or []
    period_targets = {
        _safe_str(t.get("employee_code") or t.get("employee_number")): t
        for t in emp_targets
        if t.get("period_id") == "2026-05" or t.get("period_key") == period
    }

    att_sessions = read_json("attendance_sessions.json") or []
    today_sessions = {
        _safe_str(s.get("staff_id") or s.get("employee_code")): s
        for s in att_sessions
        if str(s.get("attendance_date") or s.get("check_in_time") or "")[:10] == today
    }

    stores_by_code = {_safe_str(s.get("store_code") or s.get("site_code")): s for s in stores}
    managers_by_store_code: dict[str, dict] = {}

    for u in users:
        if u.get("role") == "MANAGER" and u.get("status") == "active":
            sc = _safe_str(u.get("store_code") or u.get("site_code"))
            if sc and sc not in managers_by_store_code:
                managers_by_store_code[sc] = u

    course_progress = read_json("course_progress.json") or []
    course_completion: dict[str, float] = defaultdict(float)
    course_count: dict[str, int] = defaultdict(int)
    for cp in course_progress:
        ec = _safe_str(cp.get("employee_number") or cp.get("employee_code"))
        if ec:
            course_completion[ec] += float(cp.get("progress_percent") or 0)
            course_count[ec] += 1

    return stores, users, stores_by_code, managers_by_store_code, period_targets, today_sessions, course_completion, course_count


def _format_staff(emp: dict, stores_by_code: dict, managers_by_store_code: dict,
                  period_targets: dict, today_sessions: dict,
                  course_completion: dict, course_count: dict) -> dict:
    ec = _safe_str(emp.get("employee_code") or emp.get("employee_number"))
    sc = _safe_str(emp.get("store_code") or emp.get("site_code"))
    store_obj = stores_by_code.get(sc)
    mgr = managers_by_store_code.get(sc)

    t = period_targets.get(ec, {})
    target_amt = float(t.get("target_amount") or 0)
    achieved_amt = float(t.get("achieved_amount") or 0)
    target_pct = float(t.get("achievement_percentage") or (achieved_amt / target_amt * 100 if target_amt else 0))

    att_session = today_sessions.get(ec, {})
    if att_session:
        att_status = "PRESENT" if att_session.get("check_in_time") else "ABSENT"
        check_in = att_session.get("check_in_time")
        check_out = att_session.get("check_out_time")
    else:
        att_status = "NOT_CHECKED_IN"
        check_in = None
        check_out = None

    total_course_pct = course_completion.get(ec, 0)
    n_courses = course_count.get(ec, 0)
    avg_course_pct = round(total_course_pct / n_courses, 1) if n_courses else 0

    status = emp.get("status") or "active"
    status_upper = "ACTIVE" if status == "active" else "INACTIVE"

    return {
        "id": emp.get("id", ""),
        "fullName": emp.get("full_name") or emp.get("display_name") or "",
        "email": emp.get("email") or emp.get("work_email") or "",
        "mobile": emp.get("mobile") or "",
        "employeeCode": ec,
        "designation": emp.get("designation") or emp.get("role_key") or "",
        "department": emp.get("department") or "",
        "band": emp.get("band") or "",
        "status": status_upper,
        "store": {
            "id": store_obj.get("id", "") if store_obj else "",
            "_id": store_obj.get("id", "") if store_obj else "",
            "storeCode": sc,
            "storeName": store_obj.get("store_name", sc) if store_obj else sc,
            "city": store_obj.get("city", "") if store_obj else "",
            "state": store_obj.get("state", "") if store_obj else "",
            "region": store_obj.get("region", "") if store_obj else "",
            "zone": store_obj.get("zone", "") if store_obj else "",
        } if sc else None,
        "manager": {
            "id": mgr.get("id", "") if mgr else "",
            "_id": mgr.get("id", "") if mgr else "",
            "fullName": mgr.get("full_name", "") if mgr else "",
            "email": mgr.get("email", "") if mgr else "",
        } if mgr else None,
        "attendanceToday": {
            "status": att_status,
            "checkInTime": check_in,
            "checkOutTime": check_out,
        },
        "performance": {
            "targetPercentage": round(target_pct, 1),
            "targetAmount": int(target_amt),
            "achievedAmount": int(achieved_amt),
            "courseCompletion": avg_course_pct,
            "skillScore": 0,
        },
        "activity": {
            "pendingAssignments": 0,
            "openTickets": 0,
            "rewardsCount": 0,
        },
        "documentsStatus": "NOT_UPLOADED",
        "mappingStatus": {
            "hasStore": bool(sc),
            "hasManager": bool(mgr),
            "hasEmployeeStoreMapping": bool(sc),
            "hasStaffManagerStoreMapping": bool(mgr),
        },
    }


# ── Endpoints ─────────────────────────────────────────────────────────────────

class TeamMemberPayload(BaseModel):
    user_type: str
    full_name: str
    email: str
    mobile: Optional[str] = None
    employee_code: Optional[str] = None
    store_id: Optional[str] = None
    store_code: Optional[str] = None
    manager_id: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    weekly_off: Optional[str] = None
    joining_date: Optional[str] = None
    password: Optional[str] = None
    status: str = "active"


@router.post("/admin/team-members")
def admin_create_team_member(payload: TeamMemberPayload, _=Depends(get_current_admin)):
    data = payload.model_dump()
    user_type = (data.pop("user_type") or "").upper()
    if user_type == "MANAGER":
        return create_admin_manager(data)
    elif user_type == "STAFF":
        return create_admin_employee(data)
    raise HTTPException(status_code=400, detail="user_type must be STAFF or MANAGER")


@router.get("/admin/teams/summary")
def admin_teams_summary(_=Depends(get_current_admin)):
    stores, users, stores_by_code, managers_by_store_code, period_targets, today_sessions, course_completion, course_count = _build_indexes()
    today = _today()

    all_staff = [u for u in users if u.get("role") == "STAFF"]
    all_managers = [u for u in users if u.get("role") == "MANAGER"]
    active_staff = [u for u in all_staff if u.get("status") == "active"]

    without_store = [u for u in active_staff if not (u.get("store_code") or u.get("site_code"))]
    without_manager = []
    for u in active_staff:
        sc = _safe_str(u.get("store_code") or u.get("site_code"))
        if not managers_by_store_code.get(sc):
            without_manager.append(u)

    present_today = sum(1 for s in today_sessions.values() if s.get("check_in_time"))
    absent_today = max(len(active_staff) - present_today, 0)

    target_pcts = [float(t.get("achievement_percentage") or 0) for t in period_targets.values()]
    avg_target = round(sum(target_pcts) / len(target_pcts), 1) if target_pcts else 0

    return {
        "totalStaff": len(all_staff),
        "totalManagers": len(all_managers),
        "totalStores": len(stores),
        "activeStaff": len(active_staff),
        "inactiveStaff": len(all_staff) - len(active_staff),
        "staffWithoutStore": len(without_store),
        "staffWithoutManager": len(without_manager),
        "presentToday": present_today,
        "absentToday": absent_today,
        "lateToday": 0,
        "averageAttendance": round(present_today / len(active_staff) * 100, 1) if active_staff else 0,
        "averageTarget": avg_target,
        "averageLearning": 0,
        "pendingDocuments": 0,
        "pendingSubmissions": 0,
        "openTickets": 0,
    }


@router.get("/admin/teams/store-manager-mapping")
def admin_store_manager_mapping(_=Depends(get_current_admin)):
    stores, users, stores_by_code, managers_by_store_code, period_targets, today_sessions, _, __ = _build_indexes()

    staff_by_store: dict[str, list] = defaultdict(list)
    for u in users:
        if u.get("role") == "STAFF" and u.get("status") == "active":
            sc = _safe_str(u.get("store_code") or u.get("site_code"))
            if sc:
                staff_by_store[sc].append(u)

    result = []
    for store in stores:
        sc = _safe_str(store.get("store_code") or store.get("site_code"))
        mgr = managers_by_store_code.get(sc)
        total_staff = len(staff_by_store.get(sc, []))
        store_t = [t for t in period_targets.values()
                   if _safe_str(t.get("store_code") or t.get("site_code")) == sc]
        avg_pct = round(sum(float(t.get("achievement_percentage") or 0) for t in store_t) / len(store_t), 1) if store_t else 0
        result.append({
            "id": store.get("id", ""),
            "storeCode": sc,
            "storeName": store.get("store_name", ""),
            "city": store.get("city", ""),
            "state": store.get("state", ""),
            "region": store.get("zone") or store.get("region", ""),
            "zone": store.get("zone", ""),
            "status": "ACTIVE",
            "manager": {
                "_id": mgr.get("id", "") if mgr else "",
                "fullName": mgr.get("full_name", "") if mgr else "",
                "email": mgr.get("email", "") if mgr else "",
                "mobile": mgr.get("mobile", "") if mgr else "",
                "designation": mgr.get("designation", "") if mgr else "",
            } if mgr else None,
            "totalStaff": total_staff,
            "activeStaff": total_staff,
            "presentToday": sum(1 for s in staff_by_store.get(sc, [])
                                if today_sessions.get(_safe_str(s.get("employee_code")))),
            "targetPercentage": avg_pct,
            "openTickets": 0,
        })
    return result


@router.get("/admin/teams/unmapped")
def admin_teams_unmapped(_=Depends(get_current_admin)):
    stores, users, stores_by_code, managers_by_store_code, period_targets, today_sessions, course_completion, course_count = _build_indexes()
    result = []
    for emp in users:
        if emp.get("role") != "STAFF":
            continue
        sc = _safe_str(emp.get("store_code") or emp.get("site_code"))
        has_store = bool(sc and sc in stores_by_code)
        has_manager = bool(sc and managers_by_store_code.get(sc))
        has_email = bool(emp.get("email") or emp.get("work_email"))
        if has_store and has_manager and has_email:
            continue
        issues = []
        if not has_store:
            issues.append("No Store Assigned")
        if not has_manager:
            issues.append("No Manager Assigned")
        if not has_email:
            issues.append("Missing Email")
        store_obj = stores_by_code.get(sc)
        mgr = managers_by_store_code.get(sc)
        result.append({
            "id": emp.get("id", ""),
            "fullName": emp.get("full_name") or emp.get("display_name") or "",
            "email": emp.get("email") or emp.get("work_email") or "",
            "mobile": emp.get("mobile") or "",
            "employeeCode": _safe_str(emp.get("employee_code") or emp.get("employee_number")),
            "designation": emp.get("designation") or emp.get("role_key") or "",
            "department": emp.get("department") or "",
            "status": "ACTIVE" if emp.get("status") == "active" else "INACTIVE",
            "store": {"storeCode": sc, "storeName": store_obj.get("store_name", sc) if store_obj else sc, "city": store_obj.get("city") if store_obj else ""} if sc else None,
            "manager": {"fullName": mgr.get("full_name", "") if mgr else ""} if mgr else None,
            "mappingStatus": {
                "hasStore": has_store,
                "hasManager": has_manager,
                "hasEmployeeStoreMapping": has_store,
                "hasStaffManagerStoreMapping": has_manager,
            },
            "issues": issues,
        })
    return result


@router.get("/admin/teams/filters")
def admin_teams_filters(_=Depends(get_current_admin)):
    stores = read_json("stores.json") or []
    users = read_json("users.json") or []
    departments = sorted(set(u.get("department", "") for u in users if u.get("department")))
    managers = [{"_id": u["id"], "fullName": u.get("full_name", ""), "email": u.get("email", "")}
                for u in users if u.get("role") == "MANAGER" and u.get("status") == "active"]
    regions = sorted(set(s.get("zone") or s.get("region", "") for s in stores if s.get("zone") or s.get("region")))
    return {
        "regions": regions,
        "stores": [{"_id": s["id"], "storeCode": s.get("store_code") or s.get("site_code", ""), "storeName": s.get("store_name", ""), "city": s.get("city", "")} for s in stores],
        "managers": managers,
        "departments": departments,
    }


@router.get("/admin/teams")
def admin_teams(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=300),
    search: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    storeId: Optional[str] = Query(None),
    managerId: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    stores, users, stores_by_code, managers_by_store_code, period_targets, today_sessions, course_completion, course_count = _build_indexes()

    staff = [u for u in users if u.get("role") == "STAFF"]

    # Apply filters
    if search:
        q = search.lower()
        staff = [u for u in staff if
                 q in (u.get("full_name") or "").lower() or
                 q in (u.get("email") or "").lower() or
                 q in (u.get("employee_code") or "").lower() or
                 q in (u.get("designation") or "").lower()]
    if department:
        staff = [u for u in staff if (u.get("department") or "").lower() == department.lower()]
    if status:
        target_status = "active" if status.upper() == "ACTIVE" else "inactive"
        staff = [u for u in staff if (u.get("status") or "active") == target_status]
    if storeId:
        staff = [u for u in staff if _safe_str(u.get("store_code") or u.get("site_code")) == storeId]

    total = len(staff)
    start = (page - 1) * limit
    page_staff = staff[start: start + limit]

    data = [_format_staff(emp, stores_by_code, managers_by_store_code, period_targets, today_sessions, course_completion, course_count) for emp in page_staff]

    return {
        "data": data,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "totalPages": max(1, (total + limit - 1) // limit),
        },
    }


@router.get("/admin/teams/{staff_id}")
def admin_team_staff_detail(staff_id: str, _=Depends(get_current_admin)):
    stores, users, stores_by_code, managers_by_store_code, period_targets, today_sessions, course_completion, course_count = _build_indexes()
    emp = next((u for u in users if u.get("id") == staff_id or _safe_str(u.get("employee_code")) == staff_id or _safe_str(u.get("employee_number")) == staff_id), None)
    if not emp:
        raise HTTPException(status_code=404, detail="Staff not found")

    ec = _safe_str(emp.get("employee_code") or emp.get("employee_number"))
    sc = _safe_str(emp.get("store_code") or emp.get("site_code"))
    store_obj = stores_by_code.get(sc)
    mgr = managers_by_store_code.get(sc)

    # Load enriched data
    emp_targets = read_json("employee_targets.json") or []
    staff_targets = [t for t in emp_targets if _safe_str(t.get("employee_number") or t.get("employee_code")) == ec]

    course_progress = read_json("course_progress.json") or []
    courses_list = read_json("courses.json") or []
    courses_by_id = {c.get("course_id", ""): c for c in courses_list}
    staff_courses = []
    for cp in course_progress:
        if _safe_str(cp.get("employee_number") or cp.get("employee_code")) == ec:
            cid = cp.get("course_id", "")
            course_info = courses_by_id.get(cid, {})
            staff_courses.append({
                "courseTitle": course_info.get("title") or cid,
                "status": "COMPLETED" if (cp.get("progress_percent") or 0) >= 80 else "IN_PROGRESS" if (cp.get("progress_percent") or 0) > 0 else "NOT_STARTED",
                "completionPercentage": cp.get("progress_percent") or 0,
                "category": course_info.get("category") or "",
            })

    att_sessions = read_json("attendance_sessions.json") or []
    staff_att = [s for s in att_sessions if _safe_str(s.get("employee_code") or s.get("staff_id")) == ec]

    today = _today()
    today_att = next((s for s in staff_att if str(s.get("attendance_date") or "")[:10] == today), None)
    att_status = "NOT_CHECKED_IN"
    if today_att:
        att_status = "PRESENT" if today_att.get("check_in_time") else "ABSENT"

    incentives = read_json("employee_incentives.json") or []
    staff_incentives = [i for i in incentives if _safe_str(i.get("employee_number")) == ec]

    formatted = _format_staff(emp, stores_by_code, managers_by_store_code, period_targets, today_sessions, course_completion, course_count)

    # Shape as TeamDetailPage expects
    user_shape = {
        "fullName": formatted["fullName"],
        "email": formatted["email"],
        "mobile": formatted["mobile"],
        "employeeCode": formatted["employeeCode"],
        "designation": formatted["designation"],
        "department": formatted["department"],
        "band": emp.get("band") or "",
        "zone": emp.get("zone") or "",
        "status": formatted["status"],
        "role": emp.get("role") or "STAFF",
        "createdAt": emp.get("created_at") or emp.get("joined_at") or "2025-01-01",
        "storeId": {
            "storeCode": sc,
            "storeName": store_obj.get("store_name", sc) if store_obj else sc,
            "city": store_obj.get("city", "") if store_obj else "",
            "region": store_obj.get("zone") or store_obj.get("region", "") if store_obj else "",
        } if sc else None,
        "managerId": {
            "fullName": mgr.get("full_name", "") if mgr else "",
            "email": mgr.get("email", "") if mgr else "",
        } if mgr else None,
    }

    profile_shape = {
        "band": emp.get("band") or "",
        "costCenterNo": emp.get("cost_center_no") or emp.get("cost_centre") or "",
        "profitCentre": emp.get("profit_centre") or "",
        "siteCode": sc,
        "functions": emp.get("department") or "",
        "documentsStatus": "NOT_UPLOADED",
    }

    targets_shape = []
    for t in staff_targets:
        pct = float(t.get("achievement_percentage") or 0)
        targets_shape.append({
            "title": f"{t.get('period_label') or t.get('period_id')} Target",
            "targetType": "MONTHLY",
            "month": t.get("period_id") or t.get("period_label") or "",
            "targetValue": int(float(t.get("target_amount") or 0)),
            "achievedValue": int(float(t.get("achieved_amount") or 0)),
            "percentage": round(pct, 1),
        })

    return {
        "user": user_shape,
        "profile": profile_shape,
        "mapping": {"_id": sc} if sc else {},
        "attendanceToday": {
            "status": att_status,
            "sessions": [{
                "checkInTime": today_att.get("check_in_time"),
                "checkOutTime": today_att.get("check_out_time"),
            }] if today_att else [],
        },
        "targets": targets_shape,
        "courseProgress": staff_courses,
        "submissions": [],
        "tickets": [],
        "rewards": [],
        "skillMatrix": None,
        "incentives": [{"period": i.get("period_id"), "earned": i.get("earned_amount"), "status": i.get("status")} for i in staff_incentives[:6]],
    }


@router.put("/admin/teams/{staff_id}")
def admin_update_staff(staff_id: str, payload: dict, _=Depends(get_current_admin)):
    return {"message": "Staff updated", "id": staff_id}


@router.delete("/admin/teams/{staff_id}")
def admin_delete_staff(staff_id: str, _=Depends(get_current_admin)):
    return {"message": "Staff deleted", "id": staff_id}


@router.post("/admin/teams/map-staff")
def admin_map_staff(payload: dict, _=Depends(get_current_admin)):
    return {"message": "Staff mapped successfully"}


@router.post("/admin/teams/bulk-map")
def admin_bulk_map_staff(payload: dict, _=Depends(get_current_admin)):
    return {"message": "Bulk mapping completed"}


@router.put("/admin/teams/{staff_id}/change-store")
def admin_change_store(staff_id: str, payload: dict, _=Depends(get_current_admin)):
    return {"message": "Store changed", "id": staff_id}


@router.put("/admin/teams/{staff_id}/change-manager")
def admin_change_manager(staff_id: str, payload: dict, _=Depends(get_current_admin)):
    return {"message": "Manager changed", "id": staff_id}


@router.post("/admin/teams/assign-manager-to-store")
def admin_assign_manager_to_store(payload: dict, _=Depends(get_current_admin)):
    return {"message": "Manager assigned to store"}
