import math
from typing import TypeVar, Type
from sqlalchemy.orm import Session, Query

T = TypeVar("T")


def paginate(query: Query, page: int = 1, limit: int = 20) -> dict:
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": math.ceil(total / limit) if total else 0,
    }
