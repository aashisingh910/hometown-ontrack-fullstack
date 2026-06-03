"""
Admin Teams Data Service
Joins users, stores, employee_profiles, employee_store_mapping,
manager_store_mapping, staff_by_manager_store_mapping, roles
for GET /admin/stores | /admin/managers | /admin/employees | /admin/teams
"""
from __future__ import annotations
from collections import defaultdict
from app.core.json_store import read_json


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

def _stores() -> dict:
    return {s["site_code"]: s for s in read_json("stores.json")}


def _profiles() -> dict:
    return {p["employee_code"]: p for p in read_json("employee_profiles.json")}


def _cls() -> dict:
    return {c["employee_number"]: c for c in read_json("employee_role_classifications.json")}


def _emp_store_map() -> dict[str, dict]:
    """employee_number -> mapping record"""
    return {m["employee_number"]: m for m in read_json("employee_store_mapping.json")}


def _mgr_store_map() -> list[dict]:
    return read_json("manager_store_mapping.json")


def _staff_by_mgr() -> list[dict]:
    return read_json("staff_by_manager_store_mapping.json")


def _roles() -> dict:
    return {r["role_id"]: r for r in read_json("roles.json")}


def _users() -> dict:
    return {u.get("employee_code"): u for u in read_json("users.json") if u.get("employee_code")}


# ---------------------------------------------------------------------------
# GET /admin/stores  — enriched store list
# ---------------------------------------------------------------------------

def get_admin_stores(zone: str | None = None, status: str | None = None) -> list[dict]:
    stores = read_json("stores.json")
    mgr_list = _mgr_store_map()
    mgr_by_sc: dict[str, list] = defaultdict(list)
    for m in mgr_list:
        mgr_by_sc[m["site_code"]].append(m)

    result = []
    for s in stores:
        sc = s.get("site_code", "")
        if zone and s.get("zone", "").upper() != zone.upper():
            continue
        if status and s.get("status", "active") != status:
            continue

        managers = mgr_by_sc.get(sc, [])
        store_karta = next((m for m in managers if m["manager_role"] == "store_manager"), None)
        dept_managers = [m for m in managers if m["manager_role"] in
                         ("department_manager", "assistant_department_manager")]

        result.append({
            "store_id":          s.get("id", f"store-{sc}"),
            "site_code":         sc,
            "store_name":        s.get("store_name", ""),
            "city":              s.get("city", ""),
            "state":             s.get("state", ""),
            "zone":              s.get("zone", ""),
            "region":            s.get("region", ""),
            "address":           s.get("address", ""),
            "latitude":          s.get("latitude"),
            "longitude":         s.get("longitude"),
            "geofence_radius_meters": s.get("geofence_radius_meters", 200),
            "geo_status":        s.get("geo_status", "verified"),
            "format":            s.get("format", "HomeTown Large Format"),
            "profit_centre":     s.get("profit_centre", ""),
            "status":            s.get("status", "active"),
            "employee_count":    s.get("employee_count", 0),
            "manager_count":     s.get("manager_count", 0),
            "departments":       s.get("departments", []),
            "store_karta": {
                "employee_number": store_karta["manager_employee_number"],
                "name":            store_karta["manager_name"],
                "role":            store_karta["manager_role"],
                "department":      store_karta["manager_department"],
            } if store_karta else None,
            "department_managers": [
                {
                    "employee_number": m["manager_employee_number"],
                    "name":            m["manager_name"],
                    "role":            m["manager_role"],
                    "department":      m["manager_department"],
                }
                for m in dept_managers
            ],
            "total_managers": len(managers),
            "data_source": "real",
        })
    return result


# ---------------------------------------------------------------------------
# GET /admin/managers  — manager records with store context
# ---------------------------------------------------------------------------

