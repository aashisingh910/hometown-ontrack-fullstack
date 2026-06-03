import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import String, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, Session

from .database import Base
from app.core.json_store import append_item


def utcnow():
    return datetime.now(timezone.utc)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


def log_action(
    db: Session,
    user_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    old_value: Any = None,
    new_value: Any = None,
    ip_address: str | None = None,
):
    """Write an audit log entry. Call after the main commit so the log never blocks."""
    import json

    def _serialize(v: Any) -> str | None:
        if v is None:
            return None
        if isinstance(v, str):
            return v
        try:
            return json.dumps(v, default=str)
        except Exception:
            return str(v)

    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        old_value=_serialize(old_value),
        new_value=_serialize(new_value),
        ip_address=ip_address,
    )
    db.add(entry)
    db.commit()


def write_audit_log(
    *,
    actor: dict,
    action: str,
    module: str,
    description: str,
    entity_id: Optional[str] = None,
    entity_type: Optional[str] = None,
    target_user_id: Optional[str] = None,
    target_user_name: Optional[str] = None,
    severity: str = "info",
    metadata: Optional[dict] = None,
):
    return append_item(
        "audit_logs.json",
        {
            "actor_id": actor.get("id"),
            "actor_name": actor.get("full_name"),
            "actor_email": actor.get("email"),
            "actor_role": actor.get("role"),
            "store_code": actor.get("store_code"),
            "store_id": actor.get("store_id"),
            "store_name": actor.get("store_name"),
            "action": action,
            "module": module,
            "description": description,
            "entity_id": entity_id,
            "entity_type": entity_type,
            "target_user_id": target_user_id,
            "target_user_name": target_user_name,
            "severity": severity,
            "metadata": metadata or {},
            "event_time": datetime.utcnow().isoformat(),
        },
        id_prefix="audit",
    )
