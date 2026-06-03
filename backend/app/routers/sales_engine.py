from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.current_user import (
    get_current_admin,
    get_current_manager,
    get_current_staff,
)
from app.core.permissions import require_permission
from app.schemas.sales_engine import (
    SalesCorrectionRequestPayload,
    SalesCorrectionReviewPayload,
    SalesOrderCreatePayload,
    SalesOrderUpdatePayload,
)
from app.services.sales_engine_service import (
    cancel_sales_order,
    create_sales_correction_request,
    create_sales_order,
    get_admin_sales_corrections,
    get_manager_sales_corrections,
    get_sales_category_summary,
    get_sales_orders,
    get_staff_sales,
    review_sales_correction,
    update_sales_order,
)

router = APIRouter()


# ── Staff ─────────────────────────────────────────────────────────────────────

@router.get("/staff/sales/my")
async def staff_my_sales(
    period_key: Optional[str] = Query(None),
    staff=Depends(get_current_staff),
):
    return get_staff_sales(staff, period_key)


@router.post("/staff/sales/correction-requests")
async def staff_create_sales_correction(
    payload: SalesCorrectionRequestPayload,
    staff=Depends(get_current_staff),
):
    return create_sales_correction_request(staff, payload.model_dump())


# ── Manager ───────────────────────────────────────────────────────────────────

@router.post("/manager/sales/orders")
async def manager_create_sales_order(
    payload: SalesOrderCreatePayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return create_sales_order(payload.model_dump(), manager)


@router.get("/manager/sales/orders")
async def manager_sales_orders(
    period_key: Optional[str] = Query(None),
    employee_code: Optional[str] = Query(None),
    product_category: Optional[str] = Query(None),
    order_status: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_sales_orders(
        period_key=period_key,
        store_code=manager.get("store_code"),
        employee_code=employee_code,
        product_category=product_category,
        order_status=order_status,
    )


@router.get("/manager/sales/category-summary")
async def manager_sales_category_summary(
    period_key: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_sales_category_summary(period_key=period_key, store_code=manager.get("store_code"))


@router.put("/manager/sales/orders/{order_id}")
async def manager_update_sales_order(
    order_id: str,
    payload: SalesOrderUpdatePayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return update_sales_order(order_id, payload.model_dump(exclude_unset=True), manager)


@router.post("/manager/sales/orders/{order_id}/cancel")
async def manager_cancel_sales_order(
    order_id: str,
    remarks: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return cancel_sales_order(order_id, manager, remarks)


@router.get("/manager/sales/correction-requests")
async def manager_sales_corrections(
    status: Optional[str] = Query(None),
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:read")),
):
    return get_manager_sales_corrections(manager, status)


@router.post("/manager/sales/correction-requests/{correction_id}/review")
async def manager_review_sales_correction(
    correction_id: str,
    payload: SalesCorrectionReviewPayload,
    manager=Depends(get_current_manager),
    _=Depends(require_permission("targets:update")),
):
    return review_sales_correction(manager, correction_id, payload.model_dump())


# ── Admin ─────────────────────────────────────────────────────────────────────

@router.get("/admin/sales/orders")
async def admin_sales_orders(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    employee_code: Optional[str] = Query(None),
    product_category: Optional[str] = Query(None),
    order_status: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_sales_orders(
        period_key=period_key,
        store_code=store_code,
        employee_code=employee_code,
        product_category=product_category,
        order_status=order_status,
    )


@router.get("/admin/sales/category-summary")
async def admin_sales_category_summary(
    period_key: Optional[str] = Query(None),
    store_code: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_sales_category_summary(period_key=period_key, store_code=store_code)


@router.get("/admin/sales/correction-requests")
async def admin_sales_corrections(
    status: Optional[str] = Query(None),
    admin=Depends(get_current_admin),
    _=Depends(require_permission("targets:read")),
):
    return get_admin_sales_corrections(status)