def get_admin_managers(site_code: str | None = None, role: str | None = None) -> list[dict]:
    mgr_list = _mgr_store_map()
    profiles  = _profiles()
    cls_map   = _cls()
    users_map = _users()
    stores    = _stores()

    result = []
    for m in mgr_list:
        sc   = m["site_code"]
        code = m["manager_employee_number"]

        if site_code and sc != site_code:
            continue
        if role and m["manager_role"] != role:
            continue

        profile = profiles.get(code, {})
        cls     = cls_map.get(code, {})
        user    = users_map.get(code, {})
        store   = stores.get(sc, {})

        result.append({
            "employee_number":   code,
            "employee_name":     m["manager_name"],
            "role":              m["manager_role"],
            "department":        m["manager_department"],
            "job_title":         profile.get("job_title", ""),
            "band":              profile.get("band", ""),
            "email":             profile.get("email", ""),
            "mobile":            profile.get("mobile", ""),
            "store_id":          store.get("id", f"store-{sc}"),
            "site_code":         sc,
            "store_name":        store.get("store_name", m.get("store_name", "")),
            "city":              store.get("city", m.get("city", "")),
            "zone":              store.get("zone", m.get("zone", "")),
            "state":             store.get("state", m.get("state", "")),
            "dashboard_type":    cls.get("dashboard_type", "manager_dashboard"),
            "permissions_profile": cls.get("permissions_profile", ""),
            "login_enabled":     user.get("login_enabled", False),
            "auth_type":         user.get("auth_type", "none"),
            "mapping_type":      m.get("mapping_type", "direct_report"),
            "data_source":       "real",
        })
    return result


# ---------------------------------------------------------------------------
# GET /admin/employees  — all employees with enriched context
# ---------------------------------------------------------------------------

