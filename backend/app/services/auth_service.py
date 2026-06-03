from fastapi import HTTPException, status

from app.core.json_store import read_json
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)


def sanitize_user(user: dict) -> dict:
    blocked_keys = {"password", "password_hash"}
    return {k: v for k, v in user.items() if k not in blocked_keys}


def find_user_by_email(email: str) -> dict | None:
    users = read_json("users.json")
    email_lower = email.strip().lower()
    return next(
        (u for u in users if str(u.get("email", "")).lower() == email_lower),
        None,
    )


def find_user_by_id(user_id: str) -> dict | None:
    users = read_json("users.json")
    return next((u for u in users if u.get("id") == user_id), None)


def authenticate_user(email: str, password: str) -> dict:
    user = find_user_by_email(email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    password_hash = user.get("password_hash")
    if password_hash:
        if not verify_password(password, password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
    elif user.get("password", "") != password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    return user


def build_token_pair(user: dict) -> dict:
    token_data = {
        "sub": user.get("id"),
        "role": user.get("role"),
        "store_id": user.get("store_id"),
        "store_code": user.get("store_code"),
    }
    return {
        "access_token": create_access_token(token_data),
        "refresh_token": create_refresh_token(token_data),
        "token_type": "bearer",
        "user": sanitize_user(user),
    }


def refresh_token_pair(refresh_token: str) -> dict:
    try:
        payload = decode_token(refresh_token)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    user_id = payload.get("sub")
    user = find_user_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    return build_token_pair(user)
