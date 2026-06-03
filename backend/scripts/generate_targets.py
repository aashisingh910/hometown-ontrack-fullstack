"""
Generate target and incentive JSON files.

Outputs (storage/):
  target_periods.json, store_targets.json, employee_targets.json,
  monthly_targets.json, monthly_targets_may_2026.json, daily_targets.json,
  target_actions.json, target_achievement_snapshots.json,
  incentive_rules.json, employee_incentives.json, incentive_earnings.json,
  incentive_payouts.json, dream_targets.json, incentive_audit_logs.json
"""

import json, os, math, random
from datetime import date, timedelta
from collections import defaultdict

random.seed(42)

STORAGE = os.path.join(os.path.dirname(__file__), "..", "storage")
NOW_ISO  = "2026-05-29T10:00:00"
TODAY    = date(2026, 5, 29)
DS       = "seeded"
BS       = "real_employee_master"

# ---------------------------------------------------------------------------
# Store monthly targets (May 2026, Rs)  — Total ~12.55 Cr
# ---------------------------------------------------------------------------
STORE_MAY_TARGETS = {
    "6150": 15_000_000,   # Pune Seasons Mall – largest
    "6343": 12_500_000,   # Nagpur Wardha Road
    "6352": 11_500_000,   # Kolkata Bhavanipur (23 staff)
    "6140": 10_000_000,   # Lucknow Gomti Nagar
    "6357":  9_500_000,   # Kolkata DCN Mall
    "6139":  8_500_000,   # Patna Bhavya
    "6346":  8_000_000,   # Siliguri Cosmos Mall
    "6036":  8_000_000,   # Bhubaneswar Janpath
    "6095":  7_500_000,   # Visakhapatnam CMR
    "6063":  7_500_000,   # Nashik City Center
    "6068":  7_500_000,   # Aurangabad Prozone
    "6501":  7_000_000,   # Ahmedabad Acropolis
    "6144":  7_000_000,   # Raipur Lalganga
    "6098":  6_500_000,   # Guwahati Lachit Nagar – smallest
}

# Achievement rates for May 2026 (as of day 29/31)
STORE_ACH_RATE = {
    "6150": 1.05, "6343": 0.99, "6139": 0.96, "6352": 0.95,
    "6346": 0.88, "6036": 0.85, "6140": 0.82, "6095": 0.80,
    "6068": 0.78, "6144": 0.76, "6357": 0.73, "6063": 0.73,
    "6501": 0.73, "6098": 0.70,
}

# Historical month-over-month variation (Dec25–Apr26 vs May26 base)
HIST_VARIATION = {
    "2025-12": 0.90, "2026-01": 0.85, "2026-02": 0.88,
    "2026-03": 0.95, "2026-04": 0.98,
}

# Floor staff roles eligible for individual targets
FLOOR_ROLES = {
    "department_manager", "assistant_department_manager",
    "senior_product_expert", "product_expert",
    "senior_designer", "designer",
}

# Monthly target by role (Rs)
ROLE_TARGET = {
    "department_manager":           1_500_000,
    "assistant_department_manager":   900_000,
    "senior_product_expert":          900_000,
    "product_expert":                 600_000,
    "senior_designer":                800_000,
    "designer":                       500_000,
}

INCENTIVE_RATE    = 0.10
INCENTIVE_MIN_ACH = 0.70
DREAM_MULT        = 1.25
DREAM_INC_RATE    = 0.15

