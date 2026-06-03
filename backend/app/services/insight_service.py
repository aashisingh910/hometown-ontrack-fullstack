from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.core.json_store import read_json


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _current_period() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


# ── Data loaders (all return [] on missing/empty) ─────────────────────────────

def _employees() -> list[dict]:
    return read_json("employee_profiles.json") or []


def _targets(period_key: Optional[str] = None) -> list[dict]:
    rows = read_json("daily_targets.json") or []
    if period_key:
        rows = [r for r in rows if str(r.get("target_date", "")).startswith(period_key)]
    return rows


def _course_results() -> list[dict]:
    return read_json("course_results.json") or []


def _assignment_submissions() -> list[dict]:
    return read_json("assignment_submissions.json") or []


def _checklist_assignments() -> list[dict]:
    try:
        return read_json("checklist_assignments.json") or []
    except Exception:
        return []


def _awards() -> list[dict]:
    try:
        return read_json("employee_awards.json") or []
    except Exception:
        return []


def _tasks() -> list[dict]:
    try:
        return read_json("manager_tasks.json") or []
    except Exception:
        return []


# ── Score helpers ─────────────────────────────────────────────────────────────

def _target_score(employee_code: str, period_key: str) -> float:
    """Return 0-100 based on average achievement ratio for the period."""
    rows = [
        r for r in _targets(period_key)
        if r.get("employee_code") == employee_code
        and not r.get("is_weekly_off")
        and not r.get("is_leave")
    ]
    if not rows:
        return 0.0
    total_target = sum(float(r.get("target_value_rupees") or 0) for r in rows)
    total_achieved = sum(float(r.get("achieved_value_rupees") or 0) for r in rows)
    if total_target == 0:
        return 0.0
    return min(100.0, round((total_achieved / total_target) * 100, 1))


def _course_score(employee_code: str) -> float:
    results = [r for r in _course_results() if r.get("employee_code") == employee_code]
    if not results:
        return 0.0
    passed = sum(1 for r in results if r.get("result") == "pass" or r.get("passed"))
    return min(100.0, round((passed / len(results)) * 100, 1))


def _assignment_score(employee_code: str) -> float:
    subs = [s for s in _assignment_submissions() if s.get("employee_code") == employee_code]
    if not subs:
        return 0.0
    approved = sum(1 for s in subs if s.get("status") in ("approved", "completed"))
    return min(100.0, round((approved / len(subs)) * 100, 1))


def _award_bonus(employee_code: str) -> float:
    """Up to 10 bonus points based on awards earned."""
    awards = [a for a in _awards() if a.get("employee_code") == employee_code and a.get("status") == "issued"]
    pts = sum(int(a.get("points") or 0) for a in awards)
    return min(10.0, round(pts / 50, 1))


def _health_score(employee_code: str, period_key: str) -> dict:
    t = _target_score(employee_code, period_key)
    c = _course_score(employee_code)
    a = _assignment_score(employee_code)
    bonus = _award_bonus(employee_code)

    # weights: targets 40%, courses 35%, assignments 25% + award bonus
    weighted = (t * 0.40) + (c * 0.35) + (a * 0.25) + bonus
    score = min(100.0, round(weighted, 1))

    level = "excellent" if score >= 80 else "good" if score >= 60 else "average" if score >= 40 else "needs_attention"
    return {
        "score": score,
        "level": level,
        "breakdown": {
            "target_score": t,
            "course_score": c,
            "assignment_score": a,
            "award_bonus": bonus,
        },
    }


# ── Staff insights ─────────────────────────────────────────────────────────────

