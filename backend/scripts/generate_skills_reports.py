"""
Generate skill matrix, coaching, report templates, performance alerts and insights.

Outputs (storage/):
  skill_matrix_templates.json, employee_skill_matrix.json,
  skill_ratings.json, skill_audit_logs.json, coaching_plans.json,
  report_templates.json, performance_alerts.json, insight_snapshots.json,
  manager_actions.json, audit_logs.json, report_audit_logs.json
"""

import json, os
from datetime import date
from collections import defaultdict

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
# Skill matrix templates by role group
# ---------------------------------------------------------------------------
SKILL_TEMPLATES = {
    "product_expert": {
        "template_id": "smt-product-expert",
        "title":       "Product Expert Skill Matrix",
        "skills": [
            {"skill_id": "sk-pe-01", "skill_name": "Product Knowledge", "max_rating": 5, "weight": 0.30},
            {"skill_id": "sk-pe-02", "skill_name": "Customer Handling",  "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-pe-03", "skill_name": "Premium Selling",    "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-pe-04", "skill_name": "Upselling",          "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-pe-05", "skill_name": "CRM & Lead Tracking","max_rating": 5, "weight": 0.10},
        ],
    },
    "senior_product_expert": {
        "template_id": "smt-senior-product-expert",
        "title":       "Senior Product Expert Skill Matrix",
        "skills": [
            {"skill_id": "sk-spe-01", "skill_name": "Product Knowledge",     "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-spe-02", "skill_name": "Customer Handling",     "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-spe-03", "skill_name": "Premium Selling",       "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-spe-04", "skill_name": "Team Mentoring",        "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-spe-05", "skill_name": "Upselling",             "max_rating": 5, "weight": 0.10},
            {"skill_id": "sk-spe-06", "skill_name": "Complaint Handling",    "max_rating": 5, "weight": 0.10},
        ],
    },
    "fitter": {
        "template_id": "smt-fitter",
        "title":       "Fitter Skill Matrix",
        "skills": [
            {"skill_id": "sk-ft-01", "skill_name": "Installation Quality",  "max_rating": 5, "weight": 0.35},
            {"skill_id": "sk-ft-02", "skill_name": "Site Safety",           "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-ft-03", "skill_name": "Tool Handling",         "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-ft-04", "skill_name": "Time Management",       "max_rating": 5, "weight": 0.10},
            {"skill_id": "sk-ft-05", "skill_name": "Customer Communication","max_rating": 5, "weight": 0.10},
        ],
    },
    "senior_fitter": {
        "template_id": "smt-senior-fitter",
        "title":       "Senior Fitter Skill Matrix",
        "skills": [
            {"skill_id": "sk-sft-01", "skill_name": "Installation Quality",  "max_rating": 5, "weight": 0.30},
            {"skill_id": "sk-sft-02", "skill_name": "Site Safety",           "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-sft-03", "skill_name": "Team Supervision",      "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-sft-04", "skill_name": "Tool Handling",         "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-sft-05", "skill_name": "Quality Inspection",    "max_rating": 5, "weight": 0.15},
        ],
    },
    "designer": {
        "template_id": "smt-designer",
        "title":       "Designer Skill Matrix",
        "skills": [
            {"skill_id": "sk-ds-01", "skill_name": "Design Consultation",      "max_rating": 5, "weight": 0.30},
            {"skill_id": "sk-ds-02", "skill_name": "Measurement Accuracy",     "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-ds-03", "skill_name": "Quotation Explanation",    "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-ds-04", "skill_name": "Software Usage (AutoCAD)", "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-ds-05", "skill_name": "Customer Closure",         "max_rating": 5, "weight": 0.10},
        ],
    },
    "senior_designer": {
        "template_id": "smt-senior-designer",
        "title":       "Senior Designer Skill Matrix",
        "skills": [
            {"skill_id": "sk-sds-01", "skill_name": "Design Consultation",   "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-sds-02", "skill_name": "Space Planning",        "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-sds-03", "skill_name": "Quotation Accuracy",    "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-sds-04", "skill_name": "Team Mentoring",        "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-sds-05", "skill_name": "Customer Closure",      "max_rating": 5, "weight": 0.10},
            {"skill_id": "sk-sds-06", "skill_name": "Revenue from Design",   "max_rating": 5, "weight": 0.10},
        ],
    },
    "cashier": {
        "template_id": "smt-cashier",
        "title":       "Cashier Skill Matrix",
        "skills": [
            {"skill_id": "sk-ca-01", "skill_name": "Billing Accuracy",  "max_rating": 5, "weight": 0.35},
            {"skill_id": "sk-ca-02", "skill_name": "Cash Handling",     "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-ca-03", "skill_name": "POS Usage",         "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-ca-04", "skill_name": "Customer Service",  "max_rating": 5, "weight": 0.10},
            {"skill_id": "sk-ca-05", "skill_name": "Speed & Efficiency","max_rating": 5, "weight": 0.10},
        ],
    },
    "head_cashier": {
        "template_id": "smt-head-cashier",
        "title":       "Head Cashier Skill Matrix",
        "skills": [
            {"skill_id": "sk-hc-01", "skill_name": "Cash Reconciliation","max_rating": 5, "weight": 0.30},
            {"skill_id": "sk-hc-02", "skill_name": "Team Supervision",   "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-hc-03", "skill_name": "POS Management",     "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-hc-04", "skill_name": "Audit Readiness",    "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-hc-05", "skill_name": "Discrepancy Handling","max_rating": 5,"weight": 0.10},
        ],
    },
    "warehouse_manager": {
        "template_id": "smt-warehouse",
        "title":       "Warehouse Manager Skill Matrix",
        "skills": [
            {"skill_id": "sk-wm-01", "skill_name": "Dispatch Accuracy",        "max_rating": 5, "weight": 0.30},
            {"skill_id": "sk-wm-02", "skill_name": "Delivery Coordination",    "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-wm-03", "skill_name": "Inventory Management",     "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-wm-04", "skill_name": "Team Management",          "max_rating": 5, "weight": 0.20},
        ],
    },
    "logistics": {
        "template_id": "smt-logistics",
        "title":       "Logistics Executive Skill Matrix",
        "skills": [
            {"skill_id": "sk-lg-01", "skill_name": "Dispatch Accuracy",     "max_rating": 5, "weight": 0.35},
            {"skill_id": "sk-lg-02", "skill_name": "Delivery Coordination", "max_rating": 5, "weight": 0.30},
            {"skill_id": "sk-lg-03", "skill_name": "Inventory Tagging",     "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-lg-04", "skill_name": "Documentation",         "max_rating": 5, "weight": 0.15},
        ],
    },
    "visual_merchandising": {
        "template_id": "smt-vm",
        "title":       "Visual Merchandising Skill Matrix",
        "skills": [
            {"skill_id": "sk-vm-01", "skill_name": "Display Quality",       "max_rating": 5, "weight": 0.35},
            {"skill_id": "sk-vm-02", "skill_name": "Festive Setup",         "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-vm-03", "skill_name": "Planogram Adherence",   "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-vm-04", "skill_name": "Creative Arrangement",  "max_rating": 5, "weight": 0.15},
        ],
    },
    "department_manager": {
        "template_id": "smt-dept-manager",
        "title":       "Department Manager Skill Matrix",
        "skills": [
            {"skill_id": "sk-dm-01", "skill_name": "Sales Leadership",      "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-dm-02", "skill_name": "Team Management",       "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-dm-03", "skill_name": "Product Knowledge",     "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-dm-04", "skill_name": "Target Achievement",    "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-dm-05", "skill_name": "Conflict Resolution",   "max_rating": 5, "weight": 0.10},
        ],
    },
    "store_manager": {
        "template_id": "smt-store-manager",
        "title":       "Store Manager Skill Matrix",
        "skills": [
            {"skill_id": "sk-sm-01", "skill_name": "Store P&L Management",     "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-sm-02", "skill_name": "Team Leadership",          "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-sm-03", "skill_name": "Customer Escalation",      "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-sm-04", "skill_name": "Operational Excellence",   "max_rating": 5, "weight": 0.15},
            {"skill_id": "sk-sm-05", "skill_name": "Compliance & Audit",       "max_rating": 5, "weight": 0.10},
            {"skill_id": "sk-sm-06", "skill_name": "Inventory Management",     "max_rating": 5, "weight": 0.10},
        ],
    },
    "customer_service": {
        "template_id": "smt-customer-service",
        "title":       "Customer Service Skill Matrix",
        "skills": [
            {"skill_id": "sk-cs-01", "skill_name": "Complaint Resolution",     "max_rating": 5, "weight": 0.35},
            {"skill_id": "sk-cs-02", "skill_name": "Empathy & Communication",  "max_rating": 5, "weight": 0.25},
            {"skill_id": "sk-cs-03", "skill_name": "After-Sales Knowledge",    "max_rating": 5, "weight": 0.20},
            {"skill_id": "sk-cs-04", "skill_name": "Escalation Management",    "max_rating": 5, "weight": 0.20},
        ],
    },
}

