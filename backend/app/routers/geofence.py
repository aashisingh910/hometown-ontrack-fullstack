from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.current_user import get_current_admin, get_current_manager
from app.core.permissions import require_permission
from app.services.attendance_service import (
    get_admin_geofence_events,
    get_admin_geofence_exceptions,
    get_admin_geofence_summary,
    get_admin_location_anomalies,
    get_manager_geofence_events,
    get_manager_geofence_exceptions,
    get_manager_location_anomalies,
    review_geofence_exception,
    review_location_anomaly,
)

router = APIRouter()


class ExceptionReviewPayload(BaseModel):
    status: str = "reviewed"
    manager_remarks: Optional[str] = None


class AnomalyReviewPayload(BaseModel):
    status: str = "reviewed"
    manager_remarks: Optional[str] = None


# ── Manager ───────────────────────────────────────────────────────────────────

@router.get("/manager/geofence/events")
async def manager_geofence_events(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_geofence_events(
        manager=manager,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/manager/geofence/exceptions")
async def manager_geofence_exceptions(
    status: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_geofence_exceptions(manager=manager, status=status)


@router.get("/manager/geofence/anomalies")
async def manager_location_anomalies(
    status: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:read")),
):
    return get_manager_location_anomalies(manager=manager, status=status)


@router.post("/manager/geofence/exceptions/{exception_id}/review")
async def manager_review_exception(
    exception_id: str,
    payload: ExceptionReviewPayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:update")),
):
    return review_geofence_exception(
        manager=manager,
        exception_id=exception_id,
        payload=payload.model_dump(),
    )


@router.post("/manager/geofence/anomalies/{anomaly_id}/review")
async def manager_review_anomaly(
    anomaly_id: str,
    payload: AnomalyReviewPayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("attendance:update")),
):
    return review_location_anomaly(
        manager=manager,
        anomaly_id=anomaly_id,
        payload=payload.model_dump(),
    )


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/geofence/summary")
async def admin_geofence_summary(
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_geofence_summary()


@router.get("/admin/geofence/events")
async def admin_geofence_events(
    store_code: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_geofence_events(
        store_code=store_code,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/admin/geofence/exceptions")
async def admin_geofence_exceptions(
    store_code: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_geofence_exceptions(store_code=store_code, status=status)


@router.get("/admin/geofence/anomalies")
async def admin_location_anomalies(
    store_code: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("attendance:read")),
):
    return get_admin_location_anomalies(store_code=store_code, status=status)
