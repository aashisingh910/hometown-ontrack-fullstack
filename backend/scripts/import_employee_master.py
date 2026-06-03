"""
import_employee_master.py
HomeTown Karmyogi – Employee Master Import & Foundation Generator

Phase 1: Clean + Validate source data (staff_users_import_clean.json)
Phase 2: Generate/update all foundation JSON files

Outputs:
  storage/staff_users_import_clean.json   (re-cleaned in place)
  storage/data_quality_alerts.json        (validation results)
  storage/employee_profiles.json          (full employee master)
  storage/users.json                      (login users)
  storage/stores.json                     (store master)
  storage/store_geo_locations.json        (geo/address data per store)
  storage/employee_store_mapping.json     (employee->store mapping)
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORAGE = ROOT / "storage"
sys.path.insert(0, str(ROOT))

# -- Helpers --------------------------------------------------------------------

def read_json(name: str) -> list[dict]:
    p = STORAGE / name
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        raw = json.load(f)
    return raw if isinstance(raw, list) else []


def write_json(name: str, data: list[dict] | dict) -> None:
    p = STORAGE / name
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"  ok {name}  ({len(data) if isinstance(data, list) else 1} records)")


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def clean_text(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s if s and s != "-" else None


def clean_email(v) -> str | None:
    s = clean_text(v)
    if not s:
        return None
    s = s.lower()
    return s if re.match(r"^[\w.+-]+@[\w.-]+\.\w{2,}$", s) else None


def clean_phone(v) -> str | None:
    s = clean_text(v)
    if not s:
        return None
    digits = re.sub(r"\D", "", s)
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    return digits if len(digits) == 10 else None


def title_case(v) -> str | None:
    s = clean_text(v)
    return s.title() if s else None


def upper(v) -> str | None:
    s = clean_text(v)
    return s.upper() if s else None


# -- Normalisation maps ---------------------------------------------------------

DEPT_MAP: dict[str, str] = {
    "ACCOUNT & FINANCE": "ACCOUNT & FINANCE",
    "ACCOUNT AND FINANCE": "ACCOUNT & FINANCE",
    "ACCOUNTS": "ACCOUNT & FINANCE",
    "CASH": "ACCOUNT & FINANCE",
    "CASHIER": "ACCOUNT & FINANCE",
    "HOMEWARE": "HOMEWARE",
    "HOME WARE": "HOMEWARE",
    "HOMEWARES": "HOMEWARE",
    "FURNITURE": "FURNITURE",
    "FURNITURES": "FURNITURE",
    "HOME DECOR": "HOME DECOR",
    "HOMEDECOR": "HOME DECOR",
    "DECOR": "HOME DECOR",
    "KITCHEN": "MODULAR KITCHEN",
    "MODULAR KITCHEN": "MODULAR KITCHEN",
    "MODULAR": "MODULAR KITCHEN",
    "MATTRESS": "MATTRESS",
    "BEDROOM": "BEDROOM",
    "MANAGEMENT": "MANAGEMENT",
    "STORE MANAGEMENT": "MANAGEMENT",
    "OPERATIONS": "OPERATIONS",
    "VISUAL MERCHANDISING": "VISUAL MERCHANDISING",
    "VM": "VISUAL MERCHANDISING",
    "CUSTOMER SERVICE": "CUSTOMER SERVICE",
    "CSD": "CUSTOMER SERVICE",
    "HR": "HUMAN RESOURCES",
    "HUMAN RESOURCE": "HUMAN RESOURCES",
    "HUMAN RESOURCES": "HUMAN RESOURCES",
    "IT": "IT",
    "INFORMATION TECHNOLOGY": "IT",
    "SECURITY": "SECURITY",
    "HOUSEKEEPING": "HOUSEKEEPING",
    "DISPATCH": "DISPATCH & LOGISTICS",
    "DISPATCH & LOGISTICS": "DISPATCH & LOGISTICS",
    "LOGISTICS": "DISPATCH & LOGISTICS",
    "ALTERATION": "ALTERATION",
    "TAILORING": "ALTERATION",
    "DESIGN": "DESIGN STUDIO",
    "DESIGN STUDIO": "DESIGN STUDIO",
    "SOFA": "SOFA & SECTIONAL",
    "SOFA & SECTIONAL": "SOFA & SECTIONAL",
}


def norm_dept(v) -> str | None:
    s = upper(v)
    if not s:
        return None
    return DEPT_MAP.get(s, s)


FUNCTION_MAP: dict[str, str] = {
    "ACCOUNT & FINANCE": "Finance & Accounts",
    "HOMEWARE": "Retail Sales",
    "FURNITURE": "Retail Sales",
    "HOME DECOR": "Retail Sales",
    "MODULAR KITCHEN": "Retail Sales",
    "MATTRESS": "Retail Sales",
    "BEDROOM": "Retail Sales",
    "SOFA & SECTIONAL": "Retail Sales",
    "MANAGEMENT": "Store Management",
    "OPERATIONS": "Store Operations",
    "VISUAL MERCHANDISING": "Merchandising",
    "CUSTOMER SERVICE": "Customer Experience",
    "HUMAN RESOURCES": "Human Resources",
    "IT": "IT & Systems",
    "SECURITY": "Security",
    "HOUSEKEEPING": "Facility Management",
    "DISPATCH & LOGISTICS": "Logistics",
    "ALTERATION": "Alteration & Services",
    "DESIGN STUDIO": "Design & Consultation",
}

TITLE_MAP: dict[str, str] = {
    "STORE MANAGER": "STORE MANAGER",
    "SM": "STORE MANAGER",
    "MANAGER": "STORE MANAGER",
    "ASST STORE MANAGER": "ASSISTANT STORE MANAGER",
    "ASM": "ASSISTANT STORE MANAGER",
    "ASSISTANT STORE MANAGER": "ASSISTANT STORE MANAGER",
    "SENIOR PRODUCT EXPERT": "SENIOR PRODUCT EXPERT",
    "SPE": "SENIOR PRODUCT EXPERT",
    "PRODUCT EXPERT": "PRODUCT EXPERT",
    "PE": "PRODUCT EXPERT",
    "HEAD CASHIER": "HEAD CASHIER",
    "CASHIER": "CASHIER",
    "REGIONAL COMMERCIAL HEAD": "REGIONAL COMMERCIAL HEAD",
    "CATEGORY MANAGER": "CATEGORY MANAGER",
    "TEAM LEADER": "TEAM LEADER",
    "TL": "TEAM LEADER",
}


def norm_title(v) -> str | None:
    s = upper(v)
    if not s:
        return None
    return TITLE_MAP.get(s, s)


CITY_MAP: dict[str, str] = {
    "KOLKATA": "Kolkata",
    "CALCUTTA": "Kolkata",
    "SILIGURI": "Siliguri",
    "LUCKNOW": "Lucknow",
    "NAGPUR": "Nagpur",
    "PATNA": "Patna",
    "PUNE": "Pune",
    "BHUBANESWAR": "Bhubaneswar",
    "BHUBANESWAR": "Bhubaneswar",
    "VISAKHAPATNAM": "Visakhapatnam",
    "VIZAG": "Visakhapatnam",
    "NASHIK": "Nashik",
    "NASIK": "Nashik",
    "RAIPUR": "Raipur",
    "GUWAHATI": "Guwahati",
    "GAUHATI": "Guwahati",
    "AHMEDABAD": "Ahmedabad",
    "AURANGABAD": "Aurangabad",
}

STATE_MAP: dict[str, str] = {
    "WEST BENGAL": "West Bengal",
    "UTTAR PRADESH": "Uttar Pradesh",
    "UP": "Uttar Pradesh",
    "MAHARASHTRA": "Maharashtra",
    "BIHAR": "Bihar",
    "ODISHA": "Odisha",
    "ORISSA": "Odisha",
    "ANDHRA PRADESH": "Andhra Pradesh",
    "AP": "Andhra Pradesh",
    "CHHATTISGARH": "Chhattisgarh",
    "ASSAM": "Assam",
    "GUJARAT": "Gujarat",
    "TELANGANA": "Telangana",
}


def norm_city(v) -> str | None:
    s = upper(v)
    if not s:
        return None
    return CITY_MAP.get(s, s.title())


def norm_state(v) -> str | None:
    s = upper(v)
    if not s:
        return None
    return STATE_MAP.get(s, s.title())


def norm_zone(v) -> str | None:
    s = upper(v)
    if not s:
        return None
    return s  # zones stay upper: EAST, WEST, NORTH, SOUTH, GUJARAT, AP & TS


# -- Store meta lookup ----------------------------------------------------------

# Known profit centres per zone (SAP standard for HomeTown Praxis Retail)
ZONE_PROFIT_CENTRE: dict[str, str] = {
    "EAST": "PC-EAST",
    "WEST": "PC-WEST",
    "NORTH": "PC-NORTH",
    "SOUTH": "PC-SOUTH",
    "GUJARAT": "PC-GUJARAT",
    "AP & TS": "PC-APTS",
}

STORE_FORMAT = "HomeTown Large Format"
STORE_DEPT_CATEGORY = "Retail – Home"

# Pincode lookup from known store addresses
STORE_PINCODES: dict[str, str] = {
    "6352": "700020",
    "6357": "700017",
    "6346": "734001",
    "6140": "226010",
    "6343": "440015",
    "6139": "800001",
    "6150": "411028",
    "6036": "751007",
    "6095": "530016",
    "6063": "422005",
    "6144": "492001",
    "6098": "781001",
    "6501": "380059",
    "6068": "431210",
}


# -- Phase 1: Clean -------------------------------------------------------------

def clean_records(raw: list[dict]) -> list[dict]:
    print("\n-- Phase 1: Cleaning --------------------------------------")
    cleaned: list[dict] = []
    seen_emp: set[str] = set()

    for i, row in enumerate(raw):
        emp_no = clean_text(row.get("employee_code") or row.get("employee_number"))
        if not emp_no:
            print(f"  SKIP row {i}: no employee_code")
            continue
        emp_no = str(emp_no)
        if emp_no in seen_emp:
            print(f"  SKIP dup employee_code={emp_no}")
            continue
        seen_emp.add(emp_no)

        # Check for effectively empty row (only employee_code set)
        name = clean_text(row.get("full_name") or row.get("display_name"))
        if not name:
            print(f"  SKIP row {i} emp={emp_no}: no name")
            continue

        phone = clean_phone(row.get("mobile") or row.get("work_phone") or row.get("phone"))
        email = clean_email(row.get("email") or row.get("work_email"))
        site_code = str(clean_text(row.get("site_code")) or "")
        dept = norm_dept(row.get("department"))
        title = norm_title(row.get("job_title") or row.get("designation"))
        city = norm_city(row.get("city"))
        state = norm_state(row.get("state"))
        zone = norm_zone(row.get("zone"))

        cleaned.append({
            "employee_code": emp_no,
            "full_name": name,
            "email": email,
            "mobile": phone,
            "department": dept,
            "job_title": title,
            "band": clean_text(row.get("band")) or "",
            "site_code": site_code,
            "store_name": clean_text(row.get("store_name")) or "",
            "role": upper(row.get("role")) or "STAFF",
            "zone": zone,
            "state": state,
            "city": city,
            "import_status": "imported",
            "imported_at": row.get("imported_at") or now_iso(),
        })

    print(f"  Cleaned: {len(cleaned)} records from {len(raw)} raw rows")
    return cleaned


# -- Phase 1: Validate ----------------------------------------------------------

REQUIRED_FIELDS = [
    "employee_code", "full_name", "site_code", "department",
    "job_title", "band", "zone", "state", "city",
]


def validate_records(records: list[dict]) -> list[dict]:
    print("\n-- Phase 1: Validation --------------------------------------")
    alerts: list[dict] = []
    emp_phones: dict[str, list[str]] = defaultdict(list)
    emp_emails: dict[str, list[str]] = defaultdict(list)
    valid_site_codes = {"6352","6357","6346","6140","6343","6139","6150","6036","6095","6063","6144","6098","6501","6068"}

    for r in records:
        emp = r["employee_code"]

        for field in REQUIRED_FIELDS:
            if not r.get(field):
                alerts.append({"employee_code": emp, "name": r.get("full_name",""), "type": "MISSING_FIELD", "field": field, "severity": "error"})

        if not r.get("mobile"):
            alerts.append({"employee_code": emp, "name": r.get("full_name",""), "type": "MISSING_PHONE", "field": "mobile", "severity": "warning"})

        if not r.get("email"):
            alerts.append({"employee_code": emp, "name": r.get("full_name",""), "type": "MISSING_EMAIL", "field": "email", "severity": "warning"})

        if r.get("mobile"):
            emp_phones[r["mobile"]].append(emp)

        if r.get("email"):
            emp_emails[r["email"]].append(emp)

        sc = r.get("site_code","")
        if sc and sc not in valid_site_codes:
            alerts.append({"employee_code": emp, "name": r.get("full_name",""), "type": "INVALID_SITE_CODE", "field": "site_code", "value": sc, "severity": "error"})

    # Duplicates
    for phone, emps in emp_phones.items():
        if len(emps) > 1:
            for emp in emps:
                alerts.append({"employee_code": emp, "type": "DUPLICATE_PHONE", "field": "mobile", "value": phone, "shared_with": emps, "severity": "warning"})

    for email, emps in emp_emails.items():
        if len(emps) > 1:
            for emp in emps:
                alerts.append({"employee_code": emp, "type": "DUPLICATE_EMAIL", "field": "email", "value": email, "shared_with": emps, "severity": "warning"})

    errors = sum(1 for a in alerts if a.get("severity") == "error")
    warnings = sum(1 for a in alerts if a.get("severity") == "warning")
    print(f"  Alerts: {len(alerts)} total  ({errors} errors, {warnings} warnings)")

    return alerts


# -- Phase 2: employee_profiles.json -------------------------------------------

def build_employee_profiles(clean: list[dict], stores: list[dict]) -> list[dict]:
    print("\n-- Phase 2: employee_profiles.json --------------------------")
    store_lookup = {str(s["site_code"]): s for s in stores}
    # Preserve existing profiles for fields we don't want to overwrite
    existing = {p["employee_code"]: p for p in read_json("employee_profiles.json")}

    profiles: list[dict] = []
    for r in clean:
        emp = r["employee_code"]
        sc = r.get("site_code","")
        store = store_lookup.get(sc, {})
        ex = existing.get(emp, {})
        zone = r.get("zone") or store.get("zone","")
        dept = r.get("department","")

        profile = {
            "id": ex.get("id") or f"profile-{emp}",
            "employee_code": emp,
            # Use employee_number as alias
            "employee_number": emp,
            "display_name": r["full_name"],
            "full_name": r["full_name"],
            "work_email": r.get("email"),
            "work_phone": r.get("mobile"),
            # Keep old fields for compatibility
            "email": r.get("email"),
            "mobile": r.get("mobile"),
            "department": dept,
            "designation": r.get("job_title"),
            "job_title": r.get("job_title"),
            "band": r.get("band",""),
            "data_source": "real",
            "employment_status": "active",
            # Location
            "location": store.get("store_name") or r.get("store_name",""),
            "sap_location": store.get("store_name") or r.get("store_name",""),
            "city": r.get("city") or store.get("city",""),
            "state": r.get("state") or store.get("state",""),
            "zone": zone,
            # Store
            "site_code": sc,
            "store_id": store.get("id") or ex.get("store_id",""),
            "store_code": sc,
            "store_name": store.get("store_name") or r.get("store_name",""),
            # SAP/ERP fields – derived from available data
            "cost_center_no": sc if sc else None,
            "cost_center_description": store.get("store_name") or None,
            "profit_centre": ZONE_PROFIT_CENTRE.get(zone),
            # Format/function taxonomy
            "format": STORE_FORMAT,
            "sub_format": None,
            "department_category": STORE_DEPT_CATEGORY,
            "function": FUNCTION_MAP.get(dept),
            "sub_function": None,
            # Manager
            "manager_id": store.get("manager_id") or ex.get("manager_id"),
            "manager_name": store.get("manager_name") or ex.get("manager_name"),
            "manager_email": store.get("manager_email") or ex.get("manager_email"),
            # Role
            "role": r.get("role","STAFF"),
            "role_key": ex.get("role_key") or _derive_role_key(r.get("job_title","")),
            "staff_id": ex.get("staff_id") or f"staff-{emp}",
            "job_status": "active",
            # Other preserved fields
            "profile_completion_percentage": ex.get("profile_completion_percentage", 70),
            "skill_level": ex.get("skill_level","intermediate"),
            "risk_status": ex.get("risk_status","normal"),
            "profile_photo_url": ex.get("profile_photo_url"),
            "employment_type": ex.get("employment_type","full_time"),
            "preferred_language": ex.get("preferred_language","English"),
            "created_at": ex.get("created_at","2026-01-15T00:00:00"),
            "updated_at": now_iso(),
        }
        profiles.append(profile)

    return profiles


def _derive_role_key(title: str) -> str:
    t = (title or "").upper()
    if "STORE MANAGER" in t or t == "SM":
        return "store_manager"
    if "ASSISTANT STORE MANAGER" in t or t == "ASM":
        return "asst_store_manager"
    if "REGIONAL" in t:
        return "regional_commercial_head"
    if "CATEGORY MANAGER" in t:
        return "category_manager"
    if "TEAM LEADER" in t:
        return "team_leader"
    if "SENIOR PRODUCT EXPERT" in t or t == "SPE":
        return "senior_product_expert"
    if "PRODUCT EXPERT" in t or t == "PE":
        return "product_expert"
    if "HEAD CASHIER" in t:
        return "head_cashier"
    if "CASHIER" in t:
        return "cashier"
    return "staff"


# -- Phase 2: users.json -------------------------------------------------------

def build_users(clean: list[dict], existing_users: list[dict]) -> list[dict]:
    print("\n-- Phase 2: users.json --------------------------------------")
    existing_map = {u["employee_code"]: u for u in existing_users if u.get("employee_code")}
    store_lookup = {str(s["site_code"]): s for s in read_json("stores.json")}

    users: list[dict] = []

    # Preserve non-staff users (ADMIN, etc.) that are not in clean dataset
    clean_codes = {r["employee_code"] for r in clean}
    for u in existing_users:
        if u.get("role") == "ADMIN" and u.get("employee_code") not in clean_codes:
            users.append(_enrich_user(u))

    for r in clean:
        emp = r["employee_code"]
        ex = existing_map.get(emp, {})
        sc = r.get("site_code","")
        store = store_lookup.get(sc, {})
        role = r.get("role","STAFF")
        phone = r.get("mobile")
        email = r.get("email")

        user = {
            "id": ex.get("id") or f"user-{emp}",
            "employee_code": emp,
            "employee_number": emp,
            "name": r["full_name"],
            "full_name": r["full_name"],
            "email": email,
            "mobile": phone,
            "password_hash": ex.get("password_hash",""),
            "role": role,
            "role_group": _role_group(role),
            "dashboard_type": _dashboard_type(role),
            "status": "active",
            "is_active": True,
            "login_enabled": bool(phone or email),
            "auth_type": "mobile_otp" if phone else ("email" if email else "none"),
            "department": r.get("department",""),
            "designation": r.get("job_title",""),
            "band": r.get("band",""),
            "store_id": store.get("id") or ex.get("store_id",""),
            "store_code": sc,
            "site_code": sc,
            "store_name": store.get("store_name") or r.get("store_name",""),
            "city": r.get("city") or store.get("city",""),
            "state": r.get("state") or store.get("state",""),
            "zone": r.get("zone") or store.get("zone",""),
            "created_at": ex.get("created_at","2026-01-15T00:00:00"),
            "updated_at": now_iso(),
        }
        users.append(user)

    return users


def _enrich_user(u: dict) -> dict:
    role = u.get("role","STAFF")
    phone = u.get("mobile")
    email = u.get("email")
    return {
        **u,
        "role_group": _role_group(role),
        "dashboard_type": _dashboard_type(role),
        "login_enabled": bool(phone or email),
        "auth_type": "mobile_otp" if phone else ("email" if email else "none"),
        "updated_at": now_iso(),
    }


def _role_group(role: str) -> str:
    r = (role or "").upper()
    if r == "ADMIN":
        return "admin"
    if r == "MANAGER":
        return "store_management"
    return "store_staff"


def _dashboard_type(role: str) -> str:
    r = (role or "").upper()
    if r == "ADMIN":
        return "admin_command_center"
    if r == "MANAGER":
        return "manager_dashboard"
    return "staff_dashboard"


# -- Phase 2: stores.json ------------------------------------------------------

def enrich_stores(stores: list[dict], profiles: list[dict]) -> list[dict]:
    print("\n-- Phase 2: stores.json (enriching) -------------------------")
    # Build employee/dept stats per store
    store_staff: dict[str, list[dict]] = defaultdict(list)
    store_mgr: dict[str, int] = defaultdict(int)
    for p in profiles:
        sc = str(p.get("site_code",""))
        if sc:
            store_staff[sc].append(p)
            if p.get("role") in ("MANAGER",):
                store_mgr[sc] += 1

    enriched = []
    for s in stores:
        sc = str(s.get("site_code",""))
        staff = store_staff.get(sc, [])
        depts = sorted({p["department"] for p in staff if p.get("department")})
        zone = s.get("zone","")

        enriched.append({
            **s,
            "format": STORE_FORMAT,
            "sub_format": None,
            "department_category": STORE_DEPT_CATEGORY,
            "profit_centre": ZONE_PROFIT_CENTRE.get(zone),
            "employee_count": len(staff),
            "manager_count": store_mgr.get(sc, 0),
            "departments": depts,
            "geo_status": "verified" if s.get("latitude") else "missing",
            "geofence_radius_meters": s.get("geofence_radius_meters", 200),
            "updated_at": now_iso(),
        })

    return enriched


# -- Phase 2: store_geo_locations.json ------------------------------------------

def build_store_geo_locations(stores: list[dict]) -> list[dict]:
    print("\n-- Phase 2: store_geo_locations.json ------------------------")
    geo: list[dict] = []
    for s in stores:
        sc = str(s.get("site_code",""))
        has_coords = bool(s.get("latitude") and s.get("longitude"))
        geo.append({
            "store_id": s.get("id",""),
            "site_code": sc,
            "store_name": s.get("store_name",""),
            "city": s.get("city",""),
            "state": s.get("state",""),
            "zone": s.get("zone",""),
            "address": s.get("address",""),
            "pincode": STORE_PINCODES.get(sc),
            "latitude": s.get("latitude"),
            "longitude": s.get("longitude"),
            "geo_source": "store_verified" if has_coords else "missing",
            "geo_confidence": "high" if has_coords else "none",
            "geofence_radius_meters": s.get("geofence_radius_meters", 150),
            "verified_by": "operations_team" if has_coords else None,
            "verified_at": "2026-01-15T00:00:00" if has_coords else None,
        })
    return geo


# -- Phase 2: employee_store_mapping.json --------------------------------------

def build_employee_store_mapping(profiles: list[dict]) -> list[dict]:
    print("\n-- Phase 2: employee_store_mapping.json ---------------------")
    mapping: list[dict] = []
    for p in profiles:
        emp = p["employee_code"]
        sc = str(p.get("site_code",""))
        mapping.append({
            "id": f"mapping-{emp}-{sc}",
            # Keep legacy fields for compatibility
            "staff_id": p.get("staff_id") or f"staff-{emp}",
            "employee_code": emp,
            "employee_number": emp,
            "staff_name": p["full_name"],
            "display_name": p["full_name"],
            "staff_email": p.get("work_email"),
            "department": p.get("department",""),
            "designation": p.get("job_title",""),
            "band": p.get("band",""),
            "role_key": p.get("role_key",""),
            "role": p.get("role","STAFF"),
            "store_id": p.get("store_id",""),
            "store_code": sc,
            "site_code": sc,
            "store_name": p.get("store_name",""),
            "city": p.get("city",""),
            "state": p.get("state",""),
            "zone": p.get("zone",""),
            # New required fields
            "is_primary": True,
            "effective_from": p.get("created_at","2026-01-15T00:00:00")[:10],
            "mapping_source": "hrms_import",
            "status": "active",
            "created_at": p.get("created_at","2026-01-15T00:00:00"),
            "updated_at": now_iso(),
        })
    return mapping


# -- Main -----------------------------------------------------------------------

def main() -> None:
    print("=" * 62)
    print(" HomeTown Karmyogi - Employee Master Import")
    print("=" * 62)

    # Load source
    raw_clean = read_json("staff_users_import_clean.json")
    if not raw_clean:
        print("ERROR: staff_users_import_clean.json is empty or missing.")
        sys.exit(1)
    print(f"\nSource: staff_users_import_clean.json  ({len(raw_clean)} records)")

    # -- Phase 1 --------------------------------------------------------------
    cleaned = clean_records(raw_clean)
    alerts  = validate_records(cleaned)

    write_json("staff_users_import_clean.json", cleaned)
    write_json("data_quality_alerts.json", alerts)

    # -- Phase 2 --------------------------------------------------------------
    stores = read_json("stores.json")
    existing_users = read_json("users.json")

    profiles = build_employee_profiles(cleaned, stores)
    write_json("employee_profiles.json", profiles)

    users = build_users(cleaned, existing_users)
    write_json("users.json", users)

    enriched_stores = enrich_stores(stores, profiles)
    write_json("stores.json", enriched_stores)

    geo_locations = build_store_geo_locations(enriched_stores)
    write_json("store_geo_locations.json", geo_locations)

    mapping = build_employee_store_mapping(profiles)
    write_json("employee_store_mapping.json", mapping)

    # -- Summary ---------------------------------------------------------------
    print("\n" + "=" * 62)
    print(" Import complete")
    print(f"  Employees processed : {len(profiles)}")
    print(f"  Users generated     : {len(users)}")
    print(f"  Stores enriched     : {len(enriched_stores)}")
    print(f"  Geo locations       : {len(geo_locations)}")
    print(f"  Store mappings      : {len(mapping)}")
    errors = sum(1 for a in alerts if a.get("severity") == "error")
    warnings = sum(1 for a in alerts if a.get("severity") == "warning")
    print(f"  Quality alerts      : {errors} errors, {warnings} warnings  -> data_quality_alerts.json")
    print("=" * 62)


if __name__ == "__main__":
    main()
