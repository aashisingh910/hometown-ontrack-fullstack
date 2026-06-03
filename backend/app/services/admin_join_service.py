"""
Admin Join Service — enriched responses for Attendance, Targets, Incentives,
Courses, Checklists, Reports APIs that join real employee/store data.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

from app.core.json_store import read_json


def _profiles() -> dict:
    return {p["employee_code"]: p for p in read_json("employee_profiles.json")}


def _cls_map() -> dict:
    return {c["employee_number"]: c for c in read_json("employee_role_classifications.json")}


def _stores() -> dict:
    return {s["site_code"]: s for s in read_json("stores.json")}


def _emp_store() -> dict:
    return {m["employee_number"]: m for m in read_json("employee_store_mapping.json")}


def _mgr_map_by_sc() -> dict:
    """site_code → list of managers"""
    out: dict[str, list] = defaultdict(list)
    for m in read_json("manager_store_mapping.json"):
        out[m["site_code"]].append(m)
    return out


def _store_karta(mgr_map: dict) -> dict:
    """site_code → store_karta manager"""
    return {
        sc: next((m for m in mgrs if m["manager_role"] == "store_manager"), mgrs[0] if mgrs else {})
        for sc, mgrs in mgr_map.items()
    }


# ── Step 21: Attendance (joined) ─────────────────────────────────────────────

def get_attendance_joined(
    period: str | None = None,
    site_code: str | None = None,
    department: str | None = None,
    page: int = 1,
    limit: int = 50,
) -> dict:
    sessions  = read_json("attendance_sessions.json")
    profiles  = _profiles()
    cls_map   = _cls_map()
    stores    = _stores()
    emp_store = _emp_store()
    mgr_sc    = _mgr_map_by_sc()
    karta     = _store_karta(mgr_sc)

    today = str(date.today())
    target_period = period or today[:7]

    rows = []
    for s in sessions:
        att_date = str(s.get("attendance_date") or s.get("date") or
                       s.get("check_in_time", ""))[:10]
        if att_date[:7] != target_period:
            continue

        code  = s.get("staff_id") or s.get("employee_number") or s.get("user_id", "")
        p     = profiles.get(code, {})
        cls   = cls_map.get(code, {})
        esm   = emp_store.get(code, {})
        sc    = esm.get("site_code") or p.get("site_code", "")
        store = stores.get(sc, {})
        mgr   = karta.get(sc, {})

        if site_code and sc != site_code:
            continue
        if department and p.get("department", "") != department:
            continue

        rows.append({
            "attendance_id":    s.get("id", ""),
            "attendance_date":  att_date,
            "employee_number":  code,
            "employee_name":    p.get("full_name") or s.get("staff_name", code),
            "store_id":         store.get("id", f"store-{sc}"),
            "site_code":        sc,
            "store_name":       store.get("store_name", ""),
            "city":             store.get("city", p.get("city", "")),
            "zone":             store.get("zone", p.get("zone", "")),
            "department":       p.get("department", ""),
            "job_title":        p.get("job_title", ""),
            "role":             cls.get("role", ""),
            "manager_name":     mgr.get("manager_name"),
            "manager_number":   mgr.get("manager_employee_number"),
            "check_in":         s.get("check_in_time"),
            "check_out":        s.get("check_out_time"),
            "attendance_status":s.get("status") or ("present" if s.get("check_in_time") else "absent"),
            "geofence_status":  s.get("geofence_status") or
                                ("inside" if s.get("is_inside_geofence") else "outside"),
            "check_in_distance_meters": s.get("check_in_distance_meters"),
            "data_source":      "seeded" if not s.get("check_in_time") else "real",
        })

    # Add absent rows for employees with no session today (if checking current day)
    if period is None or period == today[:7]:
        session_codes = {r["employee_number"] for r in rows if r["attendance_date"] == today}
        for code, p in profiles.items():
            if code in session_codes:
                continue
            esm   = emp_store.get(code, {})
            sc    = esm.get("site_code") or p.get("site_code", "")
            store = stores.get(sc, {})
            cls   = cls_map.get(code, {})
            if site_code and sc != site_code:
                continue
            if department and p.get("department", "") != department:
                continue
            mgr = karta.get(sc, {})
            rows.append({
                "attendance_id":    None,
                "attendance_date":  today,
                "employee_number":  code,
                "employee_name":    p.get("full_name", code),
                "store_id":         store.get("id", f"store-{sc}"),
                "site_code":        sc,
                "store_name":       store.get("store_name", ""),
                "city":             store.get("city", ""),
                "zone":             store.get("zone", ""),
                "department":       p.get("department", ""),
                "job_title":        p.get("job_title", ""),
                "role":             cls.get("role", ""),
                "manager_name":     mgr.get("manager_name"),
                "manager_number":   mgr.get("manager_employee_number"),
                "check_in":         None,
                "check_out":        None,
                "attendance_status":"absent",
                "geofence_status":  None,
                "check_in_distance_meters": None,
                "data_source":      "seeded",
            })

    rows.sort(key=lambda r: (r["site_code"], r["employee_name"]))
    total   = len(rows)
    offset  = (page - 1) * limit
    return {
        "items": rows[offset: offset + limit],
        "pagination": {"page": page, "limit": limit, "total": total,
                       "total_pages": max(1, -(-total // limit))},
        "summary": {
            "present": sum(1 for r in rows if r["attendance_status"] == "present"),
            "absent":  sum(1 for r in rows if r["attendance_status"] == "absent"),
            "total":   total,
        },
    }


# ── Step 22: Targets (joined) ─────────────────────────────────────────────────

def get_targets_joined(
    period_id: str = "2026-05",
    site_code: str | None = None,
    department: str | None = None,
    role: str | None = None,
    level: str = "employee",  # "store" | "employee"
    page: int = 1,
    limit: int = 50,
) -> dict:

    if level == "store":
        store_targets = read_json("store_targets.json")
        stores        = _stores()
        mgr_sc        = _mgr_map_by_sc()
        karta         = _store_karta(mgr_sc)

        rows = [t for t in store_targets if t.get("period_id") == period_id]
        if site_code:
            rows = [t for t in rows if t["site_code"] == site_code]

        enriched = []
        for t in rows:
            sc    = t["site_code"]
            store = stores.get(sc, {})
            mgr   = karta.get(sc, {})
            enriched.append({
                **t,
                "store_full_name":  store.get("store_name", t.get("store_name", "")),
                "address":          store.get("address", ""),
                "geofence_status":  store.get("geo_status", ""),
                "zone":             store.get("zone", t.get("zone", "")),
                "manager_name":     mgr.get("manager_name", t.get("manager_name", "")),
                "manager_number":   mgr.get("manager_employee_number"),
            })
        enriched.sort(key=lambda r: -r.get("achievement_percentage", 0))
        total = len(enriched)
        offset = (page - 1) * limit
        return {
            "items": enriched[offset: offset + limit],
            "pagination": {"page": page, "limit": limit, "total": total,
                           "total_pages": max(1, -(-total // limit))},
            "summary": {
                "total_target":   sum(t["target_amount"] for t in enriched),
                "total_achieved": sum(t["achieved_amount"] for t in enriched),
                "stores":         len(enriched),
                "above_90":       sum(1 for t in enriched if t.get("achievement_percentage", 0) >= 90),
                "below_70":       sum(1 for t in enriched if t.get("achievement_percentage", 0) < 70),
            },
        }

    # Employee targets
    emp_targets = read_json("employee_targets.json")
    profiles    = _profiles()
    stores      = _stores()
    emp_store   = _emp_store()
    mgr_sc      = _mgr_map_by_sc()
    karta       = _store_karta(mgr_sc)

    rows = [t for t in emp_targets if t.get("period_id") == period_id]
    if site_code:
        rows = [t for t in rows if t["site_code"] == site_code]
    if department:
        rows = [t for t in rows if t.get("department") == department]
    if role:
        rows = [t for t in rows if t.get("role") == role]

    enriched = []
    for t in rows:
        code  = t["employee_number"]
        p     = profiles.get(code, {})
        sc    = t.get("site_code", "")
        store = stores.get(sc, {})
        mgr   = karta.get(sc, {})

        enriched.append({
            **t,
            "email":          p.get("email", ""),
            "mobile":         p.get("mobile", ""),
            "band":           p.get("band", ""),
            "store_full_name":store.get("store_name", t.get("store_name", "")),
            "city":           store.get("city", ""),
            "zone":           store.get("zone", ""),
            "state":          store.get("state", ""),
            "manager_name":   mgr.get("manager_name"),
            "manager_number": mgr.get("manager_employee_number"),
        })

    enriched.sort(key=lambda r: -r.get("achievement_percentage", 0))
    total = len(enriched)
    offset = (page - 1) * limit
    return {
        "items": enriched[offset: offset + limit],
        "pagination": {"page": page, "limit": limit, "total": total,
                       "total_pages": max(1, -(-total // limit))},
        "summary": {
            "total_target":          sum(t["target_amount"] for t in enriched),
            "total_achieved":        sum(t["achieved_amount"] for t in enriched),
            "employees_with_targets": len(enriched),
            "qualifying_incentive":  sum(1 for t in enriched if t.get("qualifies_for_incentive")),
            "total_incentive_earned":sum(t.get("incentive_earned", 0) for t in enriched),
        },
    }


# ── Step 23: Incentives (joined) ──────────────────────────────────────────────

def get_incentives_joined(
    period_id: str = "2026-05",
    site_code: str | None = None,
    status: str | None = None,
    page: int = 1,
    limit: int = 50,
) -> dict:
    incentives = read_json("employee_incentives.json")
    earnings   = read_json("incentive_earnings.json")
    payouts    = read_json("incentive_payouts.json")
    profiles   = _profiles()
    stores     = _stores()
    emp_store  = _emp_store()

    earn_map   = {e["incentive_id"]: e for e in earnings}
    payout_map = {p["earning_id"]: p  for p in payouts}

    rows = [i for i in incentives if i.get("period_id") == period_id]
    if site_code:
        rows = [i for i in rows if i.get("site_code") == site_code]
    if status:
        rows = [i for i in rows if i.get("status") == status]

    enriched = []
    for inc in rows:
        code  = inc["employee_number"]
        p     = profiles.get(code, {})
        sc    = inc.get("site_code", "")
        store = stores.get(sc, {})
        earn  = earn_map.get(inc["incentive_id"], {})
        pay   = payout_map.get(earn.get("earning_id", ""), {})

        enriched.append({
            **inc,
            "employee_name":    p.get("full_name", inc.get("employee_name", code)),
            "job_title":        p.get("job_title", ""),
            "department":       p.get("department", ""),
            "band":             p.get("band", ""),
            "email":            p.get("email", ""),
            "store_name":       store.get("store_name", inc.get("store_id", "")),
            "city":             store.get("city", ""),
            "zone":             store.get("zone", ""),
            "calculation":      earn.get("calculation", ""),
            "approved_by":      earn.get("approved_by"),
            "approved_at":      earn.get("approved_at"),
            "payout_date":      pay.get("payout_date"),
            "payout_status":    pay.get("status"),
            "bank_ref":         pay.get("bank_ref"),
        })

    enriched.sort(key=lambda r: -r.get("earned_amount", 0))
    total  = len(enriched)
    offset = (page - 1) * limit
    paid    = sum(r.get("earned_amount", 0) for r in enriched if r.get("payout_status") == "paid")
    pending = sum(r.get("earned_amount", 0) for r in enriched if r.get("status") == "pending")

    return {
        "items": enriched[offset: offset + limit],
        "pagination": {"page": page, "limit": limit, "total": total,
                       "total_pages": max(1, -(-total // limit))},
        "summary": {
            "total_employees":   total,
            "total_earned":      sum(r.get("earned_amount", 0) for r in enriched),
            "total_paid":        paid,
            "total_pending":     pending,
            "qualifying_count":  sum(1 for r in enriched if r.get("status") != "ineligible"),
        },
    }


# ── Step 24: Courses (joined) ─────────────────────────────────────────────────

def get_courses_joined(
    site_code: str | None = None,
    course_id: str | None = None,
    status: str | None = None,
    page: int = 1,
    limit: int = 50,
) -> dict:
    progress  = read_json("course_progress.json")
    assigned  = read_json("course_assigned_users.json")
    courses   = {c["course_id"]: c for c in read_json("courses.json")}
    profiles  = _profiles()
    stores    = _stores()
    emp_store = _emp_store()

    asgn_map = {
        (a["course_id"], a["employee_number"]): a
        for a in assigned
    }

    rows = progress
    if course_id:
        rows = [r for r in rows if r["course_id"] == course_id]
    if status:
        rows = [r for r in rows if r.get("status") == status]

    enriched = []
    for pr in rows:
        code  = pr["employee_number"]
        p     = profiles.get(code, {})
        esm   = emp_store.get(code, {})
        sc    = esm.get("site_code") or p.get("site_code", "")
        store = stores.get(sc, {})

        if site_code and sc != site_code:
            continue

        crs   = courses.get(pr["course_id"], {})
        asgn  = asgn_map.get((pr["course_id"], code), {})

        enriched.append({
            **pr,
            "employee_name":  p.get("full_name", pr.get("employee_name", code)),
            "job_title":      p.get("job_title", ""),
            "department":     p.get("department", asgn.get("department", "")),
            "role":           asgn.get("role", ""),
            "store_name":     store.get("store_name", pr.get("store_id", "")),
            "site_code":      sc,
            "city":           store.get("city", ""),
            "zone":           store.get("zone", ""),
            "course_title":   crs.get("title", pr["course_id"]),
            "course_category":crs.get("category", ""),
            "is_mandatory":   crs.get("is_mandatory", False),
            "assigned_at":    asgn.get("assigned_at", ""),
            "due_date":       asgn.get("due_date", ""),
        })

    total  = len(enriched)
    offset = (page - 1) * limit
    return {
        "items": enriched[offset: offset + limit],
        "pagination": {"page": page, "limit": limit, "total": total,
                       "total_pages": max(1, -(-total // limit))},
        "summary": {
            "total_assignments":  total,
            "not_started":        sum(1 for r in enriched if r.get("status") == "not_started"),
            "in_progress":        sum(1 for r in enriched if r.get("status") == "in_progress"),
            "completed":          sum(1 for r in enriched if r.get("status") == "completed"),
            "mandatory_overdue":  0,  # will be computed when due dates matter
        },
    }


# ── Step 25: Checklists (joined) ──────────────────────────────────────────────

def get_checklists_joined(
    site_code: str | None = None,
    template_id: str | None = None,
    page: int = 1,
    limit: int = 50,
) -> dict:
    assignments = read_json("checklist_assignments.json")
    templates   = {t["template_id"]: t for t in read_json("checklist_templates.json")}
    profiles    = _profiles()
    cls_map     = _cls_map()
    stores      = _stores()
    emp_store   = _emp_store()

    rows = assignments
    if template_id:
        rows = [a for a in rows if a["template_id"] == template_id]

    enriched = []
    for a in rows:
        code  = a["employee_number"]
        p     = profiles.get(code, {})
        esm   = emp_store.get(code, {})
        sc    = esm.get("site_code") or p.get("site_code", "")
        store = stores.get(sc, {})
        cls   = cls_map.get(code, {})

        if site_code and sc != site_code:
            continue

        tmpl = templates.get(a["template_id"], {})
        enriched.append({
            **a,
            "employee_name": p.get("full_name", a.get("employee_name", code)),
            "job_title":     p.get("job_title", ""),
            "role":          cls.get("role", ""),
            "department":    p.get("department", ""),
            "site_code":     sc,
            "store_name":    store.get("store_name", a.get("store_id", "")),
            "city":          store.get("city", ""),
            "zone":          store.get("zone", ""),
            "template_title":tmpl.get("title", a["template_id"]),
            "category":      tmpl.get("category", ""),
            "frequency":     tmpl.get("frequency", a.get("frequency", "")),
            "is_active":     a.get("is_active", True),
        })

    total  = len(enriched)
    offset = (page - 1) * limit
    return {
        "items": enriched[offset: offset + limit],
        "pagination": {"page": page, "limit": limit, "total": total,
                       "total_pages": max(1, -(-total // limit))},
    }


# ── Step 26: Reports (generated from real base files) ────────────────────────

def generate_report(report_type: str) -> dict:
    profiles  = read_json("employee_profiles.json")
    stores    = read_json("stores.json")
    mgr_list  = read_json("manager_store_mapping.json")
    cls_data  = read_json("employee_role_classifications.json")
    emp_store = read_json("employee_store_mapping.json")
    alerts    = read_json("data_quality_alerts.json")
    geo       = read_json("store_geo_locations.json")

    cls_map  = {c["employee_number"]: c for c in cls_data}
    store_map = {s["site_code"]: s for s in stores}
    esm_map  = {m["employee_number"]: m for m in emp_store}

    if report_type == "employee_master":
        rows = []
        for p in profiles:
            code  = p["employee_code"]
            cls   = cls_map.get(code, {})
            esm   = esm_map.get(code, {})
            sc    = esm.get("site_code") or p.get("site_code", "")
            store = store_map.get(sc, {})
            rows.append({
                "employee_number": code,
                "full_name":       p.get("full_name", ""),
                "email":           p.get("email", ""),
                "mobile":          p.get("mobile", ""),
                "department":      p.get("department", ""),
                "job_title":       p.get("job_title", ""),
                "band":            p.get("band", ""),
                "role":            cls.get("role", ""),
                "role_group":      cls.get("role_group", ""),
                "site_code":       sc,
                "store_name":      store.get("store_name", ""),
                "city":            store.get("city", ""),
                "zone":            store.get("zone", ""),
                "employment_status": p.get("employment_status", "active"),
                "data_source":     p.get("data_source", "real"),
            })
        return {"report_type": report_type, "total": len(rows), "rows": rows}

    if report_type == "store_manpower":
        mgr_by_sc: dict[str, list] = defaultdict(list)
        for m in mgr_list:
            mgr_by_sc[m["site_code"]].append(m)
        rows = []
        for s in stores:
            sc   = s["site_code"]
            mgrs = mgr_by_sc.get(sc, [])
            rows.append({
                "site_code":       sc,
                "store_name":      s.get("store_name", ""),
                "city":            s.get("city", ""),
                "zone":            s.get("zone", ""),
                "employee_count":  s.get("employee_count", 0),
                "manager_count":   s.get("manager_count", 0),
                "departments":     s.get("departments", []),
                "has_store_karta": any(m["manager_role"] == "store_manager" for m in mgrs),
                "manager_names":   [m["manager_name"] for m in mgrs],
            })
        return {"report_type": report_type, "total": len(rows), "rows": rows}

    if report_type == "manager_mapping":
        rows = []
        for m in mgr_list:
            store = store_map.get(m["site_code"], {})
            rows.append({
                "manager_employee_number": m["manager_employee_number"],
                "manager_name":            m["manager_name"],
                "manager_role":            m["manager_role"],
                "manager_department":      m["manager_department"],
                "site_code":               m["site_code"],
                "store_name":              store.get("store_name", ""),
                "city":                    store.get("city", ""),
                "zone":                    store.get("zone", ""),
            })
        return {"report_type": report_type, "total": len(rows), "rows": rows}

    if report_type == "role_classification":
        rows = []
        for c in cls_data:
            esm   = esm_map.get(c["employee_number"], {})
            store = store_map.get(esm.get("site_code", ""), {})
            rows.append({
                **c,
                "store_name":  store.get("store_name", ""),
                "city":        store.get("city", ""),
                "zone":        store.get("zone", ""),
            })
        return {"report_type": report_type, "total": len(rows), "rows": rows}

    if report_type == "missing_data":
        rows = []
        for p in profiles:
            issues = []
            if not p.get("email"):
                issues.append("missing_email")
            if not p.get("mobile") or len(str(p.get("mobile", ""))) < 10:
                issues.append("missing_mobile")
            if p.get("site_code") not in store_map:
                issues.append("invalid_site_code")
            if issues:
                rows.append({
                    "employee_number": p["employee_code"],
                    "full_name":       p.get("full_name", ""),
                    "site_code":       p.get("site_code", ""),
                    "issues":          issues,
                })
        rows += [{"alert": a} for a in alerts]
        return {"report_type": report_type, "total": len(rows), "rows": rows}

    if report_type == "geo_missing":
        rows = []
        geo_sc = {g["site_code"] for g in geo}
        for s in stores:
            sc = s["site_code"]
            has_geo = (sc in geo_sc and
                       s.get("latitude") is not None and
                       s.get("longitude") is not None)
            if not has_geo:
                rows.append({
                    "site_code":  sc,
                    "store_name": s.get("store_name", ""),
                    "city":       s.get("city", ""),
                    "issue":      "missing_geo_coordinates",
                })
        return {"report_type": report_type, "total": len(rows),
                "rows": rows, "all_stores_have_geo": len(rows) == 0}

    return {"report_type": report_type, "error": "Unknown report type",
            "available": ["employee_master", "store_manpower", "manager_mapping",
                          "role_classification", "missing_data", "geo_missing"]}
