"""
Clean JSON-based auth router (reference implementation).
NOTE: Not registered in main.py — the active auth router is
      app.modules.auth.router which handles both PostgreSQL + JSON fallback.
      Use this file as a reference for how to build standalone JSON routes.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from app.core.current_user import (
    find_user_by_email,
    get_current_user,
    sanitize_user,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
)

router = APIRouter()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


@router.post("/login")
async def login(payload: LoginRequest):
    user = find_user_by_email(payload.email.strip().lower())

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if user.get("is_active") is False or user.get("status") == "inactive":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

    password_hash = user.get("password_hash")
    if password_hash:
        if not verify_password(payload.password.strip(), password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    elif user.get("password", "") != payload.password.strip():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    role = str(user.get("role", "STAFF")).upper()
    if role not in ("STAFF", "MANAGER", "ADMIN"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid role")

    uid = str(user["id"])
    token_data = {
        "sub": uid,
        "role": role,
        "store_id": user.get("store_id"),
        "store_code": user.get("store_code"),
    }
    return {
        "access_token": create_access_token(token_data),
        "refresh_token": create_refresh_token(token_data),
        "token_type": "bearer",
        "user": sanitize_user(user),
    }


@router.get("/me")
async def me(current_user: dict[str, Any] = Depends(get_current_user)):
    return sanitize_user(current_user)


@router.post("/logout")
async def logout():
    return {"status": "ok", "message": "Logged out successfully"}
