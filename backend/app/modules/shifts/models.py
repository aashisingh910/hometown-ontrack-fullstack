import uuid
from datetime import datetime, timezone
from sqlalchemy import String, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from ...core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ShiftDuty(Base):
    __tablename__ = "shift_duties"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    store_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    assigned_by_id: Mapped[str] = mapped_column(String(36), nullable=False)
    assigned_by_name: Mapped[str] = mapped_column(String(200), nullable=False)
    assigned_to_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    assigned_to_name: Mapped[str] = mapped_column(String(200), nullable=False)
    shift_date: Mapped[str] = mapped_column(String(20), nullable=False)
    shift_start: Mapped[str] = mapped_column(String(10), nullable=False)
    shift_end: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="assigned")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
