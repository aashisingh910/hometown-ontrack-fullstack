"""
Generate role/mapping JSON files from staff_users_import_clean.json + stores.json

Outputs:
  storage/employee_store_mapping.json
  storage/employee_role_classifications.json
  storage/manager_store_mapping.json
  storage/staff_by_manager_store_mapping.json
  storage/roles.json
  storage/permissions.json
  storage/role_permissions.json
"""

import json
import sys
import os
from collections import defaultdict

STORAGE = os.path.join(os.path.dirname(__file__), "..", "storage")

# ---------------------------------------------------------------------------
# Job-title → role classification map
# ---------------------------------------------------------------------------
TITLE_TO_ROLE = {
    "STORE KARTA":                         "store_manager",
    "ASSISTANT STORE KARTA":               "assistant_store_manager",
    "DEPARTMENT MANAGER":                  "department_manager",
    "DEPARTMENT MANAGER- FURNITURE":       "department_manager",
    "DEPARTMENT MANAGER- HOMEWARE":        "department_manager",
    "DEPARTMENT HEAD":                     "department_manager",
    "DEPARTMENT HEAD - HOMEWARE":          "department_manager",
    "ASSISTANT DEPARTMENT MANAGER":        "assistant_department_manager",
    "ASSISTANT DEPARTMENT  MANAGER":       "assistant_department_manager",
    "HEAD CASHIER":                        "head_cashier",
    "SENIOR CASHIER":                      "cashier",
    "CASHIER":                             "cashier",
    "WAREHOUSE MANAGER":                   "warehouse_manager",
    "WAREHOUSE INCHARGE":                  "warehouse_manager",
    "REGIONAL COMMERCIAL HEAD":            "regional_manager",
    "PRODUCT EXPERT":                      "product_expert",
    "SENIOR PRODUCT EXPERT":              "senior_product_expert",
    "FITTER":                              "fitter",
    "SENIOR FITTER":                       "senior_fitter",
    "MODULAR KITCHEN FITTER":             "fitter",
    "SOFA TECHNICIAN":                     "fitter",
    "DESIGNER":                            "designer",
    "SENIOR DESIGNER":                     "senior_designer",
    "SITE SUPERVISOR":                     "site_supervisor",
    "LOGISTICS EXECUTIVE":                 "logistics",
    "CSD & LOGISTICS EXECUTIVE":           "logistics",
    "CSD EXECUTIVE":                       "customer_service",
    "CUSTOMER SERVICE EXECUTIVE":          "customer_service",
    "RELATIONSHIP EXECUTIVE":             "customer_service",
    "VISUAL MERCHANDISING EXECUTIVE":      "visual_merchandising",
    "MAINTENANCE EXECUTIVE":              "maintenance",
    "MAINTENANCE ASSISTANT":              "maintenance",
}

ROLE_GROUP = {
    "store_manager":              "store_management",
    "assistant_store_manager":    "store_management",
    "regional_manager":           "store_management",
    "department_manager":         "store_management",
    "assistant_department_manager": "store_management",
    "head_cashier":               "store_management",
    "warehouse_manager":          "store_management",
    "senior_designer":            "store_management",
    "senior_product_expert":      "store_staff",
    "senior_fitter":              "store_staff",
    "product_expert":             "store_staff",
    "fitter":                     "store_staff",
    "designer":                   "store_staff",
    "cashier":                    "store_staff",
    "site_supervisor":            "store_staff",
    "logistics":                  "store_staff",
    "customer_service":           "store_staff",
    "visual_merchandising":       "store_staff",
    "maintenance":                "store_staff",
}

DASHBOARD_TYPE = {
    "store_manager":              "manager_dashboard",
    "assistant_store_manager":    "manager_dashboard",
    "regional_manager":           "regional_dashboard",
    "department_manager":         "manager_dashboard",
    "assistant_department_manager": "staff_dashboard",
    "head_cashier":               "manager_dashboard",
    "warehouse_manager":          "manager_dashboard",
    "senior_designer":            "staff_dashboard",
    "senior_product_expert":      "staff_dashboard",
    "senior_fitter":              "staff_dashboard",
    "product_expert":             "staff_dashboard",
    "fitter":                     "staff_dashboard",
    "designer":                   "staff_dashboard",
    "cashier":                    "staff_dashboard",
    "site_supervisor":            "staff_dashboard",
    "logistics":                  "staff_dashboard",
    "customer_service":           "staff_dashboard",
    "visual_merchandising":       "staff_dashboard",
    "maintenance":                "staff_dashboard",
}