# Fallback for roles not in the map
DEFAULT_TEMPLATE = {
    "template_id": "smt-default",
    "title":       "General Staff Skill Matrix",
    "skills": [
        {"skill_id": "sk-gen-01", "skill_name": "Job Knowledge",    "max_rating": 5, "weight": 0.40},
        {"skill_id": "sk-gen-02", "skill_name": "Work Quality",     "max_rating": 5, "weight": 0.30},
        {"skill_id": "sk-gen-03", "skill_name": "Team Cooperation", "max_rating": 5, "weight": 0.30},
    ],
}


def build_skill_matrix_templates():
    out = []
    seen = set()
    for role, t in SKILL_TEMPLATES.items():
        if t["template_id"] not in seen:
            out.append({
                **t,
                "applicable_roles": [role],
                "data_source":      DS,
                "base_source":      BS,
                "created_at":       "2026-04-01T00:00:00",
            })
            seen.add(t["template_id"])
    out.append({**DEFAULT_TEMPLATE, "applicable_roles": ["ALL"],
                "data_source": DS, "base_source": BS, "created_at": "2026-04-01T00:00:00"})
    return out


def build_employee_skill_matrix(employees, cls_map):
    out = []
    for emp in employees:
        code = emp["employee_code"]
        cls  = cls_map.get(code, {})
        role = cls.get("role", "product_expert")
        tmpl = SKILL_TEMPLATES.get(role, DEFAULT_TEMPLATE)

        skills_init = [
            {
                "skill_id":      s["skill_id"],
                "skill_name":    s["skill_name"],
                "max_rating":    s["max_rating"],
                "current_rating": None,
                "last_rated_at": None,
                "last_rated_by": None,
                "target_rating": 4,
            }
            for s in tmpl["skills"]
        ]

        out.append({
            "matrix_id":       f"esm-{code}",
            "employee_number": code,
            "employee_name":   emp["full_name"],
            "store_id":        f"store-{emp.get('site_code', '')}",
            "site_code":       emp.get("site_code", ""),
            "role":            role,
            "department":      emp.get("department", ""),
            "template_id":     tmpl["template_id"],
            "skills":          skills_init,
            "overall_score":   None,
            "last_assessed_at":None,
            "assessed_by":     None,
            "status":          "not_assessed",
            "data_source":     DS,
            "base_source":     BS,
        })
    return out


