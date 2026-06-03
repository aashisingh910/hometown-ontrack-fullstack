from fastapi import Depends, Header
from sqlalchemy.orm import Session

from .database import get_db
from .security import decode_token
from .exceptions import UnauthorizedException, ForbiddenException
from .current_user import get_current_user, get_json_user_by_id


def get_current_user_id(authorization: str | None = Header(default=None)) -> str:
    if not authorization:
        raise UnauthorizedException("Missing or invalid authorization header")
    if not authorization.startswith("Bearer "):
        raise UnauthorizedException("Missing or invalid authorization header")

    token = authorization.removeprefix("Bearer ").strip()

    # Local token — bypass JWT, extract user_id directly
    if token.startswith("local-token-"):
        return token.removeprefix("local-token-")

    try:
        payload = decode_token(token)
        user_id: str = payload.get("sub", "")
        if not user_id:
            raise UnauthorizedException("Invalid token payload")
        return user_id
    except ValueError:
        raise UnauthorizedException("Invalid or expired token")


def require_roles(*roles: str):
    def checker(
        authorization: str | None = Header(default=None),
        user_id: str = Depends(get_current_user_id),
        db: Session = Depends(get_db),
    ) -> str:
        if not authorization:
            raise UnauthorizedException("Missing or invalid authorization header")
        token = authorization.removeprefix("Bearer ").strip()

        # JSON / local token path
        if token.startswith("local-token-"):
            ns = get_json_user_by_id(user_id)
            if not ns:
                raise UnauthorizedException("User not found")
            if ns.role not in roles:
                raise ForbiddenException(f"Role '{ns.role}' is not allowed for this action")
            return user_id

        # PostgreSQL path
        from ..modules.users.models import User
        user = db.query(User).filter(User.id == user_id, User.status == "active").first()
        if not user:
            raise UnauthorizedException("User not found or inactive")
        if user.role not in roles:
            raise ForbiddenException(f"Role '{user.role}' is not allowed for this action")
        return user_id

    return checker


def get_current_active_user(
    user: dict = Depends(get_current_user),
):
    if str(user.get("status", "")).lower() != "active":
        raise UnauthorizedException("User not found or inactive")
    return user
