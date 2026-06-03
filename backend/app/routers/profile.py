from bson import ObjectId
from fastapi import APIRouter, HTTPException, Header
from jose import jwt, JWTError
import os

from app.core.mongodb import get_mongo_db

router = APIRouter(prefix="/profile", tags=["Profile"])

JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-now")
ALGORITHM = "HS256"


async def get_current_user_from_token(authorization: str | None):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")

    try:
        scheme, token = authorization.split(" ")

        if scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Invalid authorization scheme")

        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")

        db = get_mongo_db()

        user = await db.users.find_one({
            "_id": ObjectId(user_id)
        })

        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        return user

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


@router.get("/me")
async def get_my_profile(authorization: str | None = Header(default=None)):
    user = await get_current_user_from_token(authorization)

    return {
        "id": str(user["_id"]),
        "full_name": user.get("full_name"),
        "email": user.get("email"),
        "role": user.get("role"),
        "employee_code": user.get("employee_code"),
        "mobile": user.get("mobile"),
        "department": user.get("department"),
        "designation": user.get("designation"),
        "store_code": user.get("store_code"),
        "store_name": user.get("store_name"),
        "region": user.get("region"),
        "status": user.get("status"),
        "must_change_password": user.get("must_change_password", False),
        "reporting_manager": user.get("reporting_manager"),
        "reporting_manager_email": user.get("reporting_manager_email")
    }
