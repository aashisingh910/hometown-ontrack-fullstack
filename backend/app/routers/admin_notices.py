from __future__ import annotations

from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from app.core.current_user import get_current_admin
from app.core.json_store import append_item, delete_item, read_json, update_item
from app.core.responses import ApiResponse

router = APIRouter()

NoticeType = Literal[
    "General",
    "Policy Update",
    "Training Reminder",
    "Store Audit Notice",
    "Festive Campaign",
    "Price Update",
    "New Product Arrival",
    "Urgent Compliance Update",
    "HR Communication",
    "Target Announcement",
]

NoticePriority = Literal["low", "medium", "high", "urgent"]
NoticeStatus = Literal["draft", "published", "archived"]
NoticeAudience = Literal["All Staff", "Store Managers", "Sales Staff", "All Stores", "Specific Store"]


class NoticeCreatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = Field(..., min_length=3, max_length=200)
    body: str = Field(..., min_length=10)
    notice_type: NoticeType = "General"
    priority: NoticePriority = "medium"
    audience: NoticeAudience = "All Staff"
    store_codes: list[str] = Field(default_factory=list)
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    requires_acknowledgement: bool = False
    signatory_name: str = "Rajesh Sharma"
    signatory_designation: str = "Head — Learning & Development"
    notice_number: Optional[str] = None


class NoticeUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: Optional[str] = None
    body: Optional[str] = None
    notice_type: Optional[NoticeType] = None
    priority: Optional[NoticePriority] = None
    audience: Optional[NoticeAudience] = None
    store_codes: Optional[list[str]] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    requires_acknowledgement: Optional[bool] = None
    signatory_name: Optional[str] = None
    signatory_designation: Optional[str] = None


# ── List ───────────────────────────────────────────────────────────────────────

@router.get("/admin/notices", tags=["Admin Notices"])
def admin_list_notices(
    status: Optional[NoticeStatus] = Query(None),
    notice_type: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
):
    notices = read_json("announcements")
    if status:
        notices = [n for n in notices if n.get("status") == status]
    if notice_type:
        notices = [n for n in notices if n.get("notice_type") == notice_type or n.get("announcement_type") == notice_type]
    if priority:
        notices = [n for n in notices if n.get("priority") == priority]
    return ApiResponse.ok(notices)


# ── Create ─────────────────────────────────────────────────────────────────────

@router.post("/admin/notices", tags=["Admin Notices"])
def admin_create_notice(
    payload: NoticeCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    existing = read_json("announcements")
    year = __import__("datetime").date.today().year
    seq = len([n for n in existing if str(n.get("notice_number", "")).startswith(f"HT/NOTICE/{year}")]) + 1
    notice_number = payload.notice_number or f"HT/NOTICE/{year}/{seq:04d}"

    item = append_item(
        "announcements",
        {
            **payload.model_dump(),
            "notice_number": notice_number,
            "status": "draft",
            "created_by": admin.get("id"),
            "created_by_name": admin.get("full_name", "Admin"),
            "views": 0,
            "acknowledgements": 0,
        },
        id_prefix="notice",
    )
    return ApiResponse.ok(item)


# ── Get single ─────────────────────────────────────────────────────────────────

@router.get("/admin/notices/{notice_id}", tags=["Admin Notices"])
def admin_get_notice(
    notice_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    notices = read_json("announcements")
    notice = next((n for n in notices if str(n.get("id")) == notice_id), None)
    if not notice:
        raise HTTPException(status_code=404, detail="Notice not found")
    return ApiResponse.ok(notice)


# ── Update ─────────────────────────────────────────────────────────────────────

@router.put("/admin/notices/{notice_id}", tags=["Admin Notices"])
def admin_update_notice(
    notice_id: str,
    payload: NoticeUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    updated = update_item("announcements", notice_id, payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Notice not found")
    return ApiResponse.ok(updated)


# ── Publish ────────────────────────────────────────────────────────────────────

@router.post("/admin/notices/{notice_id}/publish", tags=["Admin Notices"])
def admin_publish_notice(
    notice_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    updated = update_item(
        "announcements",
        notice_id,
        {
            "status": "published",
            "published_at": __import__("datetime").datetime.utcnow().isoformat(),
            "published_by": admin.get("id"),
        },
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Notice not found")
    return ApiResponse.ok({"message": "Notice published", "notice": updated})


# ── Archive ────────────────────────────────────────────────────────────────────

@router.post("/admin/notices/{notice_id}/archive", tags=["Admin Notices"])
def admin_archive_notice(
    notice_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    updated = update_item("announcements", notice_id, {"status": "archived"})
    if not updated:
        raise HTTPException(status_code=404, detail="Notice not found")
    return ApiResponse.ok({"message": "Notice archived", "notice_id": notice_id})


# ── Delete ─────────────────────────────────────────────────────────────────────

@router.delete("/admin/notices/{notice_id}", tags=["Admin Notices"])
def admin_delete_notice(
    notice_id: str,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    deleted = delete_item("announcements", notice_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Notice not found")
    return ApiResponse.ok({"message": "Notice deleted", "notice_id": notice_id})


# ── Stats ──────────────────────────────────────────────────────────────────────

@router.get("/admin/notices/stats/summary", tags=["Admin Notices"])
def admin_notices_stats(admin: dict[str, Any] = Depends(get_current_admin)):
    notices = read_json("announcements")
    return ApiResponse.ok({
        "total": len(notices),
        "draft": len([n for n in notices if n.get("status") == "draft"]),
        "published": len([n for n in notices if n.get("status") == "published"]),
        "archived": len([n for n in notices if n.get("status") == "archived"]),
        "urgent": len([n for n in notices if n.get("priority") == "urgent"]),
        "high": len([n for n in notices if n.get("priority") == "high"]),
    })
