from fastapi import APIRouter, Depends
from sqlalchemy import func, text
from sqlalchemy.orm import Session
from typing import Optional

from ...core.database import get_db, SessionLocal
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_user_id, get_current_active_user
from ...core.security import verify_password, create_access_token, create_refresh_token
from ...core.exceptions import UnauthorizedException
from ...core.current_user import get_json_user_by_email
from .schemas import SendOtpRequest, VerifyOtpRequest, AuthResponse, RefreshRequest, LoginRequest, LoginResponse
from .service import send_otp, verify_otp, refresh_tokens, logout
from ..users.schemas import UserOut
from ..users.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


def _try_get_db() -> Optional[Session]:
    """Return a DB session when PostgreSQL is reachable, None otherwise."""
    db: Optional[Session] = None
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        return db
    except Exception:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass
        return None


@router.post("/login")
def api_login(body: LoginRequest):
    from datetime import datetime, timezone
    import hashlib
    from .models import RefreshToken

    # ── PostgreSQL user path (skipped gracefully when DB/table unavailable) ──────
    db = _try_get_db()
    if db is not None:
        try:
            db_user = db.query(User).filter(
                func.lower(User.email) == body.email.lower().strip(),
                User.status == "active",
            ).first()

            if db_user:
                if not db_user.password_hash or not verify_password(body.password, db_user.password_hash):
                    raise UnauthorizedException("Invalid email or password")

                db_user.last_login_at = datetime.now(timezone.utc)
                db.commit()

                token_data = {"sub": db_user.id, "role": db_user.role, "mobile": db_user.mobile}
                access_token = create_access_token(token_data)
                refresh_token = create_refresh_token(token_data)

                token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
                from ...core.config import settings
                from datetime import timedelta
                rt = RefreshToken(
                    user_id=db_user.id,
                    token_hash=token_hash,
                    expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
                )
                db.add(rt)
                db.commit()

                user_out = UserOut.model_validate(db_user)
                resp = LoginResponse(access_token=access_token, refresh_token=refresh_token, user=user_out)
                return ApiResponse.ok(resp, "Login successful")

        except UnauthorizedException:
            # Re-raise auth failures — don't fall through to JSON path.
            raise
        except Exception:
            # Table missing, schema mismatch, etc. — fall through to JSON store.
            pass
        finally:
            db.close()

    # ── JSON / local user fallback ──────────────────────────────────────────────
    from app.services.permission_service import get_permissions_for_user
    json_user = get_json_user_by_email(body.email)

    if not json_user:
        raise UnauthorizedException("Invalid email or password")

    if not json_user.get("is_active", True) or json_user.get("status") != "active":
        raise UnauthorizedException("Account is inactive")

    password_hash = json_user.get("password_hash")
    if password_hash:
        if not verify_password(body.password, password_hash):
            raise UnauthorizedException("Invalid email or password")
    elif json_user.get("password") != body.password:
        raise UnauthorizedException("Invalid email or password")

    uid = json_user["id"]
    role = json_user.get("role", "STAFF")
    token_data = {
        "sub": uid,
        "role": role,
        "store_id": json_user.get("store_id"),
        "store_code": json_user.get("store_code"),
    }
    access_token = create_access_token(token_data)
    refresh_token_val = create_refresh_token(token_data)

    user_payload = {
        "id": uid,
        "full_name": json_user.get("full_name", ""),
        "email": json_user.get("email", ""),
        "role": role,
        "employee_code": json_user.get("employee_code"),
        "mobile": json_user.get("mobile"),
        "department": json_user.get("department"),
        "designation": json_user.get("designation"),
        "store_code": json_user.get("store_code"),
        "store_id": json_user.get("store_id"),
        "store_name": json_user.get("store_name"),
        "city": json_user.get("city"),
        "state": json_user.get("state"),
        "region": json_user.get("region"),
        "reporting_manager_id": json_user.get("reporting_manager_id"),
        "reporting_manager": json_user.get("reporting_manager"),
        "reporting_manager_email": json_user.get("reporting_manager_email"),
        "status": json_user.get("status", "active"),
        "must_change_password": json_user.get("must_change_password", False),
        "date_of_joining": json_user.get("joining_date"),
        "profile_photo_url": None,
        "permissions": get_permissions_for_user(json_user),
    }

    return ApiResponse.ok(
        {
            "access_token": access_token,
            "refresh_token": refresh_token_val,
            "user": user_payload,
        },
        "Login successful",
    )


