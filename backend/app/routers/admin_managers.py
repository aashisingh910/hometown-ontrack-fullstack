from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin, get_current_manager
from app.schemas.manager import ManagerImportPayload
from app.services.manager_management_service import get_admin_manager_detail
from app.services.manager_service import get_my_manager_profile, import_managers

router = APIRouter(tags=["Managers"])


# ── Admin: bulk import (kept here, not in management router) ─────────────────

@router.post("/admin/managers/import")
def import_managers_endpoint(payload: ManagerImportPayload, _=Depends(get_current_admin)):
    return import_managers([m.model_dump() for m in payload.managers])


# ── Manager: own profile ──────────────────────────────────────────────────────

@router.get("/manager/profile/my")
def get_my_profile(manager: dict = Depends(get_current_manager)):
    return get_my_manager_profile(manager)
