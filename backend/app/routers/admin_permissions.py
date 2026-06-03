from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.current_user import get_current_admin
from app.services.permission_service import (
    list_roles,
    list_permissions,
    list_role_permissions,
    get_role_permissions,
    update_role_permissions,
    get_user_permissions,
    update_user_permissions,
    get_permissions_for_user,
)
from app.core.json_store import read_json

router = APIRouter(prefix="/admin/permissions", tags=["Admin Permissions"])


class RolePermissionsUpdate(BaseModel):
    permissions: list[str]


class UserPermissionsUpdate(BaseModel):
    granted: list[str] = []
    revoked: list[str] = []


@router.get("/roles")
async def get_roles(_admin=Depends(get_current_admin)):
    return list_roles()


@router.get("/list")
async def get_all_permissions(_admin=Depends(get_current_admin)):
    return list_permissions()


@router.get("/role-assignments")
async def get_role_permission_assignments(_admin=Depends(get_current_admin)):
    return list_role_permissions()


@router.get("/role/{role_key}")
async def get_role_permission_detail(role_key: str, _admin=Depends(get_current_admin)):
    entry = get_role_permissions(role_key)
    if not entry:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Role not found: {role_key}")
    return entry


@router.put("/role/{role_key}")
async def set_role_permissions(
    role_key: str,
    body: RolePermissionsUpdate,
    _admin=Depends(get_current_admin),
):
    return update_role_permissions(role_key, body.permissions)


@router.get("/user/{user_id}")
async def get_user_permission_detail(user_id: str, _admin=Depends(get_current_admin)):
    return get_user_permissions(user_id)


@router.put("/user/{user_id}")
async def set_user_permissions(
    user_id: str,
    body: UserPermissionsUpdate,
    _admin=Depends(get_current_admin),
):
    return update_user_permissions(user_id, body.granted, body.revoked)


@router.get("/user/{user_id}/effective")
async def get_user_effective_permissions(user_id: str, _admin=Depends(get_current_admin)):
    """Return the merged effective permission list for a specific user."""
    users = read_json("users.json")
    user = next((u for u in users if str(u.get("id")) == str(user_id)), None)
    if not user:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": user_id,
        "role": user.get("role"),
        "effective_permissions": get_permissions_for_user(user),
    }
