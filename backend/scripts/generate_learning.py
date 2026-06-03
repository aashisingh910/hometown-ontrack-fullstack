"""
Generate course, checklist, and related learning JSON files.

Outputs (storage/):
  courses.json, course_assigned_users.json, course_assignments.json,
  course_progress.json, learning_paths.json, learning_path_progress.json,
  checklist_templates.json, checklist_items.json, checklist_assignments.json,
  checklists.json, checklist_audit_logs.json
"""

import json, os
from datetime import date

STORAGE  = os.path.join(os.path.dirname(__file__), "..", "storage")
NOW_ISO  = "2026-05-29T10:00:00"
TODAY    = str(date(2026, 5, 29))
DS       = "seeded"
BS       = "real_employee_master"


def load(name):
    p = os.path.join(STORAGE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def save(name, data):
    p = os.path.join(STORAGE, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  saved  {name}  ({len(data)} records)")


# ---------------------------------------------------------------------------
# Course catalogue
# ---------------------------------------------------------------------------
COURSES = [
    {
        "course_id":           "course-001",
        "title":               "HomeTown Brand Induction",
        "category":            "Induction",
        "target_departments":  ["ALL"],
        "target_roles":        ["ALL"],
        "description":         "Brand values, store standards, service culture and HomeTown way of working",
        "duration_hours":      4,
        "modules_count":       4,
        "lessons_count":       12,
        "passing_score":       70,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            1,
    },
    {
        "course_id":           "course-002",
        "title":               "Furniture Sales Excellence",
        "category":            "Product Knowledge",
        "target_departments":  ["FURNITURE"],
        "target_roles":        ["product_expert", "senior_product_expert", "department_manager", "store_manager"],
        "description":         "Complete guide to furniture range – sofas, beds, wardrobes, dining; selling techniques and upsell strategies",
        "duration_hours":      6,
        "modules_count":       6,
        "lessons_count":       20,
        "passing_score":       75,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-003",
        "title":               "Homeware Product Knowledge",
        "category":            "Product Knowledge",
        "target_departments":  ["HOMEWARE"],
        "target_roles":        ["product_expert", "senior_product_expert", "department_manager"],
        "description":         "Cookware, décor, lighting, furnishings, rugs and home accessories catalogue knowledge",
        "duration_hours":      5,
        "modules_count":       5,
        "lessons_count":       16,
        "passing_score":       75,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-004",
        "title":               "Design Studio Consultation",
        "category":            "Skill Development",
        "target_departments":  ["DESIGN STUDIO"],
        "target_roles":        ["designer", "senior_designer"],
        "description":         "Space planning, design consultation workflow, measurement, quotation and customer closure techniques",
        "duration_hours":      8,
        "modules_count":       6,
        "lessons_count":       22,
        "passing_score":       80,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-005",
        "title":               "Installation SOP",
        "category":            "Operations",
        "target_departments":  ["FURNITURE"],
        "target_roles":        ["fitter", "senior_fitter", "site_supervisor"],
        "description":         "Furniture assembly procedures, safety protocols, quality check and site handover standards",
        "duration_hours":      5,
        "modules_count":       5,
        "lessons_count":       18,
        "passing_score":       80,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-006",
        "title":               "Cash Counter SOP",
        "category":            "Operations",
        "target_departments":  ["ACCOUNT & FINANCE"],
        "target_roles":        ["cashier", "head_cashier"],
        "description":         "POS operations, cash handling, card/UPI reconciliation, end-of-day closure procedures",
        "duration_hours":      3,
        "modules_count":       4,
        "lessons_count":       12,
        "passing_score":       85,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-007",
        "title":               "Logistics & Dispatch SOP",
        "category":            "Operations",
        "target_departments":  ["SUPPLY CHAIN MANAGEMENT"],
        "target_roles":        ["logistics", "warehouse_manager"],
        "description":         "Inbound/outbound logistics, inventory tagging, dispatch checklists, last-mile coordination",
        "duration_hours":      4,
        "modules_count":       4,
        "lessons_count":       14,
        "passing_score":       75,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-008",
        "title":               "Display Setup SOP",
        "category":            "Operations",
        "target_departments":  ["VISUAL MERCHANDISING"],
        "target_roles":        ["visual_merchandising"],
        "description":         "Planogram adherence, display standards, festive setup guidelines and audit procedures",
        "duration_hours":      4,
        "modules_count":       4,
        "lessons_count":       13,
        "passing_score":       75,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-009",
        "title":               "Customer Handling Excellence",
        "category":            "Skill Development",
        "target_departments":  ["CUSTOMER SERVICE", "ALL"],
        "target_roles":        ["customer_service", "product_expert", "senior_product_expert"],
        "description":         "Handling complaints, after-sales service, escalation matrix and CRM usage",
        "duration_hours":      4,
        "modules_count":       4,
        "lessons_count":       14,
        "passing_score":       75,
        "certificate_enabled": True,
        "is_mandatory":        False,
        "sequence":            3,
    },
    {
        "course_id":           "course-010",
        "title":               "Store Operations Leadership",
        "category":            "Leadership",
        "target_departments":  ["OPERATIONS", "ALL"],
        "target_roles":        ["store_manager", "assistant_store_manager", "regional_manager"],
        "description":         "Daily ops management, team briefings, performance reviews and escalation handling",
        "duration_hours":      6,
        "modules_count":       5,
        "lessons_count":       18,
        "passing_score":       75,
        "certificate_enabled": True,
        "is_mandatory":        True,
        "sequence":            2,
    },
    {
        "course_id":           "course-011",
        "title":               "Safety & Compliance",
        "category":            "Compliance",
        "target_departments":  ["ALL"],
        "target_roles":        ["ALL"],
        "description":         "Fire safety, evacuation, workplace safety norms and store compliance checklist",
        "duration_hours":      2,
        "modules_count":       3,
        "lessons_count":       9,
        "passing_score":       80,
        "certificate_enabled": False,
        "is_mandatory":        True,
        "sequence":            1,
    },
    {
        "course_id":           "course-012",
        "title":               "Upselling & Cross-Selling Masterclass",
        "category":            "Skill Development",
        "target_departments":  ["FURNITURE", "HOMEWARE"],
        "target_roles":        ["product_expert", "senior_product_expert", "department_manager"],
        "description":         "Identifying upsell triggers, warranty plans, home décor add-ons and premium product recommendations",
        "duration_hours":      3,
        "modules_count":       3,
        "lessons_count":       10,
        "passing_score":       70,
        "certificate_enabled": False,
        "is_mandatory":        False,
        "sequence":            3,
    },
]


def add_course_meta(c):
    return {
        **c,
        "status":        "published",
        "created_by":    "admin-001",
        "created_at":    "2026-04-01T00:00:00",
        "updated_at":    NOW_ISO,
        "data_source":   DS,
        "base_source":   BS,
    }


# ---------------------------------------------------------------------------
# course assignments (which employees get which courses)
# ---------------------------------------------------------------------------

def resolve_courses_for_role(role, dept):
    eligible = []
    for c in COURSES:
        roles = c["target_roles"]
        depts = c["target_departments"]
        role_match  = "ALL" in roles  or role in roles
        dept_match  = "ALL" in depts  or dept in depts
        if role_match or dept_match:
            eligible.append(c["course_id"])
    # Everyone gets induction + safety
    for must in ["course-001", "course-011"]:
        if must not in eligible:
            eligible.append(must)
    return list(dict.fromkeys(eligible))  # deduplicated, order preserved


def build_course_assignments(employees, cls_map):
    assignments   = []
    assigned_rows = []
    progress_rows = []

    for emp in employees:
        code = emp["employee_code"]
        cls  = cls_map.get(code, {})
        role = cls.get("role", "product_expert")
        dept = emp.get("department", "")

        course_ids = resolve_courses_for_role(role, dept)

        for cid in course_ids:
            asgn_id = f"ca-{code}-{cid}"
            assignments.append({
                "assignment_id":   asgn_id,
                "course_id":       cid,
                "employee_number": code,
                "assigned_by":     "admin-001",
                "assigned_at":     "2026-05-01T08:00:00",
                "due_date":        "2026-06-30",
                "mandatory":       next((c for c in COURSES if c["course_id"] == cid), {}).get("is_mandatory", False),
                "status":          "not_started",
                "data_source":     DS,
            })
            assigned_rows.append({
                "course_id":       cid,
                "employee_number": code,
                "employee_name":   emp["full_name"],
                "store_id":        f"store-{emp.get('site_code', '')}",
                "site_code":       emp.get("site_code", ""),
                "role":            role,
                "department":      dept,
                "assigned_at":     "2026-05-01T08:00:00",
            })
            progress_rows.append({
                "progress_id":      f"cp-{code}-{cid}",
                "course_id":        cid,
                "employee_number":  code,
                "employee_name":    emp["full_name"],
                "store_id":         f"store-{emp.get('site_code', '')}",
                "progress_percent": 0,
                "status":           "not_started",
                "lessons_completed":0,
                "quiz_score":       None,
                "certificate_issued": False,
                "started_at":       None,
                "completed_at":     None,
                "last_accessed_at": None,
                "data_source":      DS,
                "base_source":      BS,
            })

    return assignments, assigned_rows, progress_rows


# ---------------------------------------------------------------------------
# learning_paths.json
# ---------------------------------------------------------------------------
LEARNING_PATHS = [
    {
        "path_id":       "lp-001",
        "title":         "New Joiner Foundation",
        "description":   "Mandatory induction and safety training for all new employees",
        "target_roles":  ["ALL"],
        "course_sequence": ["course-001", "course-011"],
        "completion_days": 7,
        "is_mandatory":  True,
    },
    {
        "path_id":       "lp-002",
        "title":         "Furniture Sales Expert Path",
        "description":   "Full learning journey for furniture floor staff",
        "target_roles":  ["product_expert", "senior_product_expert"],
        "target_departments": ["FURNITURE"],
        "course_sequence": ["course-001", "course-011", "course-002", "course-012", "course-009"],
        "completion_days": 30,
        "is_mandatory":  True,
    },
    {
        "path_id":       "lp-003",
        "title":         "Homeware Sales Expert Path",
        "description":   "Full learning journey for homeware floor staff",
        "target_roles":  ["product_expert", "senior_product_expert"],
        "target_departments": ["HOMEWARE"],
        "course_sequence": ["course-001", "course-011", "course-003", "course-012", "course-009"],
        "completion_days": 30,
        "is_mandatory":  True,
    },
    {
        "path_id":       "lp-004",
        "title":         "Design Studio Excellence",
        "description":   "Design consultant complete learning path",
        "target_roles":  ["designer", "senior_designer"],
        "course_sequence": ["course-001", "course-011", "course-004", "course-002", "course-003"],
        "completion_days": 45,
        "is_mandatory":  True,
    },
    {
        "path_id":       "lp-005",
        "title":         "Installation & Fitter Certification",
        "description":   "Fitter safety and quality certification path",
        "target_roles":  ["fitter", "senior_fitter", "site_supervisor"],
        "course_sequence": ["course-001", "course-011", "course-005"],
        "completion_days": 14,
        "is_mandatory":  True,
    },
    {
        "path_id":       "lp-006",
        "title":         "Cash Counter Certification",
        "description":   "Billing and payment operations certification",
        "target_roles":  ["cashier", "head_cashier"],
        "course_sequence": ["course-001", "course-011", "course-006"],
        "completion_days": 14,
        "is_mandatory":  True,
    },
    {
        "path_id":       "lp-007",
        "title":         "Store Manager Leadership Path",
        "description":   "Leadership and operational excellence for store managers",
        "target_roles":  ["store_manager", "assistant_store_manager"],
        "course_sequence": ["course-001", "course-011", "course-010", "course-002", "course-003", "course-009"],
        "completion_days": 30,
        "is_mandatory":  True,
    },
    {
        "path_id":       "lp-008",
        "title":         "Supply Chain & Logistics Path",
        "description":   "Warehouse and logistics operations path",
        "target_roles":  ["warehouse_manager", "logistics"],
        "course_sequence": ["course-001", "course-011", "course-007"],
        "completion_days": 14,
        "is_mandatory":  True,
    },
]


def build_learning_paths():
    return [{**lp, "data_source": DS, "base_source": BS,
             "created_at": "2026-04-01T00:00:00"} for lp in LEARNING_PATHS]


def build_learning_path_progress(employees, cls_map):
    out = []
    for emp in employees:
        code = emp["employee_code"]
        cls  = cls_map.get(code, {})
        role = cls.get("role", "product_expert")
        dept = emp.get("department", "")

        for lp in LEARNING_PATHS:
            roles_match = "ALL" in lp["target_roles"] or role in lp["target_roles"]
            dept_match  = "target_departments" not in lp or dept in lp.get("target_departments", [])
            if not (roles_match and dept_match):
                continue
            out.append({
                "lp_progress_id":   f"lpp-{code}-{lp['path_id']}",
                "path_id":          lp["path_id"],
                "employee_number":  code,
                "employee_name":    emp["full_name"],
                "store_id":         f"store-{emp.get('site_code', '')}",
                "total_courses":    len(lp["course_sequence"]),
                "completed_courses": 0,
                "progress_percent": 0,
                "status":           "not_started",
                "started_at":       None,
                "completed_at":     None,
                "data_source":      DS,
                "base_source":      BS,
            })
    return out


# ---------------------------------------------------------------------------
# Checklists
# ---------------------------------------------------------------------------
CHECKLIST_TEMPLATES = [
    {
        "template_id":   "ctl-001",
        "title":         "Store Opening Checklist",
        "category":      "Daily Operations",
        "target_roles":  ["store_manager", "assistant_store_manager"],
        "frequency":     "daily",
        "description":   "Ensure store is ready for opening by 10:00 AM",
        "estimated_minutes": 20,
    },
    {
        "template_id":   "ctl-002",
        "title":         "Store Closing Checklist",
        "category":      "Daily Operations",
        "target_roles":  ["store_manager", "assistant_store_manager"],
        "frequency":     "daily",
        "description":   "End-of-day shutdown and security checks",
        "estimated_minutes": 25,
    },
    {
        "template_id":   "ctl-003",
        "title":         "Cash Closure Checklist",
        "category":      "Finance",
        "target_roles":  ["head_cashier", "cashier"],
        "frequency":     "daily",
        "description":   "EOD cash, card and UPI reconciliation",
        "estimated_minutes": 30,
    },
    {
        "template_id":   "ctl-004",
        "title":         "Installation Quality Checklist",
        "category":      "Quality",
        "target_roles":  ["fitter", "senior_fitter", "site_supervisor"],
        "frequency":     "per_job",
        "description":   "Quality sign-off before handover to customer",
        "estimated_minutes": 15,
    },
    {
        "template_id":   "ctl-005",
        "title":         "Display Setup Checklist",
        "category":      "Visual Merchandising",
        "target_roles":  ["visual_merchandising", "department_manager"],
        "frequency":     "weekly",
        "description":   "Planogram compliance and display freshness audit",
        "estimated_minutes": 45,
    },
    {
        "template_id":   "ctl-006",
        "title":         "Dispatch Readiness Checklist",
        "category":      "Logistics",
        "target_roles":  ["warehouse_manager", "logistics"],
        "frequency":     "daily",
        "description":   "Outbound shipment verification before dispatch",
        "estimated_minutes": 20,
    },
    {
        "template_id":   "ctl-007",
        "title":         "Floor Readiness Checklist",
        "category":      "Daily Operations",
        "target_roles":  ["department_manager", "assistant_department_manager"],
        "frequency":     "daily",
        "description":   "Floor display, staff briefing and product availability check",
        "estimated_minutes": 15,
    },
    {
        "template_id":   "ctl-008",
        "title":         "Customer Follow-up Checklist",
        "category":      "Sales",
        "target_roles":  ["product_expert", "senior_product_expert"],
        "frequency":     "weekly",
        "description":   "Follow up on walk-in leads and pending decisions",
        "estimated_minutes": 30,
    },
]

CHECKLIST_ITEMS_DEF = {
    "ctl-001": [
        "Lights and AC powered on",
        "Floor display properly arranged",
        "Price tags and signage in place",
        "POS terminals online",
        "Staff in uniform and at stations",
        "Security briefed",
        "Housekeeping complete",
        "Stock replenished from backroom",
    ],
    "ctl-002": [
        "All staff accounted for checkout",
        "POS closed and reports generated",
        "Cash secured in safe",
        "Lights and AC turned off",
        "Security system armed",
        "Unsold display items secured",
        "Tomorrow briefing notes shared",
        "CCTV check done",
    ],
    "ctl-003": [
        "Cash denominations counted",
        "Card terminal batch settled",
        "UPI settlement confirmed",
        "Petty cash reconciled",
        "Denominations verified",
        "EOD report printed",
        "Safe locked",
        "Discrepancy reported if any",
    ],
    "ctl-004": [
        "Assembly complete as per BOM",
        "All screws and fixtures tight",
        "Surface finish undamaged",
        "Functionality tested",
        "Site cleaned after installation",
        "Customer signature obtained",
        "Photos uploaded to system",
    ],
    "ctl-005": [
        "Planogram comparison done",
        "Damaged display items flagged",
        "Price tags visible and accurate",
        "Lighting adequate for display",
        "VM guidelines followed",
        "Festive elements updated",
        "Photos captured for record",
    ],
    "ctl-006": [
        "Outbound shipment list confirmed",
        "Items counted and tagged",
        "Packaging quality checked",
        "Dispatch docket generated",
        "Driver details recorded",
        "Customer notified",
        "Warehouse inventory updated",
    ],
    "ctl-007": [
        "Team briefing done",
        "Floor display reviewed",
        "Focus product of day shared",
        "Targets for the day communicated",
        "Pending complaints addressed",
        "Stock availability verified",
        "Customer areas clean",
    ],
    "ctl-008": [
        "Identify this week's open leads",
        "Call top 5 pending leads",
        "Log outcomes in CRM",
        "Identify stuck deals",
        "Escalate where required",
        "Set next follow-up date",
    ],
}


def build_checklist_templates():
    return [{
        **t, "data_source": DS, "base_source": BS,
        "created_at": "2026-04-01T00:00:00", "updated_at": NOW_ISO,
    } for t in CHECKLIST_TEMPLATES]


def build_checklist_items():
    out = []
    for t in CHECKLIST_TEMPLATES:
        tid   = t["template_id"]
        items = CHECKLIST_ITEMS_DEF.get(tid, [])
        for i, item in enumerate(items, 1):
            out.append({
                "item_id":     f"{tid}-item-{i:02d}",
                "template_id": tid,
                "sequence":    i,
                "item_text":   item,
                "is_mandatory": True,
                "data_source": DS,
            })
    return out


def build_checklist_assignments(employees, cls_map):
    out = []
    for emp in employees:
        code = emp["employee_code"]
        cls  = cls_map.get(code, {})
        role = cls.get("role", "product_expert")
        for t in CHECKLIST_TEMPLATES:
            if role in t["target_roles"]:
                out.append({
                    "assignment_id":   f"ctla-{code}-{t['template_id']}",
                    "template_id":     t["template_id"],
                    "employee_number": code,
                    "employee_name":   emp["full_name"],
                    "store_id":        f"store-{emp.get('site_code', '')}",
                    "site_code":       emp.get("site_code", ""),
                    "frequency":       t["frequency"],
                    "assigned_at":     "2026-05-01T08:00:00",
                    "is_active":       True,
                    "data_source":     DS,
                })
    return out


def build_checklists(assignments):
    # Generate one completed checklist instance per assignment for May 28 (yesterday)
    out = []
    for asgn in assignments[:200]:  # cap at 200 to keep file manageable
        t = next((x for x in CHECKLIST_TEMPLATES if x["template_id"] == asgn["template_id"]), {})
        items = CHECKLIST_ITEMS_DEF.get(asgn["template_id"], [])
        out.append({
            "checklist_id":    f"cl-{asgn['employee_number']}-{asgn['template_id']}-20260528",
            "assignment_id":   asgn["assignment_id"],
            "template_id":     asgn["template_id"],
            "employee_number": asgn["employee_number"],
            "employee_name":   asgn.get("employee_name", ""),
            "store_id":        asgn["store_id"],
            "date":            "2026-05-28",
            "completed_at":    "2026-05-28T20:30:00",
            "completed_items": len(items),
            "total_items":     len(items),
            "status":          "completed",
            "completion_pct":  100,
            "items_responses": [{"item_text": item, "checked": True} for item in items],
            "data_source":     DS,
            "base_source":     BS,
        })
    return out


def build_checklist_audit_logs(checklists):
    return [{
        "log_id":          f"cllog-{cl['checklist_id']}",
        "checklist_id":    cl["checklist_id"],
        "employee_number": cl["employee_number"],
        "action":          "checklist_completed",
        "performed_by":    cl["employee_number"],
        "timestamp":       cl["completed_at"],
        "data_source":     DS,
    } for cl in checklists[:50]]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print(" HomeTown Karmyogi - Learning & Checklist Generator")
    print("=" * 60)

    employees = load("staff_users_import_clean.json")
    cls_data  = load("employee_role_classifications.json")
    cls_map   = {c["employee_number"]: c for c in cls_data}

    print(f"\nLoaded: {len(employees)} employees")

    print("\n-- courses --")
    save("courses.json", [add_course_meta(c) for c in COURSES])

    print("\n-- course_assignments / assigned_users / progress --")
    assignments, assigned_rows, progress_rows = build_course_assignments(employees, cls_map)
    save("course_assignments.json",    assignments)
    save("course_assigned_users.json", assigned_rows)
    save("course_progress.json",       progress_rows)

    print("\n-- learning_paths --")
    save("learning_paths.json", build_learning_paths())

    print("\n-- learning_path_progress --")
    save("learning_path_progress.json", build_learning_path_progress(employees, cls_map))

    print("\n-- checklist_templates --")
    save("checklist_templates.json", build_checklist_templates())

    print("\n-- checklist_items --")
    save("checklist_items.json", build_checklist_items())

    print("\n-- checklist_assignments --")
    checklist_asgns = build_checklist_assignments(employees, cls_map)
    save("checklist_assignments.json", checklist_asgns)

    print("\n-- checklists (completed instances) --")
    cls_instances = build_checklists(checklist_asgns)
    save("checklists.json", cls_instances)

    print("\n-- checklist_audit_logs --")
    save("checklist_audit_logs.json", build_checklist_audit_logs(cls_instances))

    print("\n" + "=" * 60)
    print(" Learning & Checklist files generated")
    print("=" * 60)


if __name__ == "__main__":
    main()
