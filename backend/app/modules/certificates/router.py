import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user
from ...core.exceptions import NotFoundException, BadRequestException
from ..courses.models import CourseProgress
from .models import Certificate
from .schemas import CertificateOut, GenerateCertificateRequest, VerifyCertificateOut
from .pdf_generator import generate_certificate_pdf

router = APIRouter(tags=["certificates"])


def _to_out(cert: Certificate) -> CertificateOut:
    return CertificateOut.model_validate(cert)


@router.get("/certificates/my")
def my_certificates(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    certs = db.query(Certificate).filter(Certificate.user_id == current_user.id, Certificate.status == "active").order_by(Certificate.issued_at.desc()).all()
    return ApiResponse.ok([_to_out(c) for c in certs])


@router.get("/certificates/{certificate_id}")
def get_certificate(certificate_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.id == certificate_id, Certificate.user_id == current_user.id).first()
    if not cert:
        raise NotFoundException("Certificate")
    return ApiResponse.ok(_to_out(cert))


@router.post("/certificates/generate")
def generate_certificate(
    body: GenerateCertificateRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    from ..courses.models import Course
    course = db.query(Course).filter(Course.id == body.course_id).first()
    if not course:
        raise NotFoundException("Course")
    if not course.certificate_enabled:
        raise BadRequestException("This course does not issue certificates")

    progress = db.query(CourseProgress).filter(
        CourseProgress.user_id == current_user.id,
        CourseProgress.course_id == body.course_id,
        CourseProgress.status == "completed",
    ).first()
    if not progress:
        raise BadRequestException("Course not yet completed")

    existing = db.query(Certificate).filter(
        Certificate.user_id == current_user.id,
        Certificate.course_id == body.course_id,
        Certificate.status == "active",
    ).first()
    if existing:
        return ApiResponse.ok(_to_out(existing), "Certificate already exists")

    from ..stores.models import Store
    store = db.query(Store).filter(Store.id == current_user.store_id).first()
    store_name = store.store_name if store else "HomeTown"

    code = f"HT-{current_user.employee_code}-{uuid.uuid4().hex[:8].upper()}"
    issued_at = datetime.now(timezone.utc)

    try:
        file_path, cert_url = generate_certificate_pdf(
            employee_name=current_user.full_name,
            employee_id=current_user.employee_code,
            store_name=store_name,
            course_title=course.title,
            score=body.score,
            certificate_code=code,
            issued_at=issued_at,
        )
    except Exception as e:
        file_path, cert_url = None, None

    cert = Certificate(
        certificate_code=code,
        user_id=current_user.id,
        course_id=body.course_id,
        course_title=course.title,
        employee_name=current_user.full_name,
        employee_id=current_user.employee_code,
        store_name=store_name,
        score=body.score,
        certificate_file_path=file_path,
        certificate_url=cert_url,
        verification_url=f"{__import__('app.core.config', fromlist=['settings']).settings.BASE_URL}/api/v1/certificates/verify/{code}",
        issued_at=issued_at,
    )
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return ApiResponse.ok(_to_out(cert), "Certificate generated")


@router.get("/certificates/{certificate_id}/download")
def download_certificate(certificate_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.id == certificate_id, Certificate.user_id == current_user.id).first()
    if not cert:
        raise NotFoundException("Certificate")
    if not cert.certificate_file_path:
        raise BadRequestException("Certificate file not yet generated")
    return FileResponse(cert.certificate_file_path, media_type="application/pdf", filename=f"{cert.certificate_code}.pdf")


@router.get("/certificates/verify/{certificate_code}")
def verify_certificate(certificate_code: str, db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.certificate_code == certificate_code, Certificate.status == "active").first()
    if not cert:
        return ApiResponse.ok(VerifyCertificateOut(valid=False), "Certificate not found")
    return ApiResponse.ok(VerifyCertificateOut(valid=True, certificate=_to_out(cert)), "Certificate is valid")
