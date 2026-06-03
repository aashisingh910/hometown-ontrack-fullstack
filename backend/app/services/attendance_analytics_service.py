from __future__ import annotations

from collections import defaultdict
from calendar import monthrange
from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json


def safe_parse_date(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except Exception:
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except Exception:
            return None


def safe_parse_datetime(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


def get_month_dates(year: int, month: int) -> list[str]:
    total_days = monthrange(year, month)[1]
    return [date(year, month, day).isoformat() for day in range(1, total_days + 1)]


def get_staff_users() -> list[dict]:
    return [
        u for u in read_json("users.json")
        if u.get("role") == "STAFF" and u.get("status") == "active"
    ]


def get_staff_by_id(staff_id: str) -> dict:
    staff = next((u for u in get_staff_users() if u.get("id") == staff_id), None)
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    return staff


def filter_sessions(
    year: int,
    month: int,
    staff_id: str | None = None,
    store_code: str | None = None,
) -> list[dict]:
    prefix = f"{year}-{month:02d}"
    result = []
    for session in read_json("attendance_sessions.json"):
        attendance_date = session.get("attendance_date")
        if not attendance_date:
            parsed = safe_parse_date(session.get("check_in_time"))
            attendance_date = parsed.isoformat() if parsed else None
        if not attendance_date or not str(attendance_date).startswith(prefix):
            continue
        if staff_id and session.get("staff_id") != staff_id:
            continue
        if store_code and str(session.get("store_code")) != str(store_code):
            continue
        if not session.get("check_in_time"):
            continue
        result.append(session)
    return result


def filter_weekly_offs(
    year: int,
    month: int,
    staff_id: str | None = None,
    store_code: str | None = None,
) -> list[dict]:
    prefix = f"{year}-{month:02d}"
    result = []
    for item in read_json("weekly_offs.json"):
        off_date = item.get("off_date") or item.get("target_date") or item.get("date")
        if not off_date or not str(off_date).startswith(prefix):
            continue
        if staff_id and item.get("staff_id") != staff_id:
            continue
        if store_code and str(item.get("store_code")) != str(store_code):
            continue
        result.append(item)
    return result


def filter_leaves(
    year: int,
    month: int,
    staff_id: str | None = None,
    store_code: str | None = None,
) -> list[dict]:
    prefix = f"{year}-{month:02d}"
    result = []
    for item in read_json("leave_requests.json"):
        if item.get("status") not in ("approved", "pending", None):
            continue
        from_date = item.get("from_date") or item.get("leave_date") or item.get("date")
        to_date = item.get("to_date") or from_date
        if not from_date:
            continue
        if not str(from_date).startswith(prefix) and not str(to_date or "").startswith(prefix):
            continue
        if staff_id and item.get("staff_id") != staff_id:
            continue
        if store_code and str(item.get("store_code")) != str(store_code):
            continue
        result.append(item)
    return result


def build_daily_attendance_graph(
    year: int,
    month: int,
    staff_id: str | None = None,
    store_code: str | None = None,
) -> dict:
    month_dates = get_month_dates(year, month)
    sessions = filter_sessions(year=year, month=month, staff_id=staff_id, store_code=store_code)
    weekly_offs = filter_weekly_offs(year=year, month=month, staff_id=staff_id, store_code=store_code)
    leaves = filter_leaves(year=year, month=month, staff_id=staff_id, store_code=store_code)

    sessions_by_date: dict[str, list[dict]] = defaultdict(list)
    weekly_off_dates: set[str] = set()
    leave_dates: set[str] = set()

    for session in sessions:
        attendance_date = session.get("attendance_date")
        if not attendance_date:
            parsed = safe_parse_date(session.get("check_in_time"))
            attendance_date = parsed.isoformat() if parsed else None
        if attendance_date:
            sessions_by_date[attendance_date].append(session)

    for item in weekly_offs:
        off_date = item.get("off_date") or item.get("target_date") or item.get("date")
        if off_date:
            weekly_off_dates.add(str(off_date))

    for item in leaves:
        from_date = item.get("from_date") or item.get("leave_date") or item.get("date")
        to_date = item.get("to_date") or from_date
        parsed_from = safe_parse_date(from_date)
        parsed_to = safe_parse_date(to_date)
        if not parsed_from:
            continue
        if not parsed_to:
            parsed_to = parsed_from
        current = parsed_from
        while current <= parsed_to:
            if current.year == year and current.month == month:
                leave_dates.add(current.isoformat())
            current = date.fromordinal(current.toordinal() + 1)

    today = date.today()
    daily_rows = []

    for day in month_dates:
        day_date = safe_parse_date(day)
        day_sessions = sessions_by_date.get(day, [])
        total_minutes = sum(int(s.get("total_minutes") or 0) for s in day_sessions)

        check_ins = [
            safe_parse_datetime(s.get("check_in_time"))
            for s in day_sessions
            if safe_parse_datetime(s.get("check_in_time"))
        ]
        check_outs = [
            safe_parse_datetime(s.get("check_out_time"))
            for s in day_sessions
            if safe_parse_datetime(s.get("check_out_time"))
        ]
        auto_checkout_count = sum(1 for s in day_sessions if s.get("auto_checkout") is True)
        outside_geofence_count = sum(
            1 for s in day_sessions
            if s.get("check_in_geofence_status") == "outside"
            or s.get("check_out_geofence_status") == "outside"
        )

        if day_sessions:
            status = "present"
        elif day in weekly_off_dates:
            status = "weekly_off"
        elif day in leave_dates:
            status = "leave"
        elif day_date and day_date > today:
            status = "upcoming"
        else:
            status = "absent"

        daily_rows.append({
            "date": day,
            "status": status,
            "sessions": len(day_sessions),
            "total_minutes": total_minutes,
            "total_hours": round(total_minutes / 60, 2),
            "first_check_in": min(check_ins).isoformat() if check_ins else None,
            "last_check_out": max(check_outs).isoformat() if check_outs else None,
            "auto_checkout_count": auto_checkout_count,
            "outside_geofence_count": outside_geofence_count,
            "records": day_sessions,
        })

    present_days = sum(1 for r in daily_rows if r["status"] == "present")
    absent_days = sum(1 for r in daily_rows if r["status"] == "absent")
    weekly_off_days = sum(1 for r in daily_rows if r["status"] == "weekly_off")
    leave_days = sum(1 for r in daily_rows if r["status"] == "leave")
    total_minutes = sum(r["total_minutes"] for r in daily_rows)
    total_hours = round(total_minutes / 60, 2)
    total_sessions = sum(r["sessions"] for r in daily_rows)
    total_auto = sum(r["auto_checkout_count"] for r in daily_rows)
    total_outside = sum(r["outside_geofence_count"] for r in daily_rows)

    return {
        "year": year,
        "month": month,
        "staff_id": staff_id,
        "store_code": store_code,
        "summary": {
            "present_days": present_days,
            "absent_days": absent_days,
            "weekly_off_days": weekly_off_days,
            "leave_days": leave_days,
            "total_sessions": total_sessions,
            "total_minutes": total_minutes,
            "total_hours": total_hours,
            "auto_checkout_count": total_auto,
            "outside_geofence_count": total_outside,
            "average_hours_per_present_day": round(total_hours / present_days, 2) if present_days else 0,
        },
        "daily": daily_rows,
    }


def get_staff_attendance_summary(staff: dict, year: int, month: int) -> dict:
    return build_daily_attendance_graph(year=year, month=month, staff_id=staff.get("id"))


def get_staff_attendance_month_wise(staff: dict, year: int, month: int) -> dict:
    graph = get_staff_attendance_summary(staff, year, month)
    return {
        "year": year,
        "month": month,
        "staff": {
            "id": staff.get("id"),
            "employee_code": staff.get("employee_code"),
            "full_name": staff.get("full_name"),
            "store_code": staff.get("store_code"),
            "store_name": staff.get("store_name"),
            "manager_name": staff.get("manager_name"),
        },
        "summary": graph["summary"],
        "records": graph["daily"],
    }


def get_manager_attendance_summary(manager: dict, year: int, month: int) -> dict:
    store_code = str(manager.get("store_code"))
    graph = build_daily_attendance_graph(year=year, month=month, store_code=store_code)

    staff_list = [u for u in get_staff_users() if str(u.get("store_code")) == store_code]
    employee_summaries = []
    for employee in staff_list:
        eg = build_daily_attendance_graph(year=year, month=month, staff_id=employee.get("id"))
        employee_summaries.append({
            "staff_id": employee.get("id"),
            "employee_code": employee.get("employee_code"),
            "full_name": employee.get("full_name"),
            "department": employee.get("department"),
            "designation": employee.get("designation"),
            "summary": eg["summary"],
        })

    return {
        "year": year,
        "month": month,
        "manager": {
            "id": manager.get("id"),
            "full_name": manager.get("full_name"),
            "store_code": manager.get("store_code"),
            "store_name": manager.get("store_name"),
        },
        "store_summary": graph["summary"],
        "daily": graph["daily"],
        "employees": employee_summaries,
    }


def get_manager_employee_attendance_graph(
    manager: dict,
    staff_id: str,
    year: int,
    month: int,
) -> dict:
    staff = get_staff_by_id(staff_id)
    if str(staff.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This employee does not belong to your store.")
    return get_staff_attendance_month_wise(staff, year, month)


def get_admin_attendance_summary(year: int, month: int) -> dict:
    all_graph = build_daily_attendance_graph(year=year, month=month)
    staff_list = get_staff_users()
    stores = read_json("stores.json")

    store_summaries = []
    for store in stores:
        sc = str(store.get("store_code"))
        sg = build_daily_attendance_graph(year=year, month=month, store_code=sc)
        store_staff_count = sum(1 for u in staff_list if str(u.get("store_code")) == sc)
        store_summaries.append({
            "store_id": store.get("id"),
            "store_code": sc,
            "store_name": store.get("store_name"),
            "city": store.get("city"),
            "zone": store.get("zone"),
            "staff_count": store_staff_count,
            "summary": sg["summary"],
        })

    dept_map: dict[str, list[dict]] = defaultdict(list)
    for employee in staff_list:
        dept = employee.get("department") or "UNKNOWN"
        eg = build_daily_attendance_graph(year=year, month=month, staff_id=employee.get("id"))
        dept_map[dept].append(eg["summary"])

    department_summaries = [
        {
            "department": dept,
            "employee_count": len(summaries),
            "present_days": sum(s["present_days"] for s in summaries),
            "absent_days": sum(s["absent_days"] for s in summaries),
            "total_hours": round(sum(s["total_hours"] for s in summaries), 2),
            "auto_checkout_count": sum(s["auto_checkout_count"] for s in summaries),
        }
        for dept, summaries in dept_map.items()
    ]

    return {
        "year": year,
        "month": month,
        "overall_summary": all_graph["summary"],
        "daily": all_graph["daily"],
        "store_summaries": store_summaries,
        "department_summaries": department_summaries,
    }