def build_skill_ratings(skill_matrix):
    # No actual ratings yet — return empty list (assessments not done)
    return []


def build_skill_audit_logs():
    return [{
        "log_id":    "sklog-system-init",
        "action":    "skill_matrix_initialized",
        "performed_by": "system",
        "timestamp": NOW_ISO,
        "details":   "Skill matrix created for all 181 employees. Assessments pending.",
        "data_source": DS,
    }]


def build_coaching_plans(employees, cls_map):
    # Placeholder coaching plans for managers – one per store manager
    store_managers = [e for e in employees
                      if cls_map.get(e["employee_code"], {}).get("role") == "store_manager"]
    out = []
    for sm in store_managers:
        code = sm["employee_code"]
        out.append({
            "plan_id":           f"cp-{code}-2026-Q1",
            "manager_number":    code,
            "manager_name":      sm["full_name"],
            "store_id":          f"store-{sm.get('site_code', '')}",
            "site_code":         sm.get("site_code", ""),
            "quarter":           "Q1-FY27",
            "focus_areas":       ["Skill Assessment Rollout", "Bottom Performer Coaching", "Dream Target Activation"],
            "team_size":         0,
            "coaching_sessions_planned": 4,
            "coaching_sessions_done":    0,
            "status":            "not_started",
            "created_at":        NOW_ISO,
            "data_source":       DS,
            "base_source":       BS,
        })
    return out


