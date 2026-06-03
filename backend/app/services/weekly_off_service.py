from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from calendar import monthrange

from fastapi import HTTPException

from app.core.json_store import read_json, write_json


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def today_iso() -> str:
    return date.today().isoformat()


def make_id(prefix: str, staff_id: str) -> str:
    stamp = datetime.utcnow().strftime("%Y-%m-%d-%H%M%S%f")
    return f"{prefix}-{staff_id}-{stamp}"


def safe_parse_date(value: str | None):
    if not value:
        return None
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def normalize_off_date(item: dict) -> str | None:
    value = (
        item.get("off_date")
        or item.get("target_date")
        or item.get("date")
        or item.get("weekly_off_date")
    )
    parsed = safe_parse_date(value)
    if not parsed:
        return None
    return parsed.isoformat()


def read_users() -> list[dict]:
    return read_json("users.json")


def read_weekly_offs() -> list[dict]:
    return read_json("weekly_offs.json")


def save_weekly_offs(data: list[dict]) -> None:
    write_json("weekly_offs.json", data)


def read_change_requests() -> list[dict]:
    return read_json("weekly_off_change_requests.json")


def save_change_requests(data: list[dict]) -> None:
    write_json("weekly_off_change_requests.json", data)


def get_staff_users() -> list[dict]:
    return [
        u for u in read_users()
        if u.get("role") == "STAFF" and u.get("status") == "active"
    ]


def get_staff_lookup() -> dict[str, dict]:
    lookup: dict[str, dict] = {}
    for staff in get_staff_users():
        lookup[str(staff.get("id"))] = staff
        if staff.get("employee_code"):
            lookup[f"emp:{staff.get('employee_code')}"] = staff
    return lookup


def normalize_weekly_off(item: dict, staff_lookup: dict[str, dict] | None = None) -> dict | None:
    off_date = normalize_off_date(item)
    if not off_date:
        return None

    staff = None
    if staff_lookup:
        if item.get("staff_id"):
            staff = staff_lookup.get(str(item.get("staff_id")))
        if not staff and item.get("employee_code"):
            staff = staff_lookup.get(f"emp:{item.get('employee_code')}")

    return {
        "id": item.get("id") or f"woff-{item.get('staff_id') or item.get('employee_code')}-{off_date}",
        "staff_id": item.get("staff_id") or (staff.get("id") if staff else None),
        "employee_code": str(item.get("employee_code") or (staff.get("employee_code") if staff else "")),
        "staff_name": (
            item.get("staff_name") or item.get("employee_name") or item.get("full_name")
            or (staff.get("full_name") if staff else None)
        ),
        "store_id": item.get("store_id") or (staff.get("store_id") if staff else None),
        "store_code": str(item.get("store_code") or (staff.get("store_code") if staff else "")),
        "store_name": item.get("store_name") or (staff.get("store_name") if staff else None),
        "manager_id": item.get("manager_id") or (staff.get("manager_id") if staff else None),
        "manager_name": item.get("manager_name") or (staff.get("manager_name") if staff else None),
        "department": item.get("department") or (staff.get("department") if staff else None),
        "designation": item.get("designation") or (staff.get("designation") if staff else None),
        "off_date": off_date,
        "off_type": item.get("off_type") or "weekly_off",
        "source": item.get("source") or item.get("created_from") or "imported",
        "status": item.get("status") or "active",
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
    }


def get_normalized_weekly_offs() -> list[dict]:
    lookup = get_staff_lookup()
    result = []
    for item in read_weekly_offs():
        normalized = normalize_weekly_off(item, lookup)
        if normalized:
            result.append(normalized)
    return result


def get_staff_weekly_offs(staff: dict) -> list[dict]:
    offs = [
        item for item in get_normalized_weekly_offs()
        if (
            item.get("staff_id") == staff.get("id")
            or str(item.get("employee_code")) == str(staff.get("employee_code"))
        )
        and item.get("status") == "active"
    ]
    return sorted(offs, key=lambda x: x.get("off_date") or "")


def get_staff_today_weekly_off(staff: dict) -> dict:
    today = today_iso()
    offs = [x for x in get_staff_weekly_offs(staff) if x.get("off_date") == today]
    return {
        "date": today,
        "is_weekly_off_today": len(offs) > 0,
        "weekly_off": offs[0] if offs else None,
    }


def get_staff_monthly_weekly_offs(staff: dict, year: int, month: int) -> dict:
    prefix = f"{year}-{month:02d}"
    offs = [x for x in get_staff_weekly_offs(staff) if str(x.get("off_date") or "").startswith(prefix)]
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
        "total_weekly_offs": len(offs),
        "weekly_offs": offs,
    }


def get_manager_today_weekly_offs(manager: dict) -> dict:
    today = today_iso()
    offs = [
        x for x in get_normalized_weekly_offs()
        if x.get("off_date") == today
        and str(x.get("store_code")) == str(manager.get("store_code"))
        and x.get("status") == "active"
    ]
    return {
        "date": today,
        "manager": {
            "id": manager.get("id"),
            "full_name": manager.get("full_name"),
            "store_code": manager.get("store_code"),
            "store_name": manager.get("store_name"),
        },
        "count": len(offs),
        "employees_on_weekly_off": offs,
    }


