import mimetypes
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user, require_roles
from ...core.exceptions import NotFoundException, BadRequestException
from ...core.storage import save_upload, delete_file
from ...core.config import settings
from ...core.notifications import send_notification, get_store_manager_id
from .models import Document
from .schemas import DocumentOut

router = APIRouter(tags=["documents"])

ALLOWED_TYPES = {
    "application/pdf", "image/jpeg", "image/png", "image/jpg",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
MAX_SIZE_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    related_entity_type: str | None = Form(None),
    related_entity_id: str | None = Form(None),
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    content_type = file.content_type or ""
    if content_type not in ALLOWED_TYPES:
        raise BadRequestException(f"File type '{content_type}' not allowed. Use PDF, JPG, PNG, DOC, or DOCX.")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_BYTES:
        raise BadRequestException(f"File size exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")

    ext = (file.filename or "file").rsplit(".", 1)[-1].upper()
    file_path, file_url = save_upload(file_bytes, file.filename or "upload", "documents")

    doc = Document(
        user_id=current_user.id,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        file_name=file.filename or "upload",
        file_type=ext,
        file_size=len(file_bytes),
        file_path=file_path,
        file_url=file_url,
        upload_status="uploaded",
        approval_status="pending",
        form_status="SUBMITTED",
    )
    db.add(doc)
    db.flush()

    mgr_id = get_store_manager_id(current_user.store_id, db)
    if mgr_id:
        send_notification(
            db, mgr_id,
            title=f"New document uploaded by {current_user.full_name}",
            message=f"{current_user.full_name} uploaded \"{doc.file_name}\" for review.",
            notification_type="document",
            deep_link="manager/approvals",
        )

    db.commit()
    db.refresh(doc)
    return ApiResponse.ok(DocumentOut.from_model(doc), "Document uploaded")


@router.get("/documents/my")
def my_documents(current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    docs = db.query(Document).filter(Document.user_id == current_user.id).order_by(Document.created_at.desc()).all()
    return ApiResponse.ok([DocumentOut.from_model(d) for d in docs])


@router.get("/documents/{document_id}")
def get_document(document_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise NotFoundException("Document")
    return ApiResponse.ok(DocumentOut.from_model(doc))


@router.get("/documents/{document_id}/download")
def download_document(document_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise NotFoundException("Document")
    return FileResponse(doc.file_path, filename=doc.file_name)


@router.post("/documents/{document_id}/approve")
def approve_document(
    document_id: str,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
    _=Depends(require_roles("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN")),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise NotFoundException("Document")
    doc.approval_status = "approved"
    doc.approved_by_id = current_user.id
    doc.approved_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse.ok(DocumentOut.from_model(doc), "Document approved")


@router.post("/documents/{document_id}/reject")
def reject_document(
    document_id: str,
    reason: str = Form(""),
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
    _=Depends(require_roles("STORE_MANAGER", "REGIONAL_MANAGER", "HEAD_OFFICE_ADMIN", "SUPER_ADMIN")),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise NotFoundException("Document")
    doc.approval_status = "rejected"
    doc.rejection_reason = reason
    db.commit()
    return ApiResponse.ok(DocumentOut.from_model(doc), "Document rejected")


@router.delete("/documents/{document_id}")
def delete_document(document_id: str, current_user=Depends(get_current_active_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
    if not doc:
        raise NotFoundException("Document")
    delete_file(doc.file_path)
    db.delete(doc)
    db.commit()
    return ApiResponse.ok(None, "Document deleted")