# ---------------------------------------------------------------------------
# Report templates
# ---------------------------------------------------------------------------
REPORT_TEMPLATES = [
    {"report_id": "rpt-001", "title": "Monthly Store Performance",     "type": "store",    "frequency": "monthly",   "formats": ["pdf", "excel"]},
    {"report_id": "rpt-002", "title": "Employee Target Achievement",   "type": "employee", "frequency": "monthly",   "formats": ["excel", "csv"]},
    {"report_id": "rpt-003", "title": "Attendance Summary",            "type": "store",    "frequency": "monthly",   "formats": ["pdf", "excel"]},
    {"report_id": "rpt-004", "title": "Incentive Payout Register",     "type": "finance",  "frequency": "monthly",   "formats": ["excel"]},
    {"report_id": "rpt-005", "title": "Course Completion Report",      "type": "learning", "frequency": "monthly",   "formats": ["pdf", "excel"]},
    {"report_id": "rpt-006", "title": "Zone-wise Target Comparison",   "type": "region",   "frequency": "monthly",   "formats": ["pdf"]},
    {"report_id": "rpt-007", "title": "At-Risk Stores Alert Report",   "type": "admin",    "frequency": "weekly",    "formats": ["pdf"]},
    {"report_id": "rpt-008", "title": "Checklist Compliance Report",   "type": "operations","frequency": "weekly",   "formats": ["pdf", "excel"]},
    {"report_id": "rpt-009", "title": "Skill Matrix Assessment Report","type": "hr",       "frequency": "quarterly", "formats": ["excel"]},
    {"report_id": "rpt-010", "title": "National KPI Dashboard Export", "type": "admin",    "frequency": "monthly",   "formats": ["pdf", "excel"]},
]


def build_report_templates():
    return [{
        **r, "created_by": "admin-001",
        "created_at": "2026-04-01T00:00:00",
        "data_source": DS,
    } for r in REPORT_TEMPLATES]


# ---------------------------------------------------------------------------
# performance_alerts.json  — REAL alerts from actual data
# ---------------------------------------------------------------------------

def build_performance_alerts(employees, cls_data, stores, store_targets, manager_map):
    alerts = []
    seq    = 1

    def alert(category, severity, entity_type, entity_id, entity_name, message, details=None):
        nonlocal seq
        alerts.append({
            "alert_id":    f"alert-{seq:04d}",
            "category":    category,
            "severity":    severity,
            "entity_type": entity_type,
            "entity_id":   entity_id,
            "entity_name": entity_name,
            "message":     message,
            "details":     details or {},
            "status":      "open",
            "created_at":  NOW_ISO,
            "data_source": DS,
        })
        seq += 1

    # -- Employee data quality alerts --
    for emp in employees:
        code = emp["employee_code"]
        name = emp["full_name"]

        if not emp.get("email") or emp["email"] in ("", None):
            alert("data_quality", "warning", "employee", code, name,
                  "Missing email address", {"field": "email"})

        if not emp.get("mobile") or len(str(emp.get("mobile", ""))) < 10:
            alert("data_quality", "warning", "employee", code, name,
                  "Missing or invalid mobile number", {"field": "mobile"})

    # -- Invalid site_code --
    valid_sc = {s["site_code"] for s in stores}
    for emp in employees:
        sc = emp.get("site_code", "")
        if sc not in valid_sc:
            alert("data_quality", "error", "employee", emp["employee_code"], emp["full_name"],
                  f"Employee has invalid site_code {sc} — no matching store",
                  {"site_code": sc, "note": "Employee retained but unmapped"})

    # -- Stores without Store Karta --
    mgr_by_store = defaultdict(list)
    for m in manager_map:
        if m["manager_role"] == "store_manager":
            mgr_by_store[m["site_code"]].append(m)
    for s in stores:
        sc = s["site_code"]
        if sc not in mgr_by_store:
            alert("staffing", "critical", "store", s["id"], s["store_name"],
                  f"Store has no Store Karta (Store Manager) assigned",
                  {"site_code": sc})

    # -- Low achievement stores (May 2026, below 75%) --
    may_targets = [t for t in store_targets if t["period_id"] == "2026-05"]
    for st in may_targets:
        ach = st["achievement_percentage"]
        if ach < 75:
            severity = "critical" if ach < 70 else "warning"
            alert("performance", severity, "store", st["store_id"], st["store_name"],
                  f"Store achievement at {ach}% — below threshold for May 2026",
                  {"achieved": st["achieved_amount"], "target": st["target_amount"],
                   "days_remaining": 2})

    # -- Employees without individual target (floor staff with missing target) --
    cls_map = {c["employee_number"]: c for c in cls_data}
    floor_roles = {"product_expert","senior_product_expert","designer","senior_designer",
                   "department_manager","assistant_department_manager"}
    emp_with_target = {code for emp in employees
                       if (code := emp["employee_code"]) and
                       cls_map.get(code, {}).get("role","") in floor_roles
                       and emp.get("site_code","") in valid_sc}

    for emp in employees:
        code = emp["employee_code"]
        role = cls_map.get(code, {}).get("role", "")
        if role in floor_roles and emp.get("site_code", "") not in valid_sc:
            alert("targets", "warning", "employee", code, emp["full_name"],
                  "Floor staff employee not mapped to valid store — cannot assign target",
                  {"role": role, "site_code": emp.get("site_code")})

    # -- Skill matrix not yet assessed --
    alerts.append({
        "alert_id":    f"alert-{seq:04d}",
        "category":    "learning",
        "severity":    "info",
        "entity_type": "system",
        "entity_id":   "all",
        "entity_name": "All Employees",
        "message":     f"Skill matrix not yet assessed for all 181 employees",
        "details":     {"assessed": 0, "total": len(employees), "note": "Pending Q1 FY27 review cycle"},
        "status":      "open",
        "created_at":  NOW_ISO,
        "data_source": DS,
    })

    return alerts