PERMISSIONS_PROFILE = {
    "store_manager":              "store_manager_full",
    "assistant_store_manager":    "store_manager_limited",
    "regional_manager":           "regional_manager_full",
    "department_manager":         "department_manager",
    "assistant_department_manager": "department_manager_limited",
    "head_cashier":               "cashier_lead",
    "warehouse_manager":          "warehouse_lead",
    "senior_designer":            "senior_staff",
    "senior_product_expert":      "senior_staff",
    "senior_fitter":              "senior_staff",
    "product_expert":             "standard_staff",
    "fitter":                     "standard_staff",
    "designer":                   "standard_staff",
    "cashier":                    "cashier_staff",
    "site_supervisor":            "standard_staff",
    "logistics":                  "logistics_staff",
    "customer_service":           "standard_staff",
    "visual_merchandising":       "standard_staff",
    "maintenance":                "standard_staff",
}

MANAGER_TITLES = {
    "STORE KARTA", "ASSISTANT STORE KARTA",
    "DEPARTMENT MANAGER", "DEPARTMENT MANAGER- FURNITURE", "DEPARTMENT MANAGER- HOMEWARE",
    "DEPARTMENT HEAD", "DEPARTMENT HEAD - HOMEWARE",
    "ASSISTANT DEPARTMENT MANAGER", "ASSISTANT DEPARTMENT  MANAGER",
    "HEAD CASHIER", "WAREHOUSE MANAGER", "WAREHOUSE INCHARGE",
    "REGIONAL COMMERCIAL HEAD", "SENIOR DESIGNER",
}

