from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.core.json_store import append_item, read_json, write_json


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_certificates() -> list[dict]:
    return read_json("certificates.json")


def _save_certificates(data: list[dict]) -> None:
    write_json("certificates.json", data)


def _read_templates() -> list[dict]:
    return read_json("certificate_templates.json")


def _log_audit(action: str, actor: str, certificate_id: str, details: dict) -> None:
    try:
        append_item("certificate_audit_logs.json", {
            "action": action,
            "actor": actor,
            "certificate_id": certificate_id,
            "details": details,
            "created_at": now_iso(),
        }, id_prefix="caud")
    except Exception:
        pass


def _grade_label(percentage: float) -> str:
    if percentage >= 90:
        return "Distinction"
    if percentage >= 75:
        return "Merit"
    if percentage >= 60:
        return "Credit"
    return "Pass"


def issue_certificate(payload: dict, issued_by: Optional[str] = None, issued_by_name: Optional[str] = None) -> dict:
    """Idempotent: returns existing certificate if one already exists for same staff + course."""
    certificates = _read_certificates()
    cert_id = f"cert-{payload['employee_code']}-{payload['course_id']}"

    existing = next((c for c in certificates if c.get("id") == cert_id and c.get("status") != "revoked"), None)
    if existing:
        return existing

    certificate_number = f"CERT-{payload['employee_code']}-{payload['course_id']}-{now_iso()[:10]}".upper()
    pct = float(payload.get("percentage") or 0)

    cert: dict = {
        "id": cert_id,
        "certificate_number": certificate_number,
        "course_id": payload["course_id"],
        "course_title": payload["course_title"],
        "staff_id": payload["staff_id"],
        "employee_code": payload["employee_code"],
        "staff_name": payload["staff_name"],
        "store_code": payload.get("store_code"),
        "store_name": payload.get("store_name"),
        "percentage": pct,
        "grade": payload.get("grade") or _grade_label(pct),
        "template_key": payload.get("template_key", "premium_gold"),
        "issuer_name": issued_by_name or payload.get("issued_by_name") or "HomeTown OnTrack",
        "issued_by": issued_by or payload.get("issued_by"),
        "qr_verification_code": f"VERIFY-{certificate_number}",
        "issued_date": now_iso()[:10],
        "issued_at": now_iso(),
        "notes": payload.get("notes"),
        "status": "issued",
        "revoked_at": None,
        "revoke_reason": None,
        "created_at": now_iso(),
    }

    # upsert
    idx = next((i for i, c in enumerate(certificates) if c.get("id") == cert_id), None)
    if idx is None:
        certificates.append(cert)
    else:
        certificates[idx] = cert
    _save_certificates(certificates)

    _log_audit("issue", issued_by or "system", cert_id, {"course_title": cert["course_title"], "staff_name": cert["staff_name"]})
    return cert


def get_staff_certificates(staff: dict) -> dict:
    certificates = _read_certificates()
    staff_id = staff.get("id")
    employee_code = staff.get("employee_code")
    mine = [
        c for c in certificates
        if (c.get("staff_id") == staff_id or c.get("employee_code") == employee_code)
        and c.get("status") != "revoked"
    ]
    mine.sort(key=lambda c: c.get("issued_at", ""), reverse=True)
    return {"certificates": mine, "count": len(mine)}


def get_manager_team_certificates(manager: dict, period_key: Optional[str] = None) -> dict:
    certificates = _read_certificates()
    store_code = manager.get("store_code")
    team = [c for c in certificates if c.get("store_code") == store_code and c.get("status") != "revoked"]
    if period_key:
        team = [c for c in team if (c.get("issued_date") or "").startswith(period_key)]
    team.sort(key=lambda c: c.get("issued_at", ""), reverse=True)
    return {"certificates": team, "count": len(team), "store_code": store_code}


def get_manager_employee_certificates(manager: dict, employee_code: str) -> dict:
    certificates = _read_certificates()
    store_code = manager.get("store_code")
    emp = [
        c for c in certificates
        if c.get("employee_code") == employee_code
        and c.get("store_code") == store_code
        and c.get("status") != "revoked"
    ]
    emp.sort(key=lambda c: c.get("issued_at", ""), reverse=True)
    return {"certificates": emp, "count": len(emp), "employee_code": employee_code}


def list_admin_certificates(
    period_key: Optional[str] = None,
    store_code: Optional[str] = None,
    status: Optional[str] = None,
) -> dict:
    certificates = _read_certificates()
    if period_key:
        certificates = [c for c in certificates if (c.get("issued_date") or "").startswith(period_key)]
    if store_code:
        certificates = [c for c in certificates if c.get("store_code") == store_code]
    if status:
        certificates = [c for c in certificates if c.get("status") == status]
    certificates.sort(key=lambda c: c.get("issued_at", ""), reverse=True)
    return {"certificates": certificates, "count": len(certificates)}


def revoke_certificate(certificate_id: str, reason: str, admin: dict) -> dict:
    certificates = _read_certificates()
    idx = next((i for i, c in enumerate(certificates) if c.get("id") == certificate_id), None)
    if idx is None:
        raise ValueError("Certificate not found")
    certificates[idx]["status"] = "revoked"
    certificates[idx]["revoked_at"] = now_iso()
    certificates[idx]["revoke_reason"] = reason
    _save_certificates(certificates)
    _log_audit("revoke", admin.get("id", "admin"), certificate_id, {"reason": reason})
    return certificates[idx]


def verify_certificate_by_number(certificate_number: str) -> dict:
    certificates = _read_certificates()
    cert = next(
        (c for c in certificates if c.get("certificate_number") == certificate_number or c.get("qr_verification_code") == certificate_number),
        None,
    )
    if not cert:
        return {"valid": False, "certificate": None}
    if cert.get("status") == "revoked":
        return {"valid": False, "revoked": True, "certificate": cert}
    return {"valid": True, "certificate": cert}


def get_certificate_by_id(certificate_id: str) -> Optional[dict]:
    certificates = _read_certificates()
    return next((c for c in certificates if c.get("id") == certificate_id), None)


def get_certificate_summary(period_key: Optional[str] = None) -> dict:
    certificates = _read_certificates()
    if period_key:
        filtered = [c for c in certificates if (c.get("issued_date") or "").startswith(period_key)]
    else:
        filtered = certificates

    issued = [c for c in filtered if c.get("status") == "issued"]
    revoked = [c for c in filtered if c.get("status") == "revoked"]

    by_course: dict[str, int] = {}
    by_store: dict[str, int] = {}
    for c in issued:
        title = c.get("course_title", "Unknown")
        by_course[title] = by_course.get(title, 0) + 1
        sc = c.get("store_code", "Unknown")
        by_store[sc] = by_store.get(sc, 0) + 1

    top_courses = sorted(by_course.items(), key=lambda x: x[1], reverse=True)[:5]
    top_stores = sorted(by_store.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "total_issued": len(issued),
        "total_revoked": len(revoked),
        "total": len(filtered),
        "period_key": period_key,
        "top_courses": [{"course_title": k, "count": v} for k, v in top_courses],
        "top_stores": [{"store_code": k, "count": v} for k, v in top_stores],
    }


def seed_certificate_templates() -> list[dict]:
    return _read_templates()