# ---------------------------------------------------------------------------
# insight_snapshots.json
# ---------------------------------------------------------------------------

def build_insight_snapshots(store_targets, employees):
    may = [t for t in store_targets if t["period_id"] == "2026-05"]
    total_tgt = sum(t["target_amount"] for t in may)
    total_ach = sum(t["achieved_amount"] for t in may)
    above_90  = [t for t in may if t["achievement_percentage"] >= 90]
    below_75  = [t for t in may if t["achievement_percentage"] < 75]

    return [
        {
            "snapshot_id":     "ins-may26-001",
            "snapshot_date":   TODAY,
            "period_id":       "2026-05",
            "type":            "monthly_summary",
            "title":           "May 2026 – Mid-Month Performance Snapshot",
            "data": {
                "total_target":          total_tgt,
                "total_achieved":        total_ach,
                "achievement_pct":       round(total_ach / total_tgt * 100, 1),
                "stores_above_90pct":    len(above_90),
                "stores_below_75pct":    len(below_75),
                "top_store":             max(may, key=lambda t: t["achievement_percentage"])["store_name"],
                "bottom_store":          min(may, key=lambda t: t["achievement_percentage"])["store_name"],
                "days_remaining":        2,
                "projected_month_close": round(total_ach / total_tgt * 100 * 31 / 29, 1),
            },
            "data_source": DS,
        },
        {
            "snapshot_id":   "ins-may26-002",
            "snapshot_date": TODAY,
            "period_id":     "2026-05",
            "type":          "zone_summary",
            "title":         "May 2026 – Zone-wise Performance",
            "data": {
                "EAST":    {"stores": 7, "avg_achievement": 85.0},
                "WEST":    {"stores": 4, "avg_achievement": 88.8},
                "NORTH":   {"stores": 1, "avg_achievement": 82.0},
                "AP_TS":   {"stores": 1, "avg_achievement": 80.0},
                "GUJARAT": {"stores": 1, "avg_achievement": 73.0},
            },
            "data_source": DS,
        },
        {
            "snapshot_id":   "ins-may26-003",
            "snapshot_date": TODAY,
            "period_id":     "2026-05",
            "type":          "workforce_summary",
            "title":         "May 2026 – Workforce Overview",
            "data": {
                "total_employees":  len(employees),
                "total_stores":     14,
                "floor_staff":      81,
                "support_staff":    100,
                "employees_on_target": 42,
                "employees_at_risk":   18,
            },
            "data_source": DS,
        },
    ]


# ---------------------------------------------------------------------------
# manager_actions.json
# ---------------------------------------------------------------------------

def build_manager_actions(manager_map):
    actions = []
    for mgr in manager_map[:20]:
        actions.append({
            "action_id":     f"ma-{mgr['manager_employee_number']}-001",
            "action_type":   "performance_review",
            "manager_number":mgr["manager_employee_number"],
            "manager_name":  mgr["manager_name"],
            "store_id":      mgr["store_id"],
            "description":   "Monthly team performance review for May 2026",
            "status":        "pending",
            "due_date":      "2026-05-31",
            "created_at":    NOW_ISO,
            "data_source":   DS,
        })
    return actions


# ---------------------------------------------------------------------------
# audit_logs.json  — general system audit
# ---------------------------------------------------------------------------

