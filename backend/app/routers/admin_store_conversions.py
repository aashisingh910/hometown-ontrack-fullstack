from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.core.current_user import get_current_admin
from app.core.responses import ApiResponse
from app.schemas.admin_store_conversion import (
    StoreConversionCreatePayload,
    StoreConversionUpdatePayload,
)
from app.services.admin_store_conversion_service import (
    create_store_conversion,
    get_conversion_summary,
    get_region_summary,
    get_store_category_breakdown,
    list_store_conversions,
    update_store_conversion,
)

router = APIRouter()


# Fixed paths must appear BEFORE /{conversion_id}

@router.get("/admin/store-conversions/categories/{store_code}", tags=["Store Conversions"])
async def admin_store_category_breakdown(
    store_code: str,
    period_key: str | None = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(get_store_category_breakdown(store_code=store_code, period_key=period_key))


@router.get("/admin/store-conversions/summary", tags=["Store Conversions"])
async def admin_store_conversion_summary(
    period_key: str | None = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(get_conversion_summary(period_key=period_key))


@router.get("/admin/store-conversions/zone-summary", tags=["Store Conversions"])
async def admin_store_conversion_zone_summary(
    period_key: str | None = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(get_region_summary(period_key=period_key))


@router.get("/admin/store-conversions", tags=["Store Conversions"])
async def admin_list_store_conversions(
    period_key: str | None = Query(None),
    zone: str | None = Query(None),
    performance_status: str | None = Query(None),
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(list_store_conversions(
        period_key=period_key,
        zone=zone,
        performance_status=performance_status,
    ))


@router.post("/admin/store-conversions", tags=["Store Conversions"])
async def admin_create_store_conversion(
    payload: StoreConversionCreatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(create_store_conversion(payload.model_dump()))


@router.put("/admin/store-conversions/{conversion_id}", tags=["Store Conversions"])
async def admin_update_store_conversion(
    conversion_id: str,
    payload: StoreConversionUpdatePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(update_store_conversion(
        conversion_id=conversion_id,
        payload=payload.model_dump(exclude_unset=True),
    ))