def get_admin_employees(
    site_code: str | None = None,
    department: str | None = None,
    role: str | None = None,
    search: str | None = None,
    page: int = 1,
    limit: int = 50,
) -> dict:
    profiles  = read_json("employee_profiles.json")
    cls_map   = _cls()
    emp_store = _emp_store_map()
    stores    = _stores()
    mgr_list  = _mgr_store_map()
    users_map = _users()

    # Build store→store_karta lookup
    karta_by_sc: dict[str, dict] = {}
    for m in mgr_list:
        if m["manager_role"] == "store_manager" and m["site_code"] not in karta_by_sc:
            karta_by_sc[m["site_code"]] = m

    result = []
    for p in profiles:
        code = p.get("employee_code", "")
        cls  = cls_map.get(code, {})
        esm  = emp_store.get(code, {})
        sc   = esm.get("site_code") or p.get("site_code", "")
        store = stores.get(sc, {})
        user  = users_map.get(code, {})

        if site_code and sc != site_code:
            continue
        if department and p.get("department", "") != department:
            continue
        if role and cls.get("role", "") != role:
            continue
        if search:
            q = search.lower()
            if not (q in p.get("full_name", "").lower()
                    or q in code.lower()
                    or q in p.get("department", "").lower()):
                continue

        karta = karta_by_sc.get(sc, {})

        result.append({
            "employee_number":   code,
            "employee_name":     p.get("full_name", ""),
            "job_title":         p.get("job_title", ""),
            "department":        p.get("department", ""),
            "band":              p.get("band", ""),
            "email":             p.get("email", ""),
            "mobile":            p.get("mobile", ""),
            "role":              cls.get("role", ""),
            "role_group":        cls.get("role_group", "store_staff"),
            "dashboard_type":    cls.get("dashboard_type", "staff_dashboard"),
            "permissions_profile": cls.get("permissions_profile", "standard_staff"),
            "store_id":          store.get("id", f"store-{sc}"),
            "site_code":         sc,
            "store_name":        store.get("store_name", p.get("store_name", "")),
            "city":              store.get("city", p.get("city", "")),
            "zone":              store.get("zone", p.get("zone", "")),
            "state":             store.get("state", p.get("state", "")),
            "manager_name":      karta.get("manager_name"),
            "manager_number":    karta.get("manager_employee_number"),
            "login_enabled":     user.get("login_enabled", False),
            "auth_type":         user.get("auth_type", "none"),
            "employment_status": p.get("employment_status", "active"),
            "data_source":       p.get("data_source", "real"),
        })

    total   = len(result)
    offset  = (page - 1) * limit
    paginated = result[offset: offset + limit]

    return {
        "items": paginated,
        "pagination": {
            "page":        page,
            "limit":       limit,
            "total":       total,
            "total_pages": max(1, -(-total // limit)),
        },
    }


# ---------------------------------------------------------------------------
# GET /admin/teams  — full org view: store → manager → departments → staff
# ---------------------------------------------------------------------------

def get_admin_teams(zone: str | None = None, site_code: str | None = None) -> list[dict]:
    stores    = _stores()
    profiles  = _profiles()
    cls_map   = _cls()
    emp_store = _emp_store_map()
    mgr_list  = _mgr_store_map()
    by_mgr    = _staff_by_mgr()

    # Index: site_code → managers
    mgr_by_sc: dict[str, list] = defaultdict(list)
    for m in mgr_list:
        mgr_by_sc[m["site_code"]].append(m)

    # Index: (site_code, dept) → staff_by_mgr record
    dept_mgr_idx: dict[tuple, dict] = {}
    for rec in by_mgr:
        key = (rec["site_code"], rec["department"])
        dept_mgr_idx[key] = rec

    # Index: employee → profile
    def enrich_emp(code: str) -> dict:
        p   = profiles.get(code, {})
        cls = cls_map.get(code, {})
        return {
            "employee_number": code,
            "employee_name":   p.get("full_name", code),
            "job_title":       p.get("job_title", ""),
            "department":      p.get("department", ""),
            "band":            p.get("band", ""),
            "role":            cls.get("role", ""),
            "dashboard_type":  cls.get("dashboard_type", "staff_dashboard"),
        }

    result = []
    for sc, store in sorted(stores.items()):
        if zone and store.get("zone", "").upper() != zone.upper():
            continue
        if site_code and sc != site_code:
            continue

        managers    = mgr_by_sc.get(sc, [])
        store_karta = next((m for m in managers if m["manager_role"] == "store_manager"), None)

        # Get all employees in this store
        store_emps = [
            code for code, esm in emp_store.items()
            if esm.get("site_code") == sc
        ]

        # Build department groups
        all_depts = store.get("departments", [])
        dept_groups = []
        for dept in all_depts:
            rec = dept_mgr_idx.get((sc, dept), {})
            dept_mgr_code  = rec.get("manager_employee_number")
            dept_staff_codes = rec.get("staff_employee_numbers", [])

            dept_groups.append({
                "department":        dept,
                "manager_number":    dept_mgr_code,
                "manager_name":      rec.get("manager_name"),
                "manager_role":      rec.get("manager_role"),
                "staff":             [enrich_emp(c) for c in dept_staff_codes],
                "staff_count":       rec.get("staff_count", 0),
                "unmapped_staff":    rec.get("unmapped_staff", []),
            })

        result.append({
            "store_id":     store.get("id", f"store-{sc}"),
            "site_code":    sc,
            "store_name":   store.get("store_name", ""),
            "city":         store.get("city", ""),
            "zone":         store.get("zone", ""),
            "state":        store.get("state", ""),
            "employee_count": len(store_emps),
            "store_karta": {
                "employee_number": store_karta["manager_employee_number"],
                "name":            store_karta["manager_name"],
                "role":            store_karta["manager_role"],
            } if store_karta else None,
            "all_managers": [
                {
                    "employee_number": m["manager_employee_number"],
                    "name":            m["manager_name"],
                    "role":            m["manager_role"],
                    "department":      m["manager_department"],
                }
                for m in managers
            ],
            "departments": dept_groups,
            "total_staff": len(store_emps),
            "data_source": "real",
        })

    return result
