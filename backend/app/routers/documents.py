from datetime import datetime
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_manager, get_current_staff
from app.core.json_store import append_item, find_item_by_id, read_json, write_json

router = APIRouter()

ALLOWED_FILE_TYPES = {"pdf", "jpg", "jpeg", "png"}
MAX_FILE_SIZE_MB = 5.0


class DocumentCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    document_type: str = Field(..., min_length=1)
    file_name: str = Field(..., min_length=1)
    file_url: Optional[str] = None
    file_type: Optional[str] = None
    file_size_mb: Optional[float] = Field(default=None, ge=0)
    remarks: Optional[str] = Field(default=None, max_length=500)
    expiry_date: Optional[str] = None


class DocumentReviewPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    status: Literal["approved", "rejected"]
    manager_remarks: Optional[str] = Field(default=None, max_length=1000)


_STATUS_ORDER = {"pending": 0, "resubmitted": 1, "rejected": 2, "approved": 3}


@router.post("/staff/documents")
async def upload_document(
    payload: DocumentCreatePayload,
    staff: dict[str, Any] = Depends(get_current_staff),
):
    if payload.file_type:
        ext = payload.file_type.lower().lstrip(".")
        if ext not in ALLOWED_FILE_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{payload.file_type}' not allowed. Use PDF, JPG, JPEG, or PNG.",
            )

    if payload.file_size_mb is not None and payload.file_size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds {MAX_FILE_SIZE_MB} MB limit.",
        )

    if payload.expiry_date:
        try:
            expiry = datetime.strptime(payload.expiry_date, "%Y-%m-%d")
            if expiry.date() < datetime.utcnow().date():
                raise HTTPException(status_code=400, detail="Expiry date cannot be in the past.")
        except ValueError as exc:
            if "cannot be in the past" in str(exc):
                raise
            raise HTTPException(status_code=400, detail="Invalid expiry_date format. Use YYYY-MM-DD.")

    now = datetime.utcnow().isoformat()
    doc = append_item(
        "documents.json",
        {
            "staff_id": staff.get("id"),
            "staff_name": staff.get("full_name"),
            "employee_code": staff.get("employee_code"),
            "store_code": staff.get("store_code"),
            "document_type": payload.document_type,
            "file_name": payload.file_name,
            "file_url": payload.file_url,
            "file_type": payload.file_type,
            "file_size_mb": payload.file_size_mb,
            "remarks": payload.remarks,
            "expiry_date": payload.expiry_date,
            "status": "pending",
            "manager_remarks": None,
            "reviewed_by": None,
            "reviewed_by_name": None,
            "reviewed_at": None,
            "created_at": now,
            "updated_at": now,
        },
        id_prefix="doc",
    )
    return doc


@router.get("/staff/documents/my")
def get_my_documents(staff: dict[str, Any] = Depends(get_current_staff)):
    docs = read_json("documents.json")
    my_docs = [d for d in docs if d.get("staff_id") == staff.get("id")]
    my_docs.sort(
        key=lambda d: (
            _STATUS_ORDER.get(d.get("status", "pending"), 9),
            d.get("created_at") or "",
        )
    )
    return my_docs


@router.get("/manager/document-approvals")
def get_document_approvals(manager: dict[str, Any] = Depends(get_current_manager)):
    docs = read_json("documents.json")
    store_code = manager.get("store_code")
    store_docs = [d for d in docs if d.get("store_code") == store_code]
    store_docs.sort(
        key=lambda d: (
            _STATUS_ORDER.get(d.get("status", "pending"), 9),
            d.get("created_at") or "",
        )
    )
    return store_docs


@router.post("/manager/documents/{document_id}/review")
def review_document(
    document_id: str,
    payload: DocumentReviewPayload,
    manager: dict[str, Any] = Depends(get_current_manager),
):
    doc = find_item_by_id("documents.json", document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.get("store_code") != manager.get("store_code"):
        raise HTTPException(status_code=403, detail="Document not in your store")
    if payload.status == "rejected" and not (payload.manager_remarks or "").strip():
        raise HTTPException(status_code=400, detail="manager_remarks is required when rejecting a document")

    docs = read_json("documents.json")
    for i, d in enumerate(docs):
        if d.get("id") == document_id:
            docs[i] = {
                **d,
                "status": payload.status,
                "manager_remarks": payload.manager_remarks.strip() if payload.manager_remarks else None,
                "reviewed_by": manager.get("id"),
                "reviewed_by_name": manager.get("full_name"),
                "reviewed_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat(),
            }
            write_json("documents.json", docs)
            return docs[i]

    raise HTTPException(status_code=404, detail="Document not found")
