from __future__ import annotations

import csv
import io
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.current_user import (
    get_current_admin,
    get_current_manager,
    get_current_staff,
)
from app.core.json_store import read_json, write_json

router = APIRouter(tags=["Admin Attendance Live"])


def _today() -> str:
    return date.today().isoformat()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe(v) -> str:
    return str(v) if v is not None else ""


def _extract_time(iso: str | None) -> str:
    if not iso:
        return ""
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return d.strftime("%H:%M")
    except Exception:
        return iso[:5] if len(iso) >= 5 else iso


def _derive_status(session: dict | None) -> str:
    if not session:
        return "Absent"
    check_in = session.get("check_in_time") or ""
    if not check_in:
        return "Absent"
    try:
        d = datetime.fromisoformat(check_in.replace("Z", "+00:00"))
        if d.hour > 10 or (d.hour == 10 and d.minute > 15):
            return "Late"
    except Exception:
        pass
    return "Present"


@router.get("/admin/attendance/live")
def admin_attendance_live(
    role: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    users = read_json("users.json")
    profiles_list = read_json("employee_profiles.json")
    cls_list = read_json("employee_role_classifications.json")
    profiles_by_code: dict[str, dict] = {p["employee_code"]: p for p in profiles_list}
    cls_by_code: dict[str, dict] = {c["employee_number"]: c for c in cls_list}
    sessions = read_json("attendance_sessions.json")
    today = _today()

    # Index sessions — use today first, fall back to most recent date available
    all_dates = sorted({str(s.get("attendance_date") or "")[:10] for s in sessions if s.get("attendance_date")}, reverse=True)
    effective_date = today if any(s.get("attendance_date") == today for s in sessions) else (all_dates[0] if all_dates else today)

    sessions_by_ec: dict[str, dict] = {}
    sessions_by_sid: dict[str, dict] = {}
    for s in sessions:
        s_date = str(s.get("attendance_date") or s.get("check_in_time") or "")[:10]
        if s_date == effective_date:
            ec = _safe(s.get("employee_code"))
            sid = _safe(s.get("staff_id"))
            if ec:
                sessions_by_ec[ec] = s
            if sid:
                sessions_by_sid[sid] = s

    # Index latest alert per recipient
    alerts = read_json("attendance_alerts.json")
    alert_by_user: dict[str, dict] = {}
    for a in alerts:
        rid = _safe(a.get("recipient_id"))
        if rid:
            existing = alert_by_user.get(rid)
            if not existing or a.get("created_at", "") > existing.get("created_at", ""):
                alert_by_user[rid] = a

    managers: list[dict] = []
    staff: list[dict] = []

    for user in users:
        user_role = user.get("role")
        if user_role not in ("MANAGER", "STAFF"):
            continue
        if user.get("status") == "inactive":
            continue

        ec = _safe(user.get("employee_code"))
        uid = _safe(user.get("id"))
        sc = _safe(user.get("store_code"))

        session = sessions_by_ec.get(ec) or sessions_by_sid.get(uid)
        att_status = _derive_status(session)
        geofence_raw = session.get("check_in_geofence_status", "") if session else ""
        geofence_label = (
            "Inside" if geofence_raw == "inside"
            else "Outside" if geofence_raw == "outside"
            else "—"
        )

        user_alert = alert_by_user.get(uid)
        alert_out = None
        if user_alert:
            alert_out = {
                "id": user_alert.get("id"),
                "type": user_alert.get("alert_type"),
                "severity": user_alert.get("severity"),
                "note": user_alert.get("note"),
                "reply_status": user_alert.get("reply_status", "pending"),
                "created_at": user_alert.get("created_at"),
            }

        prof = profiles_by_code.get(ec, {})
        cls = cls_by_code.get(ec, {})

        if zone and user.get("zone", "").upper() != zone.upper():
            continue

        row = {
            "id": uid,
            "role": user_role,
            "name": user.get("full_name", ""),
            "employee_code": ec,
            "email": user.get("email", ""),
            "mobile": prof.get("mobile") or user.get("mobile", ""),
            "department": prof.get("department") or user.get("department", ""),
            "designation": prof.get("job_title") or user.get("designation", ""),
            "band": prof.get("band", ""),
            "role_group": cls.get("role_group") or user.get("role_group", ""),
            "store_code": sc,
            "store_name": user.get("store_name", ""),
            "city": user.get("city", ""),
            "zone": user.get("zone", ""),
            "manager_id": user.get("manager_id", ""),
            "manager_name": user.get("manager_name", ""),
            "attendance_status": att_status,
            "check_in": _extract_time(session.get("check_in_time") if session else None),
            "check_out": _extract_time(session.get("check_out_time") if session else None),
            "total_hours": session.get("total_hours") if session else 0,
            "distance_meters": session.get("check_in_distance_meters") if session else None,
            "geofence": geofence_label,
            "source": ("Auto" if session.get("auto_checkin") else "Manual") if session else "—",
            "alert": alert_out,
        }

        if role and user_role != role.upper():
            continue
        if status and att_status.lower() != status.lower():
            continue
        if store_code and sc != store_code:
            continue
        if department and user.get("department", "").lower() != department.lower():
            continue

        if user_role == "MANAGER":
            managers.append(row)
        else:
            staff.append(row)

    # Sort: absent first
    managers.sort(key=lambda r: (r["attendance_status"] != "Absent", r["name"]))
    staff.sort(key=lambda r: (r["attendance_status"] != "Absent", r["name"]))

    all_rows = managers + staff
    m_present = sum(1 for r in managers if r["attendance_status"] in ("Present", "Late"))
    s_present = sum(1 for r in staff if r["attendance_status"] in ("Present", "Late"))

    return {
        "date": today,
        "summary": {
            "managers_total": len(managers),
            "managers_present": m_present,
            "managers_absent": len(managers) - m_present,
            "staff_total": len(staff),
            "staff_present": s_present,
            "staff_absent": len(staff) - s_present,
            "outside_geofence": sum(1 for r in all_rows if r["geofence"] == "Outside"),
            "pending_alert_replies": sum(
                1 for r in all_rows
                if r["alert"] and r["alert"]["reply_status"] == "pending"
            ),
        },
        "managers": managers,
        "staff": staff,
    }


# ── Store-wise grouped attendance ────────────────────────────────────────────

KARTA_TITLES = {
    "STORE KARTA", "ASSISTANT STORE KARTA", "STORE MANAGER", "ASSISTANT STORE MANAGER",
}
MGMT_TITLES = {
    "DEPARTMENT MANAGER", "ASSISTANT DEPARTMENT MANAGER", "DEPARTMENT HEAD",
    "HEAD CASHIER", "WAREHOUSE MANAGER", "REGIONAL COMMERCIAL HEAD",
    "DEPARTMENT MANAGER- FURNITURE", "DEPARTMENT MANAGER- HOMEWARE",
}

def _classify_role(user: dict) -> str:
    """Return 'karta', 'management', or 'staff' based on designation/role_group."""
    desig = (user.get("designation") or "").upper().strip()
    rg = (user.get("role_group") or "").lower()
    if any(desig.startswith(t) for t in KARTA_TITLES):
        return "karta"
    if desig in MGMT_TITLES or any(desig.startswith(t) for t in MGMT_TITLES):
        return "management"
    if rg == "store_management":
        return "management"
    return "staff"


@router.get("/admin/attendance/live-by-store")
def admin_attendance_live_by_store(
    zone: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    """Attendance grouped by store → karta / managers / staff with real designations."""
    users = read_json("users.json")
    profiles_list = read_json("employee_profiles.json")
    cls_list = read_json("employee_role_classifications.json")
    stores_list = read_json("stores.json")
    sessions = read_json("attendance_sessions.json")
    alerts = read_json("attendance_alerts.json")
    today = _today()

    # Build lookup maps
    profiles_by_code: dict[str, dict] = {}
    for p in profiles_list:
        for key in (p.get("employee_code"), p.get("employee_number")):
            if key:
                profiles_by_code[str(key)] = p

    cls_by_code: dict[str, dict] = {}
    for c in cls_list:
        for key in (c.get("employee_number"), c.get("employee_code")):
            if key:
                cls_by_code[str(key)] = c

    # Index stores by BOTH site_code and store_code (numeric)
    stores_by_sc: dict[str, dict] = {}
    for s in stores_list:
        if s.get("site_code"):
            stores_by_sc[str(s["site_code"])] = s
        if s.get("store_code"):
            stores_by_sc[str(s["store_code"])] = s

    # Use most recent date available if today has no data
    session_dates = sorted({str(s.get("attendance_date") or "")[:10] for s in sessions if s.get("attendance_date")}, reverse=True)
    effective_date_bs = today if any(str(s.get("attendance_date") or "")[:10] == today for s in sessions) else (session_dates[0] if session_dates else today)

    # Sessions indexed by employee_code AND staff_id for the effective date
    sessions_by_ec: dict[str, dict] = {}
    for s in sessions:
        s_date = str(s.get("attendance_date") or s.get("check_in_time") or "")[:10]
        if s_date == effective_date_bs:
            for key in (s.get("employee_code"), s.get("staff_id")):
                if key and str(key) not in sessions_by_ec:
                    sessions_by_ec[str(key)] = s

    # Also build session index by store_code for counting
    sessions_by_store: dict[str, list] = {}
    for s in sessions:
        s_date = str(s.get("attendance_date") or s.get("check_in_time") or "")[:10]
        if s_date == effective_date_bs:
            sc = str(s.get("store_code") or "")
            if sc:
                sessions_by_store.setdefault(sc, []).append(s)

    # Latest alert per user id
    alert_by_uid: dict[str, dict] = {}
    for a in alerts:
        rid = _safe(a.get("recipient_id"))
        if rid:
            ex = alert_by_uid.get(rid)
            if not ex or a.get("created_at", "") > ex.get("created_at", ""):
                alert_by_uid[rid] = a

    # Pre-initialize store groups for ALL stores so empty stores appear too
    store_groups: dict[str, dict] = {}
    for st in stores_list:
        sc_key = str(st.get("site_code") or st.get("store_code") or "")
        if not sc_key:
            continue
        if store_code and sc_key != store_code:
            continue
        zone_val = str(st.get("zone") or st.get("region") or "")
        if zone and zone_val.upper() != zone.upper():
            continue
        store_groups[sc_key] = {
            "site_code": sc_key,
            "store_name": st.get("store_name", sc_key),
            "city": st.get("city", ""),
            "state": st.get("state", ""),
            "zone": zone_val,
            "karta": None,
            "management": [],
            "staff": [],
        }

    for user in users:
        if user.get("role") not in ("MANAGER", "STAFF"):
            continue
        if user.get("status") == "inactive":
            continue

        ec = _safe(user.get("employee_code"))
        uid = _safe(user.get("id"))
        sc = _safe(user.get("store_code"))

        if store_code and sc != store_code:
            continue

        # Enrich from employee_profiles
        prof = profiles_by_code.get(ec, {})
        cls = cls_by_code.get(ec, {})
        store_info = stores_by_sc.get(sc, {})

        if zone and store_info.get("zone", "").upper() != zone.upper():
            continue

        session = sessions_by_ec.get(ec)
        att_status = _derive_status(session)
        geofence_raw = session.get("check_in_geofence_status", "") if session else ""
        geofence_label = "Inside" if geofence_raw == "inside" else ("Outside" if geofence_raw == "outside" else "—")

        user_alert = alert_by_uid.get(uid)
        alert_out = None
        if user_alert:
            alert_out = {
                "id": user_alert.get("id"),
                "type": user_alert.get("alert_type"),
                "severity": user_alert.get("severity"),
                "note": user_alert.get("note"),
                "reply_status": user_alert.get("reply_status", "pending"),
                "created_at": user_alert.get("created_at"),
            }

        row = {
            "id": uid,
            "employee_code": ec,
            "name": user.get("full_name", ""),
            "email": user.get("email", ""),
            "mobile": prof.get("mobile") or user.get("mobile", ""),
            # Real designation from profile (fallback to users.json designation)
            "designation": prof.get("job_title") or user.get("designation", ""),
            "department": prof.get("department") or user.get("department", ""),
            "band": prof.get("band", ""),
            "role": user.get("role"),
            "role_group": cls.get("role_group") or user.get("role_group", "store_staff"),
            "store_code": sc,
            "store_name": store_info.get("store_name") or user.get("store_name", ""),
            "city": store_info.get("city") or user.get("city", ""),
            "state": store_info.get("state", ""),
            "zone": store_info.get("zone") or user.get("zone", ""),
            "manager_name": user.get("manager_name", ""),
            "manager_id": user.get("manager_id", ""),
            "attendance_status": att_status,
            "check_in": _extract_time(session.get("check_in_time") if session else None),
            "check_out": _extract_time(session.get("check_out_time") if session else None),
            "total_hours": session.get("total_hours") if session else 0,
            "distance_meters": session.get("check_in_distance_meters") if session else None,
            "geofence": geofence_label,
            "source": ("Auto" if session.get("auto_checkin") else "Manual") if session else "—",
            "alert": alert_out,
        }

        row["_role_class"] = _classify_role(row)

        if sc not in store_groups:
            store_groups[sc] = {
                "site_code": sc,
                "store_name": row["store_name"],
                "city": row["city"],
                "state": row["state"],
                "zone": row["zone"],
                "karta": None,
                "management": [],
                "staff": [],
            }

        rclass = row["_role_class"]
        if rclass == "karta":
            store_groups[sc]["karta"] = row
        elif rclass == "management":
            store_groups[sc]["management"].append(row)
        else:
            store_groups[sc]["staff"].append(row)

    # Sort within each store: karta first, then dept managers sorted by dept, then staff A-Z
    result_stores = []
    for sc, sg in sorted(store_groups.items(), key=lambda x: x[1]["store_name"]):
        sg["management"].sort(key=lambda r: (r["department"], r["name"]))
        sg["staff"].sort(key=lambda r: (r["attendance_status"] != "Absent", r["name"]))

        all_people = (([sg["karta"]] if sg["karta"] else []) +
                      sg["management"] + sg["staff"])
        present = sum(1 for p in all_people if p["attendance_status"] in ("Present", "Late"))
        absent = sum(1 for p in all_people if p["attendance_status"] == "Absent")
        outside_gf = sum(1 for p in all_people if p["geofence"] == "Outside")

        sg["summary"] = {
            "total": len(all_people),
            "present": present,
            "absent": absent,
            "outside_geofence": outside_gf,
            "karta_present": sg["karta"]["attendance_status"] in ("Present", "Late") if sg["karta"] else False,
        }
        result_stores.append(sg)

    # Overall summary
    all_rows = [p for sg in result_stores for p in
                (([sg["karta"]] if sg["karta"] else []) + sg["management"] + sg["staff"])]
    mgmt_rows = [p for sg in result_stores for p in
                 (([sg["karta"]] if sg["karta"] else []) + sg["management"])]
    staff_rows = [p for sg in result_stores for p in sg["staff"]]

    return {
        "date": today,
        "summary": {
            "stores": len(result_stores),
            "total": len(all_rows),
            "management_total": len(mgmt_rows),
            "management_present": sum(1 for r in mgmt_rows if r["attendance_status"] in ("Present", "Late")),
            "staff_total": len(staff_rows),
            "staff_present": sum(1 for r in staff_rows if r["attendance_status"] in ("Present", "Late")),
            "outside_geofence": sum(1 for r in all_rows if r["geofence"] == "Outside"),
            "stores_karta_absent": sum(1 for sg in result_stores if sg["karta"] and sg["karta"]["attendance_status"] == "Absent"),
            "pending_alert_replies": sum(1 for r in all_rows if r["alert"] and r["alert"]["reply_status"] == "pending"),
        },
        "stores": result_stores,
    }


# ── Alert send / list ──────────────────────────────────────────────────────────

class AttendanceAlertPayload(BaseModel):
    recipient_id: str
    recipient_role: str
    alert_type: str
    severity: str = "warning"
    note: str
    requires_reply: bool = True


@router.post("/admin/attendance/alerts")
def admin_send_attendance_alert(
    payload: AttendanceAlertPayload,
    admin=Depends(get_current_admin),
):
    alerts = read_json("attendance_alerts.json")
    alert = {
        "id": f"att-alert-{uuid.uuid4().hex[:12]}",
        "recipient_id": payload.recipient_id,
        "recipient_role": payload.recipient_role.upper(),
        "alert_type": payload.alert_type,
        "severity": payload.severity,
        "note": payload.note,
        "requires_reply": payload.requires_reply,
        "reply_status": "pending" if payload.requires_reply else "not_required",
        "sent_by": admin.get("id") or admin.get("email"),
        "created_at": _now(),
        "updated_at": _now(),
    }
    alerts.append(alert)
    write_json("attendance_alerts.json", alerts)
    return alert


@router.get("/admin/attendance/alerts")
def admin_list_attendance_alerts(_=Depends(get_current_admin)):
    alerts = read_json("attendance_alerts.json")
    return sorted(alerts, key=lambda a: a.get("created_at", ""), reverse=True)


# ── Replies ────────────────────────────────────────────────────────────────────

class AlertReplyPayload(BaseModel):
    reply: str


def _save_reply(alert_id: str, reply_text: str, user: dict) -> dict:
    alerts = read_json("attendance_alerts.json")
    idx = next((i for i, a in enumerate(alerts) if a.get("id") == alert_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Alert not found")

    replies = read_json("attendance_alert_replies.json")
    reply_obj = {
        "id": f"reply-{uuid.uuid4().hex[:10]}",
        "alert_id": alert_id,
        "replied_by": user.get("id") or user.get("email"),
        "reply": reply_text,
        "replied_at": _now(),
    }
    replies.append(reply_obj)
    write_json("attendance_alert_replies.json", replies)

    alerts[idx]["reply_status"] = "replied"
    alerts[idx]["reply_text"] = reply_text
    alerts[idx]["replied_at"] = _now()
    alerts[idx]["updated_at"] = _now()
    write_json("attendance_alerts.json", alerts)

    return {"message": "Reply saved", "reply": reply_obj}


@router.post("/attendance/alerts/{alert_id}/reply")
def staff_reply_to_alert(
    alert_id: str,
    payload: AlertReplyPayload,
    staff=Depends(get_current_staff),
):
    return _save_reply(alert_id, payload.reply, staff)


@router.post("/attendance/alerts/{alert_id}/manager-reply")
def manager_reply_to_alert(
    alert_id: str,
    payload: AlertReplyPayload,
    manager=Depends(get_current_manager),
):
    return _save_reply(alert_id, payload.reply, manager)


# ── Mobile alert reads ─────────────────────────────────────────────────────────

@router.get("/manager/attendance/alerts")
def manager_get_attendance_alerts(manager=Depends(get_current_manager)):
    alerts = read_json("attendance_alerts.json")
    manager_id = manager.get("id") or ""
    my = [a for a in alerts if a.get("recipient_id") == manager_id]
    return sorted(my, key=lambda a: a.get("created_at", ""), reverse=True)


@router.get("/staff/attendance/alerts")
def staff_get_attendance_alerts(staff=Depends(get_current_staff)):
    alerts = read_json("attendance_alerts.json")
    staff_id = staff.get("id") or ""
    my = [a for a in alerts if a.get("recipient_id") == staff_id]
    return sorted(my, key=lambda a: a.get("created_at", ""), reverse=True)


# ── Helper: build user roster with store/manager info ────────────────────────

def _build_roster(role_filter: str | None = None, store_code: str | None = None,
                  department: str | None = None, zone: str | None = None,
                  manager_id: str | None = None) -> list[dict]:
    users = read_json("users.json")
    result = []
    for user in users:
        user_role = user.get("role")
        if user_role not in ("MANAGER", "STAFF"):
            continue
        if user.get("status") == "inactive":
            continue
        if role_filter and user_role != role_filter.upper():
            continue
        sc = _safe(user.get("store_code"))
        if store_code and sc != store_code:
            continue
        if department and user.get("department", "").lower() != department.lower():
            continue
        if zone and user.get("zone", "").lower() != zone.lower():
            continue
        if manager_id and user.get("manager_id", "") != manager_id:
            continue
        result.append(user)
    return result


def _date_range(week_start: str | None, week_end: str | None, month: str | None) -> list[str]:
    if month:
        y, m = map(int, month.split("-"))
        start = date(y, m, 1)
        if m == 12:
            end = date(y + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(y, m + 1, 1) - timedelta(days=1)
    elif week_start and week_end:
        start = date.fromisoformat(week_start)
        end = date.fromisoformat(week_end)
    else:
        today = date.today()
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    days = []
    cur = start
    while cur <= end:
        days.append(cur.isoformat())
        cur += timedelta(days=1)
    return days


# ── Weekly attendance summary ─────────────────────────────────────────────────

@router.get("/admin/attendance/weekly")
def admin_attendance_weekly(
    week_start: Optional[str] = Query(None),
    week_end: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    manager_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    days = _date_range(week_start, week_end, None)
    sessions = read_json("attendance_sessions.json")
    alerts = read_json("attendance_alerts.json")

    sessions_by_user_date: dict[str, set[str]] = {}
    late_by_user_date: dict[str, set[str]] = {}
    outside_by_user_date: dict[str, set[str]] = {}
    hours_by_user: dict[str, float] = {}

    for s in sessions:
        sess_date = _safe(s.get("attendance_date"))
        if sess_date not in days:
            continue
        ec = _safe(s.get("employee_code"))
        sid = _safe(s.get("staff_id"))
        keys = [k for k in [ec, sid] if k]
        for key in keys:
            sessions_by_user_date.setdefault(key, set()).add(sess_date)
            ci = s.get("check_in_time") or ""
            try:
                d = datetime.fromisoformat(ci.replace("Z", "+00:00"))
                if d.hour > 10 or (d.hour == 10 and d.minute > 15):
                    late_by_user_date.setdefault(key, set()).add(sess_date)
            except Exception:
                pass
            if s.get("check_in_geofence_status") == "outside":
                outside_by_user_date.setdefault(key, set()).add(sess_date)
            hours_by_user[key] = hours_by_user.get(key, 0.0) + float(s.get("total_hours") or 0)

    alert_by_user: dict[str, dict] = {}
    for a in alerts:
        rid = _safe(a.get("recipient_id"))
        if rid:
            existing = alert_by_user.get(rid)
            if not existing or a.get("created_at", "") > existing.get("created_at", ""):
                alert_by_user[rid] = a

    roster = _build_roster(role, store_code, department, zone, manager_id)
    total_days = len(days)
    rows = []

    for user in roster:
        ec = _safe(user.get("employee_code"))
        uid = _safe(user.get("id"))
        lookup_keys = [k for k in [ec, uid] if k]
        present_dates: set[str] = set()
        late_dates: set[str] = set()
        outside_dates: set[str] = set()
        total_h = 0.0
        for k in lookup_keys:
            present_dates |= sessions_by_user_date.get(k, set())
            late_dates |= late_by_user_date.get(k, set())
            outside_dates |= outside_by_user_date.get(k, set())
            total_h = max(total_h, hours_by_user.get(k, 0.0))

        present_days = len(present_dates)
        absent_days = max(0, total_days - present_days)
        late_days = len(late_dates)
        outside_days = len(outside_dates)

        if status == "Present" and present_days == 0:
            continue
        if status == "Absent" and absent_days == 0:
            continue

        ua = alert_by_user.get(uid)
        rows.append({
            "id": uid,
            "role": user.get("role"),
            "name": user.get("full_name", ""),
            "employee_code": ec,
            "store_code": _safe(user.get("store_code")),
            "store_name": user.get("store_name", ""),
            "city": user.get("city", ""),
            "zone": user.get("zone", ""),
            "department": user.get("department", ""),
            "designation": user.get("designation", ""),
            "manager_name": user.get("manager_name", ""),
            "total_days": total_days,
            "present_days": present_days,
            "absent_days": absent_days,
            "late_days": late_days,
            "outside_geofence_days": outside_days,
            "total_hours": round(total_h, 1),
            "attendance_pct": round((present_days / total_days * 100) if total_days else 0, 1),
            "alert": {
                "id": ua.get("id"), "type": ua.get("alert_type"),
                "reply_status": ua.get("reply_status", "pending"),
            } if ua else None,
        })

    managers = [r for r in rows if r["role"] == "MANAGER"]
    staff = [r for r in rows if r["role"] == "STAFF"]
    managers.sort(key=lambda r: (-r["absent_days"], r["name"]))
    staff.sort(key=lambda r: (-r["absent_days"], r["name"]))

    return {
        "week_start": days[0] if days else "",
        "week_end": days[-1] if days else "",
        "total_days": total_days,
        "summary": {
            "managers_total": len(managers),
            "managers_avg_present": round(sum(r["present_days"] for r in managers) / len(managers), 1) if managers else 0,
            "staff_total": len(staff),
            "staff_avg_present": round(sum(r["present_days"] for r in staff) / len(staff), 1) if staff else 0,
        },
        "managers": managers,
        "staff": staff,
    }


# ── Monthly attendance summary ────────────────────────────────────────────────

@router.get("/admin/attendance/monthly-summary")
def admin_attendance_monthly_summary(
    month: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    manager_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    if not month:
        month = date.today().strftime("%Y-%m")
    days = _date_range(None, None, month)
    sessions = read_json("attendance_sessions.json")
    alerts = read_json("attendance_alerts.json")

    sessions_by_user_date: dict[str, set[str]] = {}
    late_by_user_date: dict[str, set[str]] = {}
    outside_by_user_date: dict[str, set[str]] = {}
    hours_by_user: dict[str, float] = {}

    for s in sessions:
        sess_date = _safe(s.get("attendance_date"))
        if sess_date not in days:
            continue
        ec = _safe(s.get("employee_code"))
        sid = _safe(s.get("staff_id"))
        for key in [k for k in [ec, sid] if k]:
            sessions_by_user_date.setdefault(key, set()).add(sess_date)
            ci = s.get("check_in_time") or ""
            try:
                d = datetime.fromisoformat(ci.replace("Z", "+00:00"))
                if d.hour > 10 or (d.hour == 10 and d.minute > 15):
                    late_by_user_date.setdefault(key, set()).add(sess_date)
            except Exception:
                pass
            if s.get("check_in_geofence_status") == "outside":
                outside_by_user_date.setdefault(key, set()).add(sess_date)
            hours_by_user[key] = hours_by_user.get(key, 0.0) + float(s.get("total_hours") or 0)

    alert_by_user: dict[str, dict] = {}
    for a in alerts:
        rid = _safe(a.get("recipient_id"))
        if rid:
            existing = alert_by_user.get(rid)
            if not existing or a.get("created_at", "") > existing.get("created_at", ""):
                alert_by_user[rid] = a

    roster = _build_roster(role, store_code, department, zone, manager_id)
    working_days = sum(1 for d in days if date.fromisoformat(d).weekday() < 6)
    rows = []

    for user in roster:
        ec = _safe(user.get("employee_code"))
        uid = _safe(user.get("id"))
        lookup_keys = [k for k in [ec, uid] if k]
        present_dates: set[str] = set()
        late_dates: set[str] = set()
        outside_dates: set[str] = set()
        total_h = 0.0
        for k in lookup_keys:
            present_dates |= sessions_by_user_date.get(k, set())
            late_dates |= late_by_user_date.get(k, set())
            outside_dates |= outside_by_user_date.get(k, set())
            total_h = max(total_h, hours_by_user.get(k, 0.0))

        present_days = len(present_dates)
        absent_days = max(0, working_days - present_days)
        late_days = len(late_dates)
        outside_days = len(outside_dates)
        att_pct = round((present_days / working_days * 100) if working_days else 0, 1)

        if status == "Present" and present_days == 0:
            continue
        if status == "Absent" and absent_days == 0:
            continue

        ua = alert_by_user.get(uid)
        rows.append({
            "id": uid,
            "role": user.get("role"),
            "name": user.get("full_name", ""),
            "employee_code": ec,
            "store_code": _safe(user.get("store_code")),
            "store_name": user.get("store_name", ""),
            "city": user.get("city", ""),
            "zone": user.get("zone", ""),
            "department": user.get("department", ""),
            "designation": user.get("designation", ""),
            "manager_name": user.get("manager_name", ""),
            "month": month,
            "working_days": working_days,
            "present_days": present_days,
            "absent_days": absent_days,
            "late_days": late_days,
            "outside_geofence_days": outside_days,
            "total_hours": round(total_h, 1),
            "attendance_pct": att_pct,
            "alert": {
                "id": ua.get("id"), "type": ua.get("alert_type"),
                "reply_status": ua.get("reply_status", "pending"),
            } if ua else None,
        })

    managers = [r for r in rows if r["role"] == "MANAGER"]
    staff = [r for r in rows if r["role"] == "STAFF"]
    managers.sort(key=lambda r: (r["attendance_pct"], r["name"]))
    staff.sort(key=lambda r: (r["attendance_pct"], r["name"]))

    return {
        "month": month,
        "working_days": working_days,
        "summary": {
            "managers_total": len(managers),
            "managers_avg_pct": round(sum(r["attendance_pct"] for r in managers) / len(managers), 1) if managers else 0,
            "staff_total": len(staff),
            "staff_avg_pct": round(sum(r["attendance_pct"] for r in staff) / len(staff), 1) if staff else 0,
        },
        "managers": managers,
        "staff": staff,
    }


# ── Export attendance as CSV ──────────────────────────────────────────────────

@router.get("/admin/attendance/export")
def admin_attendance_export(
    view: str = Query("live"),
    role: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    zone: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    week_start: Optional[str] = Query(None),
    week_end: Optional[str] = Query(None),
    month: Optional[str] = Query(None),
    _=Depends(get_current_admin),
):
    if view == "weekly":
        days = _date_range(week_start, week_end, None)
        data = admin_attendance_weekly.__wrapped__ if hasattr(admin_attendance_weekly, "__wrapped__") else None
    elif view == "monthly":
        if not month:
            month = date.today().strftime("%Y-%m")
        days = _date_range(None, None, month)
    else:
        days = [_today()]

    sessions = read_json("attendance_sessions.json")
    alerts = read_json("attendance_alerts.json")

    sessions_by_user_date: dict[str, set[str]] = {}
    late_by_user_date: dict[str, set[str]] = {}
    outside_by_user_date: dict[str, set[str]] = {}
    hours_by_user: dict[str, float] = {}
    last_ci: dict[str, str] = {}
    last_co: dict[str, str] = {}

    for s in sessions:
        sess_date = _safe(s.get("attendance_date"))
        if sess_date not in days:
            continue
        ec = _safe(s.get("employee_code"))
        sid = _safe(s.get("staff_id"))
        for key in [k for k in [ec, sid] if k]:
            sessions_by_user_date.setdefault(key, set()).add(sess_date)
            ci = s.get("check_in_time") or ""
            try:
                d = datetime.fromisoformat(ci.replace("Z", "+00:00"))
                if d.hour > 10 or (d.hour == 10 and d.minute > 15):
                    late_by_user_date.setdefault(key, set()).add(sess_date)
                ci_str = d.strftime("%H:%M")
                if key not in last_ci:
                    last_ci[key] = ci_str
            except Exception:
                pass
            co = s.get("check_out_time") or ""
            try:
                d2 = datetime.fromisoformat(co.replace("Z", "+00:00"))
                last_co[key] = d2.strftime("%H:%M")
            except Exception:
                pass
            if s.get("check_in_geofence_status") == "outside":
                outside_by_user_date.setdefault(key, set()).add(sess_date)
            hours_by_user[key] = hours_by_user.get(key, 0.0) + float(s.get("total_hours") or 0)

    alert_by_user: dict[str, dict] = {}
    for a in alerts:
        rid = _safe(a.get("recipient_id"))
        if rid:
            existing = alert_by_user.get(rid)
            if not existing or a.get("created_at", "") > existing.get("created_at", ""):
                alert_by_user[rid] = a

    roster = _build_roster(role, store_code, department, zone, None)
    is_range = view in ("weekly", "monthly")
    working_days = len(days) if not is_range else sum(1 for d in days if date.fromisoformat(d).weekday() < 6)

    output = io.StringIO()
    if is_range:
        fieldnames = ["Name", "Employee Code", "Role", "Store", "Zone", "Department",
                      "Working Days", "Present Days", "Absent Days", "Late Days",
                      "Outside Geofence Days", "Total Hours", "Attendance %",
                      "Alert Status"]
    else:
        fieldnames = ["Name", "Employee Code", "Role", "Store", "Zone", "Department",
                      "Manager", "Status", "Check-in", "Check-out", "Total Hours",
                      "Geofence", "Alert Status"]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for user in roster:
        ec = _safe(user.get("employee_code"))
        uid = _safe(user.get("id"))
        lookup_keys = [k for k in [ec, uid] if k]
        present_dates: set[str] = set()
        late_dates: set[str] = set()
        outside_dates: set[str] = set()
        total_h = 0.0
        for k in lookup_keys:
            present_dates |= sessions_by_user_date.get(k, set())
            late_dates |= late_by_user_date.get(k, set())
            outside_dates |= outside_by_user_date.get(k, set())
            total_h = max(total_h, hours_by_user.get(k, 0.0))

        present_days = len(present_dates)
        att_status = "Present" if present_dates else "Absent"
        absent_days = max(0, working_days - present_days)
        att_pct = round((present_days / working_days * 100) if working_days else 0, 1)

        if status and att_status.lower() != status.lower():
            continue

        ua = alert_by_user.get(uid)
        alert_status = ua.get("reply_status", "pending") if ua else "No Alert"

        if is_range:
            writer.writerow({
                "Name": user.get("full_name", ""),
                "Employee Code": ec,
                "Role": user.get("role", ""),
                "Store": user.get("store_name", "") or _safe(user.get("store_code")),
                "Zone": user.get("zone", ""),
                "Department": user.get("department", ""),
                "Working Days": working_days,
                "Present Days": present_days,
                "Absent Days": absent_days,
                "Late Days": len(late_dates),
                "Outside Geofence Days": len(outside_dates),
                "Total Hours": round(total_h, 1),
                "Attendance %": f"{att_pct}%",
                "Alert Status": alert_status,
            })
        else:
            ci_key = next((k for k in lookup_keys if k in last_ci), None)
            co_key = next((k for k in lookup_keys if k in last_co), None)
            outside_today = bool(outside_dates)
            writer.writerow({
                "Name": user.get("full_name", ""),
                "Employee Code": ec,
                "Role": user.get("role", ""),
                "Store": user.get("store_name", "") or _safe(user.get("store_code")),
                "Zone": user.get("zone", ""),
                "Department": user.get("department", ""),
                "Manager": user.get("manager_name", ""),
                "Status": att_status,
                "Check-in": last_ci.get(ci_key, "—") if ci_key else "—",
                "Check-out": last_co.get(co_key, "—") if co_key else "—",
                "Total Hours": round(total_h, 1),
                "Geofence": "Outside" if outside_today else ("Inside" if present_dates else "—"),
                "Alert Status": alert_status,
            })

    output.seek(0)
    filename = f"attendance_{view}_{date.today().isoformat()}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