DAY_WEIGHT = {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0, 4: 1.2, 5: 1.5, 6: 1.3}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load(name):
    p = os.path.join(STORAGE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def save(name, data):
    p = os.path.join(STORAGE, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    n = len(data) if isinstance(data, list) else len(data)
    print(f"  saved  {name}  ({n} records)")


def fmt(amount):
    return round(amount)


def ach_amount(target, rate):
    return fmt(target * rate)


def shortfall(target, achieved):
    return max(0, fmt(target - achieved))


def pct(achieved, target):
    if target == 0:
        return 0.0
    return round(achieved / target * 100, 1)


def period_label(ym):
    y, m = ym.split("-")
    months = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{months[int(m)]} {y}"


def period_quarter(ym):
    m = int(ym.split("-")[1])
    if m >= 4:
        qn = (m - 4) // 3 + 1
        fy = int(ym.split("-")[0]) + 1
    else:
        qn = (m + 8) // 3
        fy = int(ym.split("-")[0])
    return f"Q{qn}-FY{str(fy)[-2:]}"


def month_dates(ym):
    y, m = int(ym.split("-")[0]), int(ym.split("-")[1])
    start = date(y, m, 1)
    if m == 12:
        end = date(y + 1, 1, 1) - timedelta(1)
    else:
        end = date(y, m + 1, 1) - timedelta(1)
    return start, end


def working_days(start, end):
    days = 0
    d = start
    while d <= end:
        if d.weekday() != 6:
            days += 1
        d += timedelta(1)
    return days


# ---------------------------------------------------------------------------
# target_periods.json
# ---------------------------------------------------------------------------
PERIODS = [
    "2025-12", "2026-01", "2026-02",
    "2026-03", "2026-04", "2026-05",
]


def build_periods():
    out = []
    for ym in PERIODS:
        start, end = month_dates(ym)
        out.append({
            "period_id":    ym,
            "period_key":   ym,
            "period_type":  "monthly",
            "display_label": period_label(ym),
            "start_date":   str(start),
            "end_date":     str(end),
            "working_days": working_days(start, end),
            "is_current":   ym == "2026-05",
            "is_closed":    ym != "2026-05",
            "quarter":      period_quarter(ym),
            "fy":           "FY2026-27" if ym >= "2026-04" else "FY2025-26",
            "data_source":  DS,
        })
    return out


# ---------------------------------------------------------------------------
# store_targets.json  (all 6 periods × 14 stores)
# ---------------------------------------------------------------------------

def store_target_for_period(sc, ym):
    base = STORE_MAY_TARGETS.get(sc, 8_000_000)
    if ym == "2026-05":
        return base
    variation = HIST_VARIATION.get(ym, 0.90)
    jitter = random.uniform(0.95, 1.05)
    return fmt(base * variation * jitter)


def build_store_targets(stores):
    out = []
    for period in PERIODS:
        ach_rate_base = {
            "2025-12": 0.91, "2026-01": 0.86, "2026-02": 0.89,
            "2026-03": 0.95, "2026-04": 0.97,
        }
        for s in stores:
            sc = s["site_code"]
            target = store_target_for_period(sc, period)

            if period == "2026-05":
                rate = STORE_ACH_RATE.get(sc, 0.80)
                status = "in_progress"
            else:
                base_rate = ach_rate_base.get(period, 0.90)
                store_factor = (STORE_ACH_RATE.get(sc, 0.80) - 0.80) * 0.5
                rate = min(1.10, max(0.60, base_rate + store_factor + random.uniform(-0.03, 0.03)))
                status = "closed"

            achieved = ach_amount(target, rate)
            out.append({
                "id":             f"st-{sc}-{period}",
                "store_id":       s["id"],
                "site_code":      sc,
                "store_name":     s["store_name"],
                "city":           s["city"],
                "zone":           s["zone"],
                "manager_name":   s.get("manager_name", ""),
                "period_id":      period,
                "period_label":   period_label(period),
                "target_amount":  target,
                "achieved_amount":achieved,
                "shortfall_amount": shortfall(target, achieved),
                "achievement_percentage": pct(achieved, target),
                "status":         status,
                "data_source":    DS,
                "base_source":    BS,
                "created_at":     NOW_ISO,
                "updated_at":     NOW_ISO,
            })
    return out


# ---------------------------------------------------------------------------
# employee_targets.json  (floor staff only, all 6 periods)
# ---------------------------------------------------------------------------

def build_employee_targets(employees, cls_map, emp_store_map, store_map):
    out = []
    for emp in employees:
        code = emp["employee_code"]
        cls  = cls_map.get(code, {})
        role = cls.get("role", "product_expert")

        if role not in FLOOR_ROLES:
            continue

        sc = emp.get("site_code", "")
        store = store_map.get(sc, {})
        store_id = store.get("id", f"store-{sc}")

        base_monthly = ROLE_TARGET.get(role, 600_000)

        for period in PERIODS:
            if period == "2026-05":
                target = base_monthly
                store_rate = STORE_ACH_RATE.get(sc, 0.80)
                emp_rate = min(1.15, max(0.50, store_rate + random.uniform(-0.08, 0.08)))
                status = "in_progress"
            else:
                target = fmt(base_monthly * HIST_VARIATION.get(period, 0.90) * random.uniform(0.98, 1.02))
                store_base = {
                    "2025-12": 0.91, "2026-01": 0.86, "2026-02": 0.89,
                    "2026-03": 0.95, "2026-04": 0.97,
                }.get(period, 0.90)
                emp_rate = min(1.15, max(0.50, store_base + random.uniform(-0.10, 0.10)))
                status = "closed"

            achieved = ach_amount(target, emp_rate)
            qualifies = emp_rate >= INCENTIVE_MIN_ACH
            incentive_earned = fmt(achieved * INCENTIVE_RATE) if qualifies else 0

            out.append({
                "id":                f"et-{code}-{period}",
                "employee_number":   code,
                "employee_name":     emp["full_name"],
                "store_id":          store_id,
                "site_code":         sc,
                "store_name":        store.get("store_name", emp.get("store_name", "")),
                "department":        emp.get("department", ""),
                "job_title":         emp.get("job_title", ""),
                "role":              role,
                "period_id":         period,
                "period_label":      period_label(period),
                "target_amount":     target,
                "achieved_amount":   achieved,
                "shortfall_amount":  shortfall(target, achieved),
                "achievement_percentage": pct(achieved, target),
                "incentive_earned":  incentive_earned,
                "qualifies_for_incentive": qualifies,
                "status":            status,
                "data_source":       DS,
                "base_source":       BS,
            })
    return out


# ---------------------------------------------------------------------------
# monthly_targets.json  — store summary grouped by period
# ---------------------------------------------------------------------------

def build_monthly_targets(store_targets):
    by_period = defaultdict(list)
    for st in store_targets:
        by_period[st["period_id"]].append(st)

    out = []
    for period, rows in sorted(by_period.items()):
        total_target   = sum(r["target_amount"] for r in rows)
        total_achieved = sum(r["achieved_amount"] for r in rows)
        out.append({
            "period_id":              period,
            "period_label":           period_label(period),
            "total_store_target":     total_target,
            "total_achieved":         total_achieved,
            "shortfall":              shortfall(total_target, total_achieved),
            "achievement_percentage": pct(total_achieved, total_target),
            "store_count":            len(rows),
            "stores_above_90pct":     sum(1 for r in rows if r["achievement_percentage"] >= 90),
            "stores_below_70pct":     sum(1 for r in rows if r["achievement_percentage"] < 70),
            "top_store":              max(rows, key=lambda r: r["achievement_percentage"])["store_name"],
            "bottom_store":           min(rows, key=lambda r: r["achievement_percentage"])["store_name"],
            "status":                 "in_progress" if period == "2026-05" else "closed",
            "data_source":            DS,
            "base_source":            BS,
        })
    return out


# ---------------------------------------------------------------------------
# monthly_targets_may_2026.json  — detailed May 2026 data per store
# ---------------------------------------------------------------------------

def build_may_targets(store_targets, emp_targets):
    may_stores = [st for st in store_targets if st["period_id"] == "2026-05"]
    may_emps   = [et for et in emp_targets  if et["period_id"] == "2026-05"]

    emp_by_store = defaultdict(list)
    for et in may_emps:
        emp_by_store[et["site_code"]].append(et)

    out = []
    for st in may_stores:
        sc = st["site_code"]
        store_emps = emp_by_store.get(sc, [])
        out.append({
            **st,
            "as_of_date":       str(TODAY),
            "days_elapsed":     29,
            "days_remaining":   2,
            "floor_staff_count": len(store_emps),
            "staff_above_target": sum(1 for e in store_emps if e["achievement_percentage"] >= 100),
            "staff_at_risk":      sum(1 for e in store_emps if e["achievement_percentage"] < 70),
            "avg_staff_achievement": round(
                sum(e["achievement_percentage"] for e in store_emps) / len(store_emps), 1
            ) if store_emps else 0,
            "total_incentive_earned": sum(e["incentive_earned"] for e in store_emps),
        })
    return out


# ---------------------------------------------------------------------------
# daily_targets.json  — May 2026 daily breakdown per store
# ---------------------------------------------------------------------------

def build_daily_targets(stores):
    may_start = date(2026, 5, 1)
    may_end   = date(2026, 5, 31)

    # Compute weight sum for May
    d = may_start
    weights = {}
    while d <= may_end:
        weights[d] = DAY_WEIGHT[d.weekday()]
        d += timedelta(1)
    total_weight = sum(weights.values())

    out = []
    for s in stores:
        sc = s["site_code"]
        monthly_target   = STORE_MAY_TARGETS.get(sc, 8_000_000)
        store_ach_rate   = STORE_ACH_RATE.get(sc, 0.80)
        monthly_achieved = ach_amount(monthly_target, store_ach_rate)

        cumulative_target   = 0
        cumulative_achieved = 0

        d = may_start
        while d <= may_end:
            w            = weights[d]
            daily_target = fmt(monthly_target * w / total_weight)
            daily_ach    = fmt(monthly_achieved * w / total_weight) if d <= TODAY else None

            cumulative_target += daily_target
            if daily_ach is not None:
                cumulative_achieved += daily_ach

            out.append({
                "store_id":             s["id"],
                "site_code":            sc,
                "date":                 str(d),
                "day_name":             d.strftime("%A"),
                "period_id":            "2026-05",
                "daily_target":         daily_target,
                "daily_achieved":       daily_ach,
                "cumulative_target":    cumulative_target,
                "cumulative_achieved":  cumulative_achieved if d <= TODAY else None,
                "is_past":              d <= TODAY,
                "day_weight":           w,
                "data_source":          DS,
                "base_source":          BS,
            })
            d += timedelta(1)
    return out


# ---------------------------------------------------------------------------
# target_actions.json  — admin CRUD actions on targets
# ---------------------------------------------------------------------------

def build_target_actions(stores):
    actions = []
    admin_id = "admin-001"
    for i, s in enumerate(stores):
        sc = s["site_code"]
        # Set action for each store in May 2026
        actions.append({
            "action_id":     f"ta-{sc}-2026-05-set",
            "action_type":   "set_store_target",
            "performed_by":  admin_id,
            "store_id":      s["id"],
            "site_code":     sc,
            "period_id":     "2026-05",
            "old_value":     None,
            "new_value":     STORE_MAY_TARGETS.get(sc, 8_000_000),
            "reason":        "Monthly target set by admin",
            "timestamp":     "2026-04-30T18:00:00",
            "data_source":   DS,
        })
    # A couple of adjustments
    stores_list = list(STORE_MAY_TARGETS.keys())
    for sc in stores_list[:3]:
        store_obj = next((s for s in stores if s["site_code"] == sc), {})
        old_val = STORE_MAY_TARGETS[sc]
        new_val = fmt(old_val * 1.05)
        actions.append({
            "action_id":     f"ta-{sc}-2026-05-adj",
            "action_type":   "adjust_store_target",
            "performed_by":  admin_id,
            "store_id":      store_obj.get("id", f"store-{sc}"),
            "site_code":     sc,
            "period_id":     "2026-05",
            "old_value":     old_val,
            "new_value":     new_val,
            "reason":        "Q1 FY27 revised upward per RO direction",
            "timestamp":     "2026-05-02T09:30:00",
            "data_source":   DS,
        })
    return actions


# ---------------------------------------------------------------------------
# target_achievement_snapshots.json  — weekly snapshots in May 2026
# ---------------------------------------------------------------------------

def build_snapshots(stores):
    snapshot_dates = [
        date(2026, 5, 7),   # Week 1
        date(2026, 5, 14),  # Week 2
        date(2026, 5, 21),  # Week 3
        date(2026, 5, 28),  # Week 4
    ]
    may_start = date(2026, 5, 1)
    may_end   = date(2026, 5, 31)

    # Daily weights
    d = may_start
    weights = {}
    while d <= may_end:
        weights[d] = DAY_WEIGHT[d.weekday()]
        d += timedelta(1)
    total_weight = sum(weights.values())

    out = []
    for snap_date in snapshot_dates:
        elapsed_weight = sum(w for dt, w in weights.items() if dt <= snap_date)
        elapsed_frac   = elapsed_weight / total_weight
        for s in stores:
            sc = s["site_code"]
            target   = STORE_MAY_TARGETS.get(sc, 8_000_000)
            full_ach = ach_amount(target, STORE_ACH_RATE.get(sc, 0.80))
            snap_ach = fmt(full_ach * elapsed_frac)
            snap_tgt = fmt(target * elapsed_frac)
            out.append({
                "snapshot_date":          str(snap_date),
                "store_id":               s["id"],
                "site_code":              sc,
                "store_name":             s["store_name"],
                "period_id":              "2026-05",
                "elapsed_days":           (snap_date - may_start).days + 1,
                "target_to_date":         snap_tgt,
                "achieved_to_date":       snap_ach,
                "achievement_percentage": pct(snap_ach, snap_tgt),
                "projected_month_end":    fmt(full_ach),
                "data_source":            DS,
                "base_source":            BS,
            })
    return out


# ---------------------------------------------------------------------------
# incentive_rules.json
# ---------------------------------------------------------------------------

def build_incentive_rules():
    return [
        {
            "rule_id":             "inc-rule-standard",
            "rule_name":           "Standard Sales Incentive",
            "eligible_roles":      sorted(FLOOR_ROLES),
            "incentive_rate":      INCENTIVE_RATE,
            "min_achievement_pct": INCENTIVE_MIN_ACH * 100,
            "calculation_base":    "achieved_sales_amount",
            "payout_cycle":        "monthly",
            "payout_mode":         "bank_transfer",
            "effective_from":      "2025-04-01",
            "effective_to":        None,
            "approved_by":         "head_office",
            "data_source":         DS,
        },
        {
            "rule_id":             "inc-rule-dream",
            "rule_name":           "Dream Target Bonus Incentive",
            "eligible_roles":      sorted(FLOOR_ROLES),
            "incentive_rate":      DREAM_INC_RATE,
            "min_achievement_pct": DREAM_MULT * 100,
            "calculation_base":    "achieved_above_dream_target",
            "payout_cycle":        "monthly",
            "payout_mode":         "bank_transfer",
            "effective_from":      "2025-04-01",
            "effective_to":        None,
            "approved_by":         "head_office",
            "data_source":         DS,
        },
        {
            "rule_id":             "inc-rule-manager-bonus",
            "rule_name":           "Store Manager Performance Bonus",
            "eligible_roles":      ["store_manager", "department_manager"],
            "incentive_rate":      0.05,
            "min_achievement_pct": 90,
            "calculation_base":    "store_achieved_amount",
            "payout_cycle":        "quarterly",
            "payout_mode":         "bank_transfer",
            "effective_from":      "2025-04-01",
            "effective_to":        None,
            "approved_by":         "head_office",
            "data_source":         DS,
        },
    ]


# ---------------------------------------------------------------------------
# employee_incentives.json, incentive_earnings.json, incentive_payouts.json
# ---------------------------------------------------------------------------

def build_incentives(emp_targets):
    incentives  = []
    earnings    = []
    payouts     = []

    for et in emp_targets:
        if not et["qualifies_for_incentive"]:
            continue

        period    = et["period_id"]
        code      = et["employee_number"]
        earned    = et["incentive_earned"]
        is_may    = period == "2026-05"

        inc_status  = "pending"  if is_may else "approved"
        pay_status  = "pending"  if is_may else "paid"

        inc_id   = f"inc-{code}-{period}"
        earn_id  = f"earn-{code}-{period}"
        pay_id   = f"pay-{code}-{period}"

        incentives.append({
            "incentive_id":      inc_id,
            "employee_number":   code,
            "employee_name":     et["employee_name"],
            "store_id":          et["store_id"],
            "site_code":         et["site_code"],
            "period_id":         period,
            "rule_id":           "inc-rule-standard",
            "target_amount":     et["target_amount"],
            "achieved_amount":   et["achieved_amount"],
            "achievement_pct":   et["achievement_percentage"],
            "incentive_rate":    INCENTIVE_RATE,
            "earned_amount":     earned,
            "status":            inc_status,
            "data_source":       DS,
            "base_source":       BS,
        })

        earnings.append({
            "earning_id":        earn_id,
            "incentive_id":      inc_id,
            "employee_number":   code,
            "period_id":         period,
            "earned_amount":     earned,
            "calculation":       f"{et['achieved_amount']} x {int(INCENTIVE_RATE*100)}%",
            "approved_by":       None if is_may else "finance-admin",
            "approved_at":       None if is_may else f"{period}-30T18:00:00",
            "data_source":       DS,
        })

        if not is_may:
            pay_date = f"{period[:4]}-{int(period[5:7])+1:02d}-05" \
                       if int(period[5:7]) < 12 else f"{int(period[:4])+1}-01-05"
            payouts.append({
                "payout_id":       pay_id,
                "earning_id":      earn_id,
                "employee_number": code,
                "employee_name":   et["employee_name"],
                "period_id":       period,
                "payout_amount":   earned,
                "payout_date":     pay_date,
                "payout_mode":     "bank_transfer",
                "status":          "paid",
                "bank_ref":        f"NEFT{code}{period.replace('-','')}",
                "data_source":     DS,
            })

    return incentives, earnings, payouts


# ---------------------------------------------------------------------------
# dream_targets.json
# ---------------------------------------------------------------------------

def build_dream_targets(emp_targets):
    may_targets = [et for et in emp_targets if et["period_id"] == "2026-05"]
    out = []
    for et in may_targets:
        if et["role"] not in FLOOR_ROLES:
            continue
        dream = fmt(et["target_amount"] * DREAM_MULT)
        achieved = et["achieved_amount"]
        dream_bonus = fmt(max(0, achieved - et["target_amount"]) * DREAM_INC_RATE) \
                      if achieved >= dream else 0
        out.append({
            "dream_id":            f"dream-{et['employee_number']}-2026-05",
            "employee_number":     et["employee_number"],
            "employee_name":       et["employee_name"],
            "store_id":            et["store_id"],
            "site_code":           et["site_code"],
            "period_id":           "2026-05",
            "base_target":         et["target_amount"],
            "dream_target":        dream,
            "achieved_amount":     achieved,
            "dream_achieved":      achieved >= dream,
            "dream_bonus_earned":  dream_bonus,
            "data_source":         DS,
            "base_source":         BS,
        })
    return out


# ---------------------------------------------------------------------------
# incentive_audit_logs.json
# ---------------------------------------------------------------------------

def build_incentive_audit(incentives):
    logs = []
    for inc in incentives[:30]:  # sample 30 logs
        logs.append({
            "log_id":          f"ilog-{inc['incentive_id']}",
            "incentive_id":    inc["incentive_id"],
            "employee_number": inc["employee_number"],
            "action":          "incentive_calculated",
            "performed_by":    "system",
            "old_value":       None,
            "new_value":       inc["earned_amount"],
            "timestamp":       NOW_ISO,
            "data_source":     DS,
        })
    return logs


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print(" HomeTown Karmyogi - Target & Incentive Generator")
    print("=" * 60)

    employees = load("staff_users_import_clean.json")
    stores    = load("stores.json")
    cls_data  = load("employee_role_classifications.json")
    emp_store = load("employee_store_mapping.json")

    cls_map      = {c["employee_number"]: c for c in cls_data}
    store_map    = {s["site_code"]: s for s in stores}

    print(f"\nLoaded: {len(employees)} employees, {len(stores)} stores")
    print(f"Total May 2026 target: Rs {sum(STORE_MAY_TARGETS.values()):,.0f} "
          f"({sum(STORE_MAY_TARGETS.values())/1e7:.1f} Cr)")

    print("\n-- target_periods --")
    save("target_periods.json", build_periods())

    print("\n-- store_targets (6 periods x 14 stores) --")
    store_targets = build_store_targets(stores)
    save("store_targets.json", store_targets)

    print("\n-- employee_targets (floor staff only) --")
    emp_targets = build_employee_targets(employees, cls_map, emp_store, store_map)
    save("employee_targets.json", emp_targets)

    print("\n-- monthly_targets --")
    save("monthly_targets.json", build_monthly_targets(store_targets))

    print("\n-- monthly_targets_may_2026 --")
    save("monthly_targets_may_2026.json", build_may_targets(store_targets, emp_targets))

    print("\n-- daily_targets (May 2026 x 14 stores) --")
    save("daily_targets.json", build_daily_targets(stores))

    print("\n-- target_actions --")
    save("target_actions.json", build_target_actions(stores))

    print("\n-- target_achievement_snapshots --")
    save("target_achievement_snapshots.json", build_snapshots(stores))

    print("\n-- incentive_rules --")
    save("incentive_rules.json", build_incentive_rules())

    print("\n-- employee_incentives / earnings / payouts --")
    incentives, earnings, payouts = build_incentives(emp_targets)
    save("employee_incentives.json",  incentives)
    save("incentive_earnings.json",   earnings)
    save("incentive_payouts.json",    payouts)

    print("\n-- dream_targets --")
    save("dream_targets.json", build_dream_targets(emp_targets))

    print("\n-- incentive_audit_logs --")
    save("incentive_audit_logs.json", build_incentive_audit(incentives))

    # Summary
    may_st = [s for s in store_targets if s["period_id"] == "2026-05"]
    total_tgt = sum(s["target_amount"] for s in may_st)
    total_ach = sum(s["achieved_amount"] for s in may_st)
    may_emps  = [e for e in emp_targets if e["period_id"] == "2026-05"]

    print("\n" + "=" * 60)
    print(" Summary - May 2026")
    print(f"  Stores           : {len(may_st)}")
    print(f"  Total target     : Rs {total_tgt/1e7:.2f} Cr")
    print(f"  Total achieved   : Rs {total_ach/1e7:.2f} Cr  ({pct(total_ach,total_tgt)}%)")
    print(f"  Floor staff      : {len(set(e['employee_number'] for e in may_emps))}")
    print(f"  Incentive records: {len(incentives)}")
    print(f"  Payouts processed: {len(payouts)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
