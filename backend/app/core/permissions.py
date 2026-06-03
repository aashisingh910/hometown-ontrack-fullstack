from __future__ import annotations

from fastapi import Depends

from app.core.current_user import get_current_user
from app.services.permission_service import assert_permission


def require_permission(permission_key: str):
    """FastAPI dependency factory — requires a specific permission on the caller."""
    async def dependency(user: dict = Depends(get_current_user)):
        assert_permission(user, permission_key)
        return user
    return dependency
