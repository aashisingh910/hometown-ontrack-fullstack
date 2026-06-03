from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class AuditLogCreatePayload(BaseModel):
    module_name: str
    action_type: str
    action_label: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[str] = None
    target_name: Optional[str] = None
    store_code: Optional[str] = None
    store_name: Optional[str] = None
    manager_id: Optional[str] = None
    manager_name: Optional[str] = None
    before_data: Optional[Any] = None
    after_data: Optional[Any] = None
    ip_address: Optional[str] = None
    device_id: Optional[str] = None
    platform: Optional[str] = None
    severity: str = "info"
