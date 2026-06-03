import hashlib
import random
import string
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ...core.config import settings
from ...core.security import create_access_token, create_refresh_token, decode_token
from ...core.exceptions import BadRequestException, UnauthorizedException
from ..users.models import User
from .models import OtpRecord, RefreshToken


def _generate_otp() -> str:
    return "".join(random.choices(string.digits, k=6))


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def send_otp(mobile: str, db: Session) -> dict:
    user = db.query(User).filter(User.mobile == mobile, User.status == "active").first()
    if not user:
        raise BadRequestException("Mobile number not registered or account inactive")

    # Invalidate old OTPs
    db.query(OtpRecord).filter(OtpRecord.mobile == mobile, OtpRecord.is_used == False).update({"is_used": True})

    otp = settings.DEV_OTP if settings.ENVIRONMENT == "development" else _generate_otp()

    record = OtpRecord(
        mobile=mobile,
        otp_code=otp,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_EXPIRE_MINUTES),
    )
    db.add(record)
    db.commit()

    if settings.ENVIRONMENT == "development":
        print(f"[DEV OTP] Mobile: {mobile}  OTP: {otp}")
    # In production: send via SMS gateway

    return {"message": f"OTP sent to {mobile}", "expires_in_seconds": settings.OTP_EXPIRE_MINUTES * 60}


def verify_otp(mobile: str, otp: str, db: Session) -> dict:
    record = (
        db.query(OtpRecord)
        .filter(
            OtpRecord.mobile == mobile,
            OtpRecord.otp_code == otp,
            OtpRecord.is_used == False,
        )
        .order_by(OtpRecord.created_at.desc())
        .first()
    )

    if not record:
        raise BadRequestException("Invalid OTP")

    if record.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise BadRequestException("OTP has expired")

    record.is_used = True
    record.attempts += 1
    db.commit()

    user = db.query(User).filter(User.mobile == mobile, User.status == "active").first()
    if not user:
        raise UnauthorizedException("User account not found or inactive")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    token_data = {"sub": user.id, "role": user.role, "mobile": user.mobile}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    rt = RefreshToken(
        user_id=user.id,
        token_hash=_hash_token(refresh_token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(rt)
    db.commit()

    return {"user": user, "access_token": access_token, "refresh_token": refresh_token}


def refresh_tokens(refresh_token: str, db: Session) -> dict:
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError("Not a refresh token")
    except ValueError:
        raise UnauthorizedException("Invalid refresh token")

    token_hash = _hash_token(refresh_token)
    rt = db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash,
        RefreshToken.is_revoked == False,
    ).first()

    if not rt:
        raise UnauthorizedException("Refresh token not found or already used")

    if rt.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        raise UnauthorizedException("Refresh token expired")

    user = db.query(User).filter(User.id == rt.user_id, User.status == "active").first()
    if not user:
        raise UnauthorizedException("User not found")

    rt.is_revoked = True
    db.commit()

    token_data = {"sub": user.id, "role": user.role, "mobile": user.mobile}
    new_access = create_access_token(token_data)
    new_refresh = create_refresh_token(token_data)

    new_rt = RefreshToken(
        user_id=user.id,
        token_hash=_hash_token(new_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(new_rt)
    db.commit()

    return {"user": user, "access_token": new_access, "refresh_token": new_refresh}


def logout(user_id: str, db: Session) -> None:
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id, RefreshToken.is_revoked == False
    ).update({"is_revoked": True})
    db.commit()