def get_manager_upcoming_weekly_offs(manager: dict, days: int = 7) -> dict:
    days = max(min(days, 31), 1)
    start = date.today()
    end = start + timedelta(days=days)
    offs = []
    for item in get_normalized_weekly_offs():
        off_date = safe_parse_date(item.get("off_date"))
        if off_date and start <= off_date <= end and str(item.get("store_code")) == str(manager.get("store_code")):
            offs.append(item)
    offs.sort(key=lambda x: x.get("off_date") or "")
    grouped: dict[str, list] = defaultdict(list)
    for item in offs:
        grouped[item.get("off_date")].append(item)
    return {
        "from_date": start.isoformat(),
        "to_date": end.isoformat(),
        "store_code": manager.get("store_code"),
        "total": len(offs),
        "date_wise": [
            {"date": d, "count": len(records), "employees": records}
            for d, records in grouped.items()
        ],
    }


def get_manager_monthly_weekly_offs(manager: dict, year: int, month: int) -> dict:
    prefix = f"{year}-{month:02d}"
    offs = [
        x for x in get_normalized_weekly_offs()
        if str(x.get("off_date") or "").startswith(prefix)
        and str(x.get("store_code")) == str(manager.get("store_code"))
        and x.get("status") == "active"
    ]
    grouped: dict[str, list] = defaultdict(list)
    for item in offs:
        grouped[item.get("off_date")].append(item)
    return {
        "year": year,
        "month": month,
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "total_weekly_offs": len(offs),
        "date_wise": [
            {"date": d, "count": len(records), "employees": records}
            for d, records in sorted(grouped.items())
        ],
        "records": sorted(offs, key=lambda x: x.get("off_date") or ""),
    }


def get_manager_manpower_risk(manager: dict, year: int, month: int) -> dict:
    team = [u for u in get_staff_users() if str(u.get("store_code")) == str(manager.get("store_code"))]
    team_count = len(team)
    monthly = get_manager_monthly_weekly_offs(manager, year, month)
    risk_rows = []
    for row in monthly["date_wise"]:
        off_count = row["count"]
        available_count = max(team_count - off_count, 0)
        off_pct = round((off_count / team_count) * 100, 2) if team_count else 0
        risk = "high" if off_pct >= 40 else "medium" if off_pct >= 25 else "low"
        risk_rows.append({
            "date": row["date"],
            "team_count": team_count,
            "weekly_off_count": off_count,
            "available_count": available_count,
            "off_percentage": off_pct,
            "risk_level": risk,
            "employees_on_weekly_off": row["employees"],
        })
    return {
        "year": year,
        "month": month,
        "manager_id": manager.get("id"),
        "store_code": manager.get("store_code"),
        "store_name": manager.get("store_name"),
        "team_count": team_count,
        "high_risk_days": len([r for r in risk_rows if r["risk_level"] == "high"]),
        "medium_risk_days": len([r for r in risk_rows if r["risk_level"] == "medium"]),
        "low_risk_days": len([r for r in risk_rows if r["risk_level"] == "low"]),
        "risk_rows": risk_rows,
    }