# Dept-based fallback manager role priority (lower index = higher priority)
DEPT_MANAGER_PRIORITY = [
    "store_manager",
    "assistant_store_manager",
    "regional_manager",
    "department_manager",
    "assistant_department_manager",
    "head_cashier",
    "warehouse_manager",
    "senior_designer",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load(name):
    path = os.path.join(STORAGE, name)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(name, data):
    path = os.path.join(STORAGE, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    count = len(data) if isinstance(data, list) else len(data)
    print(f"  saved  {name}  ({count} records)")


def classify_role(job_title):
    normalized = " ".join(job_title.upper().split())
    return TITLE_TO_ROLE.get(normalized, "product_expert")


def store_lookup(stores):
    return {s["site_code"]: s for s in stores}


def priority_rank(role):
    try:
        return DEPT_MANAGER_PRIORITY.index(role)
    except ValueError:
        return 99


# ---------------------------------------------------------------------------
# Step 9  employee_store_mapping.json
# ---------------------------------------------------------------------------

def build_employee_store_mapping(employees, stores):
    by_code = store_lookup(stores)
    out = []
    for e in employees:
        sc = e.get("site_code", "")
        store = by_code.get(sc, {})
        store_id = store.get("id") or f"store-{sc}"
        out.append({
            "employee_number": e["employee_code"],
            "employee_name":   e["full_name"],
            "store_id":        store_id,
            "site_code":       sc,
            "store_name":      store.get("store_name") or e.get("store_name", ""),
            "city":            store.get("city") or e.get("city", ""),
            "state":           store.get("state") or e.get("state", ""),
            "zone":            store.get("zone") or e.get("zone", ""),
            "is_primary":      True,
            "effective_from":  (e.get("imported_at") or "2026-01-15T00:00:00")[:10],
            "mapping_source":  "hrms_import",
        })
    return out


# ---------------------------------------------------------------------------
# Step 10  employee_role_classifications.json
# ---------------------------------------------------------------------------

def build_role_classifications(employees):
    out = []
    for e in employees:
        jt = e.get("job_title", "")
        role = classify_role(jt)
        out.append({
            "employee_number":        e["employee_code"],
            "display_name":           e["full_name"],
            "job_title":              jt,
            "department":             e.get("department", ""),
            "role":                   role,
            "role_group":             ROLE_GROUP.get(role, "store_staff"),
            "dashboard_type":         DASHBOARD_TYPE.get(role, "staff_dashboard"),
            "permissions_profile":    PERMISSIONS_PROFILE.get(role, "standard_staff"),
            "classification_source":  "job_title_rule_engine",
        })
    return out


# ---------------------------------------------------------------------------
# Step 11  manager_store_mapping.json
# ---------------------------------------------------------------------------

def build_manager_store_mapping(employees, stores):
    by_code = store_lookup(stores)
    out = []
    for e in employees:
        jt = " ".join(e.get("job_title", "").upper().split())
        if jt not in MANAGER_TITLES:
            continue
        sc = e.get("site_code", "")
        store = by_code.get(sc, {})
        role = classify_role(jt)
        out.append({
            "manager_employee_number": e["employee_code"],
            "manager_name":            e["full_name"],
            "manager_role":            role,
            "manager_department":      e.get("department", ""),
            "store_id":                store.get("id") or f"store-{sc}",
            "site_code":               sc,
            "store_name":              store.get("store_name") or e.get("store_name", ""),
            "zone":                    store.get("zone") or e.get("zone", ""),
            "city":                    store.get("city") or e.get("city", ""),
            "state":                   store.get("state") or e.get("state", ""),
            "mapping_type":            "direct_report",
        })
    return out


# ---------------------------------------------------------------------------
# Step 12  staff_by_manager_store_mapping.json
# ---------------------------------------------------------------------------

DEPT_PRIMARY_MANAGER_ROLE = {
    "ACCOUNT & FINANCE":        "head_cashier",
    "DESIGN STUDIO":            "senior_designer",
    "SUPPLY CHAIN MANAGEMENT":  "warehouse_manager",
    "FURNITURE":                "department_manager",
    "HOMEWARE":                 "department_manager",
    "OPERATIONS":               "store_manager",
    "ADMINISTRATION":           "store_manager",
    "CUSTOMER SERVICE":         "store_manager",
    "VISUAL MERCHANDISING":     "store_manager",
}


def build_staff_by_manager_mapping(employees, stores):
    by_code = store_lookup(stores)

    # Group all employees by (site_code, department)
    groups = defaultdict(list)
    for e in employees:
        key = (e.get("site_code", ""), e.get("department", ""))
        groups[key].append(e)

    # Find store-level store_karta per site_code
    store_karta = {}
    for e in employees:
        if classify_role(e.get("job_title", "")) == "store_manager":
            sc = e.get("site_code", "")
            if sc not in store_karta:
                store_karta[sc] = e

    out = []
    for (sc, dept), members in groups.items():
        store = by_code.get(sc, {})
        store_id  = store.get("id") or f"store-{sc}"
        store_name = store.get("store_name") or ""

        # Find best manager in this group
        preferred_role = DEPT_PRIMARY_MANAGER_ROLE.get(dept, "store_manager")
        manager = None

        # First look within the department group for the preferred role
        for e in members:
            if classify_role(e.get("job_title", "")) == preferred_role:
                manager = e
                break

        # Broaden to any management role within the group
        if not manager:
            best = None
            for e in members:
                r = classify_role(e.get("job_title", ""))
                if priority_rank(r) < priority_rank(best.get("_role", "x") if best else "x") or best is None:
                    if ROLE_GROUP.get(r) == "store_management":
                        best = e
                        best = dict(e)
                        best["_role"] = r
            manager = best

        # Fallback to store karta
        if not manager:
            manager = store_karta.get(sc)

        mgr_code = manager["employee_code"] if manager else None
        mgr_name = manager["full_name"]     if manager else None
        mgr_role = classify_role(manager.get("job_title", "")) if manager else "store_manager"

        # Staff = all members who are NOT the manager
        staff = [e for e in members if e["employee_code"] != mgr_code]
        unmapped = [e["employee_code"] for e in staff
                    if ROLE_GROUP.get(classify_role(e.get("job_title",""))) != "store_staff"]

        out.append({
            "store_id":                store_id,
            "site_code":               sc,
            "store_name":              store_name,
            "department":              dept,
            "manager_employee_number": mgr_code,
            "manager_name":            mgr_name,
            "manager_role":            mgr_role,
            "staff_employee_numbers":  [e["employee_code"] for e in staff],
            "staff_count":             len(staff),
            "unmapped_staff":          unmapped,
        })

    return sorted(out, key=lambda x: (x["site_code"], x["department"]))


# ---------------------------------------------------------------------------
# Step 13  roles.json
# ---------------------------------------------------------------------------

ROLES = [
    {"role_id": "super_admin",                "display_name": "Super Admin",                "description": "Full system access",                                "level": 0,  "is_system": True},
    {"role_id": "admin",                      "display_name": "Admin",                      "description": "Head office admin with national view",              "level": 1,  "is_system": True},
    {"role_id": "regional_manager",           "display_name": "Regional Manager",           "description": "Oversees multiple stores in a region",             "level": 2,  "is_system": False},
    {"role_id": "store_manager",              "display_name": "Store Manager (Store Karta)","description": "Manages all operations of a single store",         "level": 3,  "is_system": False},
    {"role_id": "assistant_store_manager",    "display_name": "Assistant Store Manager",    "description": "Supports Store Karta, acts in absence",            "level": 4,  "is_system": False},
    {"role_id": "department_manager",         "display_name": "Department Manager",         "description": "Manages a product department within a store",      "level": 5,  "is_system": False},
    {"role_id": "assistant_department_manager","display_name":"Assistant Department Manager","description": "Supports Department Manager",                      "level": 6,  "is_system": False},
    {"role_id": "head_cashier",               "display_name": "Head Cashier",               "description": "Leads cashier team, manages billing operations",   "level": 5,  "is_system": False},
    {"role_id": "warehouse_manager",          "display_name": "Warehouse Manager",          "description": "Manages supply chain and warehouse operations",    "level": 5,  "is_system": False},
    {"role_id": "senior_designer",            "display_name": "Senior Designer",            "description": "Leads design studio, handles complex consultations","level": 6,  "is_system": False},
    {"role_id": "senior_product_expert",      "display_name": "Senior Product Expert",      "description": "Expert salesperson, mentors product experts",      "level": 7,  "is_system": False},
    {"role_id": "senior_fitter",              "display_name": "Senior Fitter",              "description": "Expert fitter, handles complex installations",      "level": 7,  "is_system": False},
    {"role_id": "product_expert",             "display_name": "Product Expert",             "description": "Frontline sales staff for product categories",     "level": 8,  "is_system": False},
    {"role_id": "designer",                   "display_name": "Designer",                   "description": "Provides design consultation to customers",         "level": 8,  "is_system": False},
    {"role_id": "fitter",                     "display_name": "Fitter",                     "description": "Handles furniture assembly and installation",      "level": 8,  "is_system": False},
    {"role_id": "cashier",                    "display_name": "Cashier",                    "description": "Handles billing and payments",                      "level": 8,  "is_system": False},
    {"role_id": "site_supervisor",            "display_name": "Site Supervisor",            "description": "Supervises site/installation activities",          "level": 7,  "is_system": False},
    {"role_id": "logistics",                  "display_name": "Logistics Executive",        "description": "Handles delivery, dispatch, and logistics",         "level": 8,  "is_system": False},
    {"role_id": "customer_service",           "display_name": "Customer Service Executive", "description": "Handles customer complaints and after-sales",       "level": 8,  "is_system": False},
    {"role_id": "visual_merchandising",       "display_name": "Visual Merchandising Exec",  "description": "Manages store display and visual standards",        "level": 8,  "is_system": False},
    {"role_id": "maintenance",                "display_name": "Maintenance Executive",      "description": "Handles store maintenance and facilities",          "level": 8,  "is_system": False},
]


# ---------------------------------------------------------------------------
# Step 14  permissions.json
# ---------------------------------------------------------------------------

PERMISSIONS = [
    # Attendance
    {"permission_id": "attendance:checkin",            "resource": "attendance", "action": "checkin",           "description": "Mark attendance check-in"},
    {"permission_id": "attendance:checkout",           "resource": "attendance", "action": "checkout",          "description": "Mark attendance check-out"},
    {"permission_id": "attendance:view_own",           "resource": "attendance", "action": "view_own",          "description": "View own attendance history"},
    {"permission_id": "attendance:view_store",         "resource": "attendance", "action": "view_store",        "description": "View all attendance in store"},
    {"permission_id": "attendance:view_region",        "resource": "attendance", "action": "view_region",       "description": "View attendance across region"},
    {"permission_id": "attendance:view_all",           "resource": "attendance", "action": "view_all",          "description": "View national attendance"},
    {"permission_id": "attendance:approve_correction", "resource": "attendance", "action": "approve_correction","description": "Approve attendance correction requests"},
    # Targets
    {"permission_id": "target:view_own",               "resource": "target",     "action": "view_own",          "description": "View own targets"},
    {"permission_id": "target:view_store",             "resource": "target",     "action": "view_store",        "description": "View store-level targets"},
    {"permission_id": "target:view_region",            "resource": "target",     "action": "view_region",       "description": "View regional targets"},
    {"permission_id": "target:view_all",               "resource": "target",     "action": "view_all",          "description": "View national target command center"},
    {"permission_id": "target:create",                 "resource": "target",     "action": "create",            "description": "Create targets"},
    {"permission_id": "target:update",                 "resource": "target",     "action": "update",            "description": "Update targets"},
    {"permission_id": "target:delete",                 "resource": "target",     "action": "delete",            "description": "Delete targets"},
    {"permission_id": "target:import",                 "resource": "target",     "action": "import",            "description": "Bulk import targets via Excel"},
    # Incentives
    {"permission_id": "incentive:view_own",            "resource": "incentive",  "action": "view_own",          "description": "View own incentive"},
    {"permission_id": "incentive:view_store",          "resource": "incentive",  "action": "view_store",        "description": "View store incentives"},
    {"permission_id": "incentive:view_all",            "resource": "incentive",  "action": "view_all",          "description": "View national incentive command center"},
    {"permission_id": "incentive:approve",             "resource": "incentive",  "action": "approve",           "description": "Approve incentive payouts"},
    {"permission_id": "incentive:create",              "resource": "incentive",  "action": "create",            "description": "Create incentive plans"},
    # Users
    {"permission_id": "user:view_own",                 "resource": "user",       "action": "view_own",          "description": "View own profile"},
    {"permission_id": "user:view_store",               "resource": "user",       "action": "view_store",        "description": "View store team profiles"},
    {"permission_id": "user:view_all",                 "resource": "user",       "action": "view_all",          "description": "View all users"},
    {"permission_id": "user:create",                   "resource": "user",       "action": "create",            "description": "Create users"},
    {"permission_id": "user:update",                   "resource": "user",       "action": "update",            "description": "Update user profiles"},
    {"permission_id": "user:deactivate",               "resource": "user",       "action": "deactivate",        "description": "Deactivate users"},
    # Courses
    {"permission_id": "course:view_assigned",          "resource": "course",     "action": "view_assigned",     "description": "View assigned courses"},
    {"permission_id": "course:view_all",               "resource": "course",     "action": "view_all",          "description": "View all courses in catalog"},
    {"permission_id": "course:create",                 "resource": "course",     "action": "create",            "description": "Create courses"},
    {"permission_id": "course:assign",                 "resource": "course",     "action": "assign",            "description": "Assign courses to employees"},
    # Assignments
    {"permission_id": "assignment:view_own",           "resource": "assignment", "action": "view_own",          "description": "View own assignments"},
    {"permission_id": "assignment:submit",             "resource": "assignment", "action": "submit",            "description": "Submit assignment responses"},
    {"permission_id": "assignment:create",             "resource": "assignment", "action": "create",            "description": "Create assignments"},
    {"permission_id": "assignment:review",             "resource": "assignment", "action": "review",            "description": "Review and grade submissions"},
    # Reports
    {"permission_id": "report:own",                    "resource": "report",     "action": "own",               "description": "Export own performance reports"},
    {"permission_id": "report:store",                  "resource": "report",     "action": "store",             "description": "Export store reports"},
    {"permission_id": "report:region",                 "resource": "report",     "action": "region",            "description": "Export regional reports"},
    {"permission_id": "report:national",               "resource": "report",     "action": "national",          "description": "Export national reports"},
    # Settings
    {"permission_id": "settings:view",                 "resource": "settings",   "action": "view",              "description": "View app settings"},
    {"permission_id": "settings:update",               "resource": "settings",   "action": "update",            "description": "Update app settings"},
    {"permission_id": "settings:stores",               "resource": "settings",   "action": "stores",            "description": "Manage store configuration"},
]


# ---------------------------------------------------------------------------
# Step 15  role_permissions.json
# ---------------------------------------------------------------------------

ROLE_PERMISSIONS = {
    "super_admin": [p["permission_id"] for p in PERMISSIONS],

    "admin": [p["permission_id"] for p in PERMISSIONS if p["permission_id"] not in
              {"settings:update", "user:deactivate"}],

    "regional_manager": [
        "attendance:view_region", "attendance:view_store", "attendance:view_own",
        "attendance:checkin", "attendance:checkout",
        "target:view_region", "target:view_store", "target:view_own",
        "incentive:view_store", "incentive:view_own",
        "user:view_store", "user:view_own",
        "course:view_assigned", "course:view_all",
        "assignment:view_own", "assignment:submit", "assignment:review",
        "report:region", "report:store", "report:own",
        "settings:view",
    ],

    "store_manager": [
        "attendance:view_store", "attendance:view_own",
        "attendance:checkin", "attendance:checkout",
        "attendance:approve_correction",
        "target:view_store", "target:view_own",
        "incentive:view_store", "incentive:view_own",
        "user:view_store", "user:view_own",
        "course:view_assigned", "course:view_all", "course:assign",
        "assignment:view_own", "assignment:submit", "assignment:create", "assignment:review",
        "report:store", "report:own",
        "settings:view",
    ],

    "assistant_store_manager": [
        "attendance:view_store", "attendance:view_own",
        "attendance:checkin", "attendance:checkout",
        "attendance:approve_correction",
        "target:view_store", "target:view_own",
        "incentive:view_store", "incentive:view_own",
        "user:view_store", "user:view_own",
        "course:view_assigned", "course:view_all",
        "assignment:view_own", "assignment:submit", "assignment:review",
        "report:store", "report:own",
        "settings:view",
    ],

    "department_manager": [
        "attendance:view_store", "attendance:view_own",
        "attendance:checkin", "attendance:checkout",
        "target:view_store", "target:view_own",
        "incentive:view_own",
        "user:view_store", "user:view_own",
        "course:view_assigned", "course:view_all",
        "assignment:view_own", "assignment:submit", "assignment:review",
        "report:store", "report:own",
    ],

    "assistant_department_manager": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "head_cashier": [
        "attendance:view_store", "attendance:view_own",
        "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_store", "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "warehouse_manager": [
        "attendance:view_store", "attendance:view_own",
        "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_store", "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "senior_designer": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "senior_product_expert": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "senior_fitter": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "product_expert": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "fitter": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "designer": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "cashier": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "incentive:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "site_supervisor": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "logistics": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "customer_service": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "visual_merchandising": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "target:view_own",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],

    "maintenance": [
        "attendance:view_own", "attendance:checkin", "attendance:checkout",
        "user:view_own",
        "course:view_assigned",
        "assignment:view_own", "assignment:submit",
        "report:own",
    ],
}


def build_role_permissions():
    return [
        {"role_id": role, "permissions": perms}
        for role, perms in ROLE_PERMISSIONS.items()
    ]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print(" HomeTown Karmyogi - Role & Mapping Generator")
    print("=" * 60)

    employees = load("staff_users_import_clean.json")
    stores    = load("stores.json")

    if not employees:
        print("ERROR: staff_users_import_clean.json missing or empty")
        sys.exit(1)
    if not stores:
        print("ERROR: stores.json missing or empty")
        sys.exit(1)

    print(f"\nLoaded {len(employees)} employees, {len(stores)} stores")

    print("\n-- Step 9: employee_store_mapping.json --")
    save("employee_store_mapping.json", build_employee_store_mapping(employees, stores))

    print("\n-- Step 10: employee_role_classifications.json --")
    save("employee_role_classifications.json", build_role_classifications(employees))

    print("\n-- Step 11: manager_store_mapping.json --")
    mgr_map = build_manager_store_mapping(employees, stores)
    save("manager_store_mapping.json", mgr_map)

    print("\n-- Step 12: staff_by_manager_store_mapping.json --")
    save("staff_by_manager_store_mapping.json", build_staff_by_manager_mapping(employees, stores))

    print("\n-- Step 13: roles.json --")
    save("roles.json", ROLES)

    print("\n-- Step 14: permissions.json --")
    save("permissions.json", PERMISSIONS)

    print("\n-- Step 15: role_permissions.json --")
    save("role_permissions.json", build_role_permissions())

    print("\n" + "=" * 60)
    print(" All files generated successfully")
    print("=" * 60)

    # Quick stats
    emp_map  = load("employee_store_mapping.json")
    role_cls = load("employee_role_classifications.json")
    from collections import Counter
    role_dist = Counter(r["role"] for r in role_cls)
    print("\nRole distribution:")
    for role, count in sorted(role_dist.items(), key=lambda x: -x[1]):
        print(f"  {count:3d}  {role}")

    mgrs = load("manager_store_mapping.json")
    print(f"\nManagers identified: {len(mgrs)}")


if __name__ == "__main__":
    main()
