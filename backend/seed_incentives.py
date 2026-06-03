import json
import os

STORAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "storage")
staff_raw = json.load(open(os.path.join(STORAGE, "monthly_targets_may_2026.json")))


def calc_incentive(pct, achieved):
    base_inc = 1500 if pct >= 60 else 0
    if pct >= 120:
        perf = 8000
    elif pct >= 100:
        perf = 5000
    elif pct >= 80:
        perf = 2500
    else:
        perf = 0
    extra = 1000 if achieved >= 500000 else 0
    total = base_inc + perf + extra
    weekly = round(total * 0.25)
    last_month = round(total * 0.86)
    if total > 12000:
        tier = "Platinum"
    elif total > 8000:
        tier = "Gold"
    elif total > 5000:
        tier = "Silver"
    else:
        tier = "Bronze"
    status = "Approved" if total > 6000 else "Pending"
    return base_inc, perf, extra, total, weekly, last_month, tier, status


records = []
for i, s in enumerate(staff_raw):
    pct = 40 + ((i * 11) % 95)
    target = int(s.get("monthly_target_rupees") or 700000)
    achieved = round(target * pct / 100)
    base_inc, perf, extra, total, weekly, last_month, tier, status = calc_incentive(pct, achieved)

    records.append({
        "id": "incentive-{}-2026-05".format(s["employee_code"]),
        "period_key": "2026-05",
        "staff_id": s["staff_id"],
        "employee_code": s["employee_code"],
        "staff_name": s["staff_name"],
        "store_code": s["store_code"],
        "store_name": s["store_name"],
        "manager_id": s["manager_id"],
        "manager_name": s["manager_name"],
        "department": s["department"],
        "target_amount": target,
        "achieved_amount": achieved,
        "achievement_percentage": pct,
        "base_incentive": base_inc,
        "performance_bonus": perf,
        "special_bonus": extra,
        "deduction": 0,
        "total_incentive": total,
        "weekly_incentive": weekly,
        "last_month_incentive": last_month,
        "tier": tier,
        "approval_status": status,
        "payout_status": "pending" if status == "Pending" else "approved",
        "created_at": "2026-05-26T10:00:00",
        "updated_at": "2026-05-26T10:00:00",
    })

counts = {"Platinum": 0, "Gold": 0, "Silver": 0, "Bronze": 0}
for r in records:
    counts[r["tier"]] += 1
print("Records: {} | Tiers: {}".format(len(records), counts))

json.dump(records, open(os.path.join(STORAGE, "employee_incentives.json"), "w"), indent=2)
print("Done.")