def create_weekly_off_change_request(staff: dict, payload: dict) -> dict:
    current_off_date = payload.get("current_off_date")
    requested_off_date = payload.get("requested_off_date")
    if not safe_parse_date(current_off_date) or not safe_parse_date(requested_off_date):
        raise HTTPException(status_code=400, detail="Dates must be in YYYY-MM-DD format.")
    staff_offs = get_staff_weekly_offs(staff)
    existing = next((x for x in staff_offs if x.get("off_date") == current_off_date), None)
    if not existing:
        raise HTTPException(status_code=400, detail="Current weekly off date not found for this staff.")
    requests = read_change_requests()
    request = {
        "id": make_id("woff-change", staff.get("id") or ""),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_id": staff.get("store_id"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "current_off_date": current_off_date,
        "requested_off_date": requested_off_date,
        "reason": payload.get("reason"),
        "proof_url": payload.get("proof_url"),
        "status": "pending",
        "manager_remarks": None,
        "approved_by": None,
        "approved_by_name": None,
        "approved_at": None,
        "rejected_by": None,
        "rejected_by_name": None,
        "rejected_at": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    requests.append(request)
    save_change_requests(requests)
    return request


def get_manager_weekly_off_change_requests(manager: dict) -> list[dict]:
    return sorted(
        [x for x in read_change_requests() if str(x.get("store_code")) == str(manager.get("store_code"))],
        key=lambda x: x.get("created_at") or "",
        reverse=True,
    )


def get_admin_weekly_off_change_requests() -> list[dict]:
    return sorted(read_change_requests(), key=lambda x: x.get("created_at") or "", reverse=True)


def approve_weekly_off_change_request(manager: dict, request_id: str, remarks: str | None = None) -> dict:
    requests = read_change_requests()
    index = next((i for i, x in enumerate(requests) if x.get("id") == request_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Weekly-off change request not found.")
    request = requests[index]
    if str(request.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This request does not belong to your store.")
    if request.get("status") != "pending":
        raise HTTPException(status_code=400, detail="Only pending requests can be approved.")

    # Update the weekly_offs.json record in place
    weekly_offs = read_weekly_offs()
    changed = False
    for i, item in enumerate(weekly_offs):
        item_date = normalize_off_date(item)
        same_staff = (
            item.get("staff_id") == request.get("staff_id")
            or str(item.get("employee_code")) == str(request.get("employee_code"))
        )
        if same_staff and item_date == request.get("current_off_date"):
            weekly_offs[i] = {
                **item,
                "off_date": request.get("requested_off_date"),
                "target_date": request.get("requested_off_date"),
                "status": "active",
                "updated_at": now_iso(),
                "changed_from_date": request.get("current_off_date"),
                "change_request_id": request_id,
            }
            changed = True
            break
    if not changed:
        raise HTTPException(status_code=400, detail="Original weekly-off record not found. Cannot approve change.")
    save_weekly_offs(weekly_offs)

    requests[index] = {
        **request,
        "status": "approved",
        "manager_remarks": remarks,
        "approved_by": manager.get("id"),
        "approved_by_name": manager.get("full_name"),
        "approved_at": now_iso(),
        "updated_at": now_iso(),
    }
    save_change_requests(requests)
    return requests[index]


def reject_weekly_off_change_request(manager: dict, request_id: str, remarks: str | None = None) -> dict:
    requests = read_change_requests()
    index = next((i for i, x in enumerate(requests) if x.get("id") == request_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Weekly-off change request not found.")
    request = requests[index]
    if str(request.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This request does not belong to your store.")
    if request.get("status") != "pending":
        raise HTTPException(status_code=400, detail="Only pending requests can be rejected.")
    requests[index] = {
        **request,
        "status": "rejected",
        "manager_remarks": remarks,
        "rejected_by": manager.get("id"),
        "rejected_by_name": manager.get("full_name"),
        "rejected_at": now_iso(),
        "updated_at": now_iso(),
    }
    save_change_requests(requests)
    return requests[index]


def get_admin_today_weekly_offs() -> dict:
    today = today_iso()
    offs = [x for x in get_normalized_weekly_offs() if x.get("off_date") == today and x.get("status") == "active"]
    store_map: dict[str, list] = defaultdict(list)
    for item in offs:
        store_map[item.get("store_code") or ""].append(item)
    return {
        "date": today,
        "total_weekly_offs_today": len(offs),
        "store_wise": [
            {"store_code": sc, "count": len(records), "employees": records}
            for sc, records in sorted(store_map.items())
        ],
        "records": offs,
    }


def get_admin_monthly_weekly_offs(year: int, month: int) -> dict:
    prefix = f"{year}-{month:02d}"
    offs = [
        x for x in get_normalized_weekly_offs()
        if str(x.get("off_date") or "").startswith(prefix) and x.get("status") == "active"
    ]
    date_map: dict[str, list] = defaultdict(list)
    store_map: dict[str, list] = defaultdict(list)
    for item in offs:
        date_map[item.get("off_date") or ""].append(item)
        store_map[item.get("store_code") or ""].append(item)
    return {
        "year": year,
        "month": month,
        "total_weekly_offs": len(offs),
        "date_wise": [
            {"date": d, "count": len(records), "employees": records}
            for d, records in sorted(date_map.items())
        ],
        "store_wise": [
            {"store_code": sc, "count": len(records), "employees": records}
            for sc, records in sorted(store_map.items())
        ],
        "records": sorted(offs, key=lambda x: x.get("off_date") or ""),
    }


def get_admin_store_summary(year: int, month: int) -> dict:
    staff_list = get_staff_users()
    monthly = get_admin_monthly_weekly_offs(year, month)
    staff_by_store: dict[str, list] = defaultdict(list)
    for emp in staff_list:
        staff_by_store[str(emp.get("store_code") or "")].append(emp)
    offs_by_store: dict[str, list] = defaultdict(list)
    for item in monthly["records"]:
        offs_by_store[str(item.get("store_code") or "")].append(item)
    all_codes = sorted(set(staff_by_store.keys()) | set(offs_by_store.keys()))
    rows = []
    for sc in all_codes:
        store_staff = staff_by_store.get(sc, [])
        store_offs = offs_by_store.get(sc, [])
        tc = len(store_staff)
        rows.append({
            "store_code": sc,
            "store_name": store_staff[0].get("store_name") if store_staff else None,
            "team_count": tc,
            "weekly_off_count": len(store_offs),
            "average_weekly_offs_per_employee": round(len(store_offs) / tc, 2) if tc else 0,
        })
    return {"year": year, "month": month, "stores": rows}