def get_staff_insights(staff: dict, period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    employee_code = staff.get("employee_code", "")

    health = _health_score(employee_code, period)

    targets = [
        r for r in _targets(period)
        if r.get("employee_code") == employee_code and not r.get("is_weekly_off")
    ]
    total_target = sum(float(r.get("target_value_rupees") or 0) for r in targets)
    total_achieved = sum(float(r.get("achieved_value_rupees") or 0) for r in targets)
    target_days = len(targets)
    achieved_days = sum(1 for r in targets if float(r.get("achieved_value_rupees") or 0) > 0)

    courses = [r for r in _course_results() if r.get("employee_code") == employee_code]
    passed_courses = [r for r in courses if r.get("result") == "pass" or r.get("passed")]

    awards = [a for a in _awards() if a.get("employee_code") == employee_code and a.get("status") == "issued"]

    risks = []
    opportunities = []
    recommendations = []

    if health["score"] < 40:
        risks.append({"type": "low_performance", "message": "Overall performance is below average — immediate attention needed.", "severity": "high"})
    if total_target > 0 and (total_achieved / total_target) < 0.5 and len(targets) > 5:
        risks.append({"type": "target_gap", "message": f"Only {round((total_achieved/total_target)*100)}% of monthly target achieved so far.", "severity": "medium"})
    if not courses:
        opportunities.append({"type": "learning", "message": "No course progress found — enrolling in relevant courses can boost your score.", "impact": "medium"})
    if len(passed_courses) > 0 and len(passed_courses) < len(courses):
        opportunities.append({"type": "retry", "message": f"{len(courses) - len(passed_courses)} course(s) pending completion — retry to earn certificates.", "impact": "medium"})
    if not awards:
        opportunities.append({"type": "awards", "message": "No awards yet — consistent target achievement unlocks recognition badges.", "impact": "low"})

    if total_target > 0 and (total_achieved / total_target) < 0.7:
        recommendations.append("Focus on daily target achievement — aim for consistent daily progress rather than catch-up at month end.")
    if courses:
        recommendations.append("Complete pending course modules to improve your learning score.")
    recommendations.append("Engage regularly with assignments and checklist tasks to maintain high completion rates.")

    return {
        "period_key": period,
        "employee_code": employee_code,
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "health": health,
        "summary": {
            "total_target_rupees": total_target,
            "achieved_rupees": total_achieved,
            "target_days": target_days,
            "achieved_days": achieved_days,
            "courses_attempted": len(courses),
            "courses_passed": len(passed_courses),
            "awards_earned": len(awards),
        },
        "risks": risks,
        "opportunities": opportunities,
        "recommendations": recommendations,
        "generated_at": _now(),
    }


def get_staff_recommendations(staff: dict) -> dict:
    period = _current_period()
    employee_code = staff.get("employee_code", "")
    health = _health_score(employee_code, period)

    actions = []
    if health["breakdown"]["target_score"] < 50:
        actions.append({"priority": "high", "action": "Review your daily target plan with your manager.", "category": "targets"})
    if health["breakdown"]["course_score"] < 50:
        actions.append({"priority": "medium", "action": "Complete at least one pending course this week.", "category": "learning"})
    if health["breakdown"]["assignment_score"] < 50:
        actions.append({"priority": "medium", "action": "Submit overdue assignments to improve your score.", "category": "assignments"})
    if not actions:
        actions.append({"priority": "low", "action": "Keep up the great work! Aim for a new award this month.", "category": "general"})

    return {
        "employee_code": employee_code,
        "health_score": health["score"],
        "health_level": health["level"],
        "recommended_actions": actions,
        "generated_at": _now(),
    }


# ── Manager insights ───────────────────────────────────────────────────────────

def _store_health(store_code: str, period_key: str) -> dict:
    employees = [e for e in _employees() if e.get("store_code") == store_code and e.get("role_key") == "STAFF"]
    if not employees:
        return {"score": 0, "level": "no_data", "employee_count": 0}

    scores = []
    for emp in employees:
        h = _health_score(emp.get("employee_code", ""), period_key)
        scores.append(h["score"])

    avg = round(sum(scores) / len(scores), 1) if scores else 0.0
    level = "excellent" if avg >= 80 else "good" if avg >= 60 else "average" if avg >= 40 else "needs_attention"
    return {
        "score": avg,
        "level": level,
        "employee_count": len(employees),
        "top_score": max(scores) if scores else 0,
        "bottom_score": min(scores) if scores else 0,
    }


def get_manager_overview(manager: dict, period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    store_code = manager.get("store_code", "")

    employees = [e for e in _employees() if e.get("store_code") == store_code and e.get("role_key") == "STAFF"]
    store_health = _store_health(store_code, period)

    targets = [r for r in _targets(period) if r.get("store_code") == store_code and not r.get("is_weekly_off")]
    total_target = sum(float(r.get("target_value_rupees") or 0) for r in targets)
    total_achieved = sum(float(r.get("achieved_value_rupees") or 0) for r in targets)
    target_pct = round((total_achieved / total_target) * 100, 1) if total_target > 0 else 0.0

    awards = [a for a in _awards() if a.get("store_code") == store_code and a.get("status") == "issued"]

    # top/bottom performers
    perf = []
    for emp in employees:
        h = _health_score(emp.get("employee_code", ""), period)
        perf.append({"employee_code": emp.get("employee_code"), "name": emp.get("full_name"), "score": h["score"], "level": h["level"]})
    perf.sort(key=lambda x: x["score"], reverse=True)

    risks = []
    at_risk = [p for p in perf if p["score"] < 40]
    if at_risk:
        risks.append({"type": "low_performers", "count": len(at_risk), "message": f"{len(at_risk)} staff member(s) need immediate coaching support.", "severity": "high"})
    if target_pct < 50 and targets:
        risks.append({"type": "store_target_gap", "message": f"Store target achievement is only {target_pct}% this period.", "severity": "medium"})

    return {
        "period_key": period,
        "store_code": store_code,
        "store_health": store_health,
        "team_summary": {
            "total_staff": len(employees),
            "at_risk_count": len(at_risk),
            "excellent_count": sum(1 for p in perf if p["level"] == "excellent"),
            "total_target_rupees": total_target,
            "achieved_rupees": total_achieved,
            "target_pct": target_pct,
            "awards_this_period": len(awards),
        },
        "top_performers": perf[:3],
        "needs_attention": perf[-3:] if len(perf) >= 3 else perf,
        "risks": risks,
        "generated_at": _now(),
    }


def get_manager_staff_insight(manager: dict, employee_code: str, period_key: Optional[str] = None) -> dict:
    emp = next((e for e in _employees() if e.get("employee_code") == employee_code and e.get("store_code") == manager.get("store_code")), None)
    if not emp:
        raise ValueError("Employee not found in your store")
    return get_staff_insights(emp, period_key)


def get_manager_risks(manager: dict, period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    store_code = manager.get("store_code", "")
    employees = [e for e in _employees() if e.get("store_code") == store_code and e.get("role_key") == "STAFF"]

    risks = []
    for emp in employees:
        h = _health_score(emp.get("employee_code", ""), period)
        if h["score"] < 40:
            risks.append({
                "employee_code": emp.get("employee_code"),
                "name": emp.get("full_name"),
                "health_score": h["score"],
                "health_level": h["level"],
                "risk_type": "low_performance",
                "severity": "high" if h["score"] < 20 else "medium",
            })

    risks.sort(key=lambda r: r["health_score"])
    return {"store_code": store_code, "period_key": period, "risk_count": len(risks), "risks": risks}


# ── Admin insights ─────────────────────────────────────────────────────────────

def get_admin_overview(period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    employees = _employees()
    staff = [e for e in employees if e.get("role_key") == "STAFF"]

    targets = _targets(period)
    total_target = sum(float(r.get("target_value_rupees") or 0) for r in targets if not r.get("is_weekly_off"))
    total_achieved = sum(float(r.get("achieved_value_rupees") or 0) for r in targets if not r.get("is_weekly_off"))
    target_pct = round((total_achieved / total_target) * 100, 1) if total_target > 0 else 0.0

    # store-level summary
    store_codes = list({r.get("store_code") for r in targets if r.get("store_code")})
    store_summaries = []
    for sc in store_codes[:10]:
        sc_targets = [r for r in targets if r.get("store_code") == sc and not r.get("is_weekly_off")]
        sc_t = sum(float(r.get("target_value_rupees") or 0) for r in sc_targets)
        sc_a = sum(float(r.get("achieved_value_rupees") or 0) for r in sc_targets)
        store_summaries.append({
            "store_code": sc,
            "store_name": sc_targets[0].get("store_name") if sc_targets else sc,
            "target_rupees": sc_t,
            "achieved_rupees": sc_a,
            "achievement_pct": round((sc_a / sc_t) * 100, 1) if sc_t > 0 else 0.0,
        })
    store_summaries.sort(key=lambda s: s["achievement_pct"], reverse=True)

    awards = _awards()
    courses = _course_results()

    return {
        "period_key": period,
        "total_staff": len(staff),
        "total_stores": len(store_codes),
        "target_summary": {
            "total_target_rupees": total_target,
            "achieved_rupees": total_achieved,
            "achievement_pct": target_pct,
        },
        "learning_summary": {
            "total_attempts": len(courses),
            "passed": sum(1 for c in courses if c.get("result") == "pass" or c.get("passed")),
        },
        "awards_issued": len([a for a in awards if a.get("status") == "issued"]),
        "top_stores": store_summaries[:5],
        "bottom_stores": store_summaries[-5:] if len(store_summaries) >= 5 else store_summaries,
        "generated_at": _now(),
    }


def get_admin_store_insight(store_code: str, period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    employees = [e for e in _employees() if e.get("store_code") == store_code]
    staff = [e for e in employees if e.get("role_key") == "STAFF"]
    store_health = _store_health(store_code, period)

    targets = [r for r in _targets(period) if r.get("store_code") == store_code and not r.get("is_weekly_off")]
    total_target = sum(float(r.get("target_value_rupees") or 0) for r in targets)
    total_achieved = sum(float(r.get("achieved_value_rupees") or 0) for r in targets)

    awards = [a for a in _awards() if a.get("store_code") == store_code]

    perf = []
    for emp in staff:
        h = _health_score(emp.get("employee_code", ""), period)
        perf.append({"employee_code": emp.get("employee_code"), "name": emp.get("full_name"), "score": h["score"]})
    perf.sort(key=lambda x: x["score"], reverse=True)

    return {
        "store_code": store_code,
        "period_key": period,
        "store_health": store_health,
        "staff_count": len(staff),
        "target_summary": {
            "total_target_rupees": total_target,
            "achieved_rupees": total_achieved,
            "achievement_pct": round((total_achieved / total_target) * 100, 1) if total_target > 0 else 0.0,
        },
        "awards_count": len(awards),
        "top_performers": perf[:5],
        "bottom_performers": perf[-5:] if len(perf) >= 5 else [],
        "generated_at": _now(),
    }


def get_admin_risks(period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    staff = [e for e in _employees() if e.get("role_key") == "STAFF"]

    risks = []
    for emp in staff:
        h = _health_score(emp.get("employee_code", ""), period)
        if h["score"] < 30:
            risks.append({
                "employee_code": emp.get("employee_code"),
                "name": emp.get("full_name"),
                "store_code": emp.get("store_code"),
                "store_name": emp.get("store_name"),
                "health_score": h["score"],
                "severity": "critical" if h["score"] < 15 else "high",
            })

    risks.sort(key=lambda r: r["health_score"])
    return {"period_key": period, "total_at_risk": len(risks), "risks": risks[:50]}


def get_admin_opportunities(period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    staff = [e for e in _employees() if e.get("role_key") == "STAFF"]

    opportunities = []
    for emp in staff:
        h = _health_score(emp.get("employee_code", ""), period)
        if 60 <= h["score"] < 80:
            opportunities.append({
                "employee_code": emp.get("employee_code"),
                "name": emp.get("full_name"),
                "store_code": emp.get("store_code"),
                "health_score": h["score"],
                "opportunity": "Close to excellence — targeted coaching can push to 80+.",
            })

    opportunities.sort(key=lambda o: o["health_score"], reverse=True)
    return {"period_key": period, "count": len(opportunities), "opportunities": opportunities[:30]}


def get_admin_module_health(period_key: Optional[str] = None) -> dict:
    period = period_key or _current_period()

    targets = _targets(period)
    t_assigned = len(targets)
    t_achieved = sum(1 for r in targets if float(r.get("achieved_value_rupees") or 0) > 0)

    courses = _course_results()
    c_passed = sum(1 for c in courses if c.get("result") == "pass" or c.get("passed"))

    subs = _assignment_submissions()
    s_approved = sum(1 for s in subs if s.get("status") in ("approved", "completed"))

    awards = _awards()
    a_issued = sum(1 for a in awards if a.get("status") == "issued")

    return {
        "period_key": period,
        "modules": {
            "targets": {
                "assigned": t_assigned,
                "achieved": t_achieved,
                "health_pct": round((t_achieved / t_assigned) * 100, 1) if t_assigned else 0,
            },
            "learning": {
                "attempts": len(courses),
                "passed": c_passed,
                "health_pct": round((c_passed / len(courses)) * 100, 1) if courses else 0,
            },
            "assignments": {
                "submitted": len(subs),
                "approved": s_approved,
                "health_pct": round((s_approved / len(subs)) * 100, 1) if subs else 0,
            },
            "awards": {
                "issued": a_issued,
            },
        },
        "generated_at": _now(),
    }


def get_admin_leaderboard(period_key: Optional[str] = None, store_code: Optional[str] = None) -> dict:
    period = period_key or _current_period()
    employees = [e for e in _employees() if e.get("role_key") == "STAFF"]
    if store_code:
        employees = [e for e in employees if e.get("store_code") == store_code]

    ranked = []
    for emp in employees:
        h = _health_score(emp.get("employee_code", ""), period)
        ranked.append({
            "employee_code": emp.get("employee_code"),
            "name": emp.get("full_name"),
            "store_code": emp.get("store_code"),
            "store_name": emp.get("store_name"),
            "health_score": h["score"],
            "level": h["level"],
        })

    ranked.sort(key=lambda r: r["health_score"], reverse=True)
    for i, r in enumerate(ranked):
        r["rank"] = i + 1

    return {"period_key": period, "total": len(ranked), "leaderboard": ranked[:50]}
