from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin, get_current_manager, get_current_staff
from app.core.permissions import require_permission
from app.core.responses import ApiResponse
from app.schemas.certificate import CertificateIssuePayload, CertificateRevokePayload
from app.services import certificate_service

router = APIRouter()


# ── Admin ─────────────────────────────────────────────────────────────────────
# NOTE: /summary and /verify/{certificate_number} MUST come before /{certificate_id}

@router.get("/admin/certificates/summary", tags=["Certificates"])
def admin_certificate_summary(
    period_key: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("certificates:read")),
):
    return ApiResponse.ok(certificate_service.get_certificate_summary(period_key))


@router.get("/admin/certificates/verify/{certificate_number}", tags=["Certificates"])
def admin_verify_certificate(
    certificate_number: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(certificate_service.verify_certificate_by_number(certificate_number))


@router.get("/admin/certificates/templates", tags=["Certificates"])
def admin_list_templates(
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("certificates:read")),
):
    return ApiResponse.ok(certificate_service.seed_certificate_templates())


@router.get("/admin/certificates", tags=["Certificates"])
def admin_list_certificates(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("certificates:read")),
):
    return ApiResponse.ok(certificate_service.list_admin_certificates(period_key, store_code, status))


@router.post("/admin/certificates/issue", tags=["Certificates"])
def admin_issue_certificate(
    payload: CertificateIssuePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("certificates:create")),
):
    data = payload.model_dump()
    return ApiResponse.ok(
        certificate_service.issue_certificate(data, issued_by=admin.get("id"), issued_by_name=admin.get("full_name")),
        "Certificate issued",
    )


@router.post("/admin/certificates/{certificate_id}/revoke", tags=["Certificates"])
def admin_revoke_certificate(
    certificate_id: str,
    payload: CertificateRevokePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("certificates:update")),
):
    return ApiResponse.ok(
        certificate_service.revoke_certificate(certificate_id, payload.reason, admin),
        "Certificate revoked",
    )


@router.get("/admin/certificates/{certificate_id}", tags=["Certificates"])
def admin_get_certificate(
    certificate_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
    _=Depends(require_permission("certificates:read")),
):
    cert = certificate_service.get_certificate_by_id(certificate_id)
    if not cert:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Certificate not found")
    return ApiResponse.ok(cert)


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/certificates/team", tags=["Certificates"])
def manager_team_certificates(
    period_key: Optional[str] = Query(None),
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("certificates:read")),
):
    return ApiResponse.ok(certificate_service.get_manager_team_certificates(manager, period_key))


@router.get("/manager/certificates/employee/{employee_code}", tags=["Certificates"])
def manager_employee_certificates(
    employee_code: str,
    manager: dict[str, Any] = Depends(get_current_manager),
    _=Depends(require_permission("certificates:read")),
):
    return ApiResponse.ok(certificate_service.get_manager_employee_certificates(manager, employee_code))


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/certificates/my", tags=["Certificates"])
def staff_my_certificates(
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(certificate_service.get_staff_certificates(staff))


@router.get("/staff/certificates/verify/{certificate_number}", tags=["Certificates"])
def staff_verify_certificate(
    certificate_number: str,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    return ApiResponse.ok(certificate_service.verify_certificate_by_number(certificate_number))