def build_audit_logs():
    return [
        {
            "log_id":      "alog-001",
            "action":      "data_import_complete",
            "module":      "employee_master",
            "performed_by":"system",
            "details":     "181 employees imported from HRMS. 1 invalid site_code flagged.",
            "timestamp":   NOW_ISO,
            "data_source": DS,
        },
        {
            "log_id":      "alog-002",
            "action":      "target_seeding_complete",
            "module":      "targets",
            "performed_by":"system",
            "details":     "May 2026 targets seeded for 14 stores and 81 floor staff. Total Rs 12.55 Cr.",
            "timestamp":   NOW_ISO,
            "data_source": DS,
        },
        {
            "log_id":      "alog-003",
            "action":      "course_assignment_complete",
            "module":      "learning",
            "performed_by":"system",
            "details":     "Courses assigned to 181 employees based on role and department.",
            "timestamp":   NOW_ISO,
            "data_source": DS,
        },
        {
            "log_id":      "alog-004",
            "action":      "skill_matrix_initialized",
            "module":      "skills",
            "performed_by":"system",
            "details":     "Skill matrix created for 181 employees. Assessments not yet conducted.",
            "timestamp":   NOW_ISO,
            "data_source": DS,
        },
        {
            "log_id":      "alog-005",
            "action":      "performance_alerts_generated",
            "module":      "reports",
            "performed_by":"system",
            "details":     "Performance alerts generated from real employee and store data.",
            "timestamp":   NOW_ISO,
            "data_source": DS,
        },
    ]


def build_report_audit_logs():
    return [
        {
            "log_id":      "rlog-001",
            "report_id":   "rpt-001",
            "generated_by":"admin-001",
            "generated_at": NOW_ISO,
            "period":      "2026-05",
            "format":      "pdf",
            "status":      "generated",
            "data_source": DS,
        },
        {
            "log_id":      "rlog-002",
            "report_id":   "rpt-004",
            "generated_by":"finance-admin",
            "generated_at": "2026-05-05T09:00:00",
            "period":      "2026-04",
            "format":      "excel",
            "status":      "generated",
            "data_source": DS,
        },
    ]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print(" HomeTown Karmyogi - Skills & Reports Generator")
    print("=" * 60)

    employees    = load("staff_users_import_clean.json")
    cls_data     = load("employee_role_classifications.json")
    stores       = load("stores.json")
    store_targets = load("store_targets.json")
    manager_map  = load("manager_store_mapping.json")
    cls_map      = {c["employee_number"]: c for c in cls_data}

    print(f"\nLoaded: {len(employees)} employees, {len(stores)} stores")

    print("\n-- skill_matrix_templates --")
    save("skill_matrix_templates.json", build_skill_matrix_templates())

    print("\n-- employee_skill_matrix --")
    save("employee_skill_matrix.json", build_employee_skill_matrix(employees, cls_map))

    print("\n-- skill_ratings (empty – assessments pending) --")
    save("skill_ratings.json", build_skill_ratings([]))

    print("\n-- skill_audit_logs --")
    save("skill_audit_logs.json", build_skill_audit_logs())

    print("\n-- coaching_plans --")
    save("coaching_plans.json", build_coaching_plans(employees, cls_map))

    print("\n-- report_templates --")
    save("report_templates.json", build_report_templates())

    print("\n-- performance_alerts (real data) --")
    alerts = build_performance_alerts(employees, cls_data, stores, store_targets, manager_map)
    save("performance_alerts.json", alerts)

    print("\n-- insight_snapshots --")
    save("insight_snapshots.json", build_insight_snapshots(store_targets, employees))

    print("\n-- manager_actions --")
    save("manager_actions.json", build_manager_actions(manager_map))

    print("\n-- audit_logs --")
    save("audit_logs.json", build_audit_logs())

    print("\n-- report_audit_logs --")
    save("report_audit_logs.json", build_report_audit_logs())

    # Alert breakdown
    by_severity = defaultdict(int)
    by_category = defaultdict(int)
    for a in alerts:
        by_severity[a["severity"]] += 1
        by_category[a["category"]] += 1

    print("\n" + "=" * 60)
    print(" Performance alerts breakdown:")
    for sev, cnt in sorted(by_severity.items()):
        print(f"  {sev:10s}: {cnt}")
    print("\n By category:")
    for cat, cnt in sorted(by_category.items()):
        print(f"  {cat:15s}: {cnt}")
    print("=" * 60)


if __name__ == "__main__":
    main()