@router.post("/send-otp")
def api_send_otp(body: SendOtpRequest, db: Session = Depends(get_db)):
    result = send_otp(body.mobile, db)
    return ApiResponse.ok(result, result["message"])


@router.post("/verify-otp")
def api_verify_otp(body: VerifyOtpRequest, db: Session = Depends(get_db)):
    result = verify_otp(body.mobile, body.otp, db)
    user_out = UserOut.model_validate(result["user"])
    auth_resp = AuthResponse(
        user=user_out,
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
    )
    return ApiResponse.ok(auth_resp, "Login successful")


@router.get("/me")
def api_me(current_user=Depends(get_current_active_user)):
    from types import SimpleNamespace
    from app.services.permission_service import get_permissions_for_user
    if isinstance(current_user, SimpleNamespace):
        raw = dict(current_user._raw)
        raw["permissions"] = get_permissions_for_user(raw)
        return ApiResponse.ok(raw, "Profile fetched")
    return ApiResponse.ok(UserOut.model_validate(current_user), "Profile fetched")


@router.post("/refresh")
def api_refresh(body: RefreshRequest):
    token = body.refresh_token

    # ── Legacy local-refresh path (dev fallback) ─────────────────────────────
    if token.startswith("local-refresh-"):
        uid = token.removeprefix("local-refresh-")
        from ...core.current_user import get_json_user_by_id, find_user_by_id
        json_user = find_user_by_id(uid)
        if not json_user:
            raise UnauthorizedException("Invalid refresh token")
        role = json_user.get("role", "STAFF")
        token_data = {
            "sub": uid,
            "role": role,
            "store_id": json_user.get("store_id"),
            "store_code": json_user.get("store_code"),
        }
        new_access = create_access_token(token_data)
        new_refresh = create_refresh_token(token_data)
        from ...core.security import decode_token as _dt  # noqa
        return ApiResponse.ok(
            {"access_token": new_access, "refresh_token": new_refresh, "user": json_user},
            "Tokens refreshed",
        )

    # ── JWT refresh path for JSON users ──────────────────────────────────────
    try:
        from ...core.security import decode_token as _decode
        payload = _decode(token)
        if payload.get("type") == "refresh":
            uid = payload.get("sub")
            from ...core.current_user import find_user_by_id as _fuid
            json_user = _fuid(str(uid))
            if json_user:
                role = json_user.get("role", "STAFF")
                token_data = {
                    "sub": uid,
                    "role": role,
                    "store_id": json_user.get("store_id"),
                    "store_code": json_user.get("store_code"),
                }
                new_access = create_access_token(token_data)
                new_refresh = create_refresh_token(token_data)
                return ApiResponse.ok(
                    {"access_token": new_access, "refresh_token": new_refresh, "user": json_user},
                    "Tokens refreshed",
                )
    except Exception:
        pass

    # ── PostgreSQL JWT refresh path (skipped if DB/table unavailable) ───────────
    db = _try_get_db()
    if db is not None:
        try:
            result = refresh_tokens(token, db)
            user_out = UserOut.model_validate(result["user"])
            auth_resp = AuthResponse(
                user=user_out,
                access_token=result["access_token"],
                refresh_token=result["refresh_token"],
            )
            return ApiResponse.ok(auth_resp, "Tokens refreshed")
        except UnauthorizedException:
            raise
        except Exception:
            pass
        finally:
            db.close()

    raise UnauthorizedException("Invalid or expired refresh token")


@router.post("/logout")
def api_logout(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    # Local token — nothing to revoke in DB
    if user_id.startswith(("manager-", "staff-")):
        return ApiResponse.ok(None, "Logged out successfully")
    logout(user_id, db)
    return ApiResponse.ok(None, "Logged out successfully")
