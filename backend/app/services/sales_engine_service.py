from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json
from app.services.target_service import (
    recalculate_employee_target,
    recalculate_store_target,
)


COUNTABLE_ORDER_STATUSES = {"confirmed", "delivered", "completed"}
VALID_ORDER_STATUSES = {
    "draft",
    "confirmed",
    "delivered",
    "completed",
    "cancelled",
    "returned",
}
VALID_PAYMENT_STATUSES = {
    "pending",
    "paid",
    "partial",
    "refunded",
}


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def period_key_from_date(value: str) -> str:
    return str(value)[:7]


def read_users() -> list[dict]:
    return read_json("users.json")


def read_daily_sales() -> list[dict]:
    return read_json("daily_sales.json")


def save_daily_sales(data: list[dict]) -> None:
    write_json("daily_sales.json", data)


def read_sales_corrections() -> list[dict]:
    return read_json("sales_corrections.json")


def save_sales_corrections(data: list[dict]) -> None:
    write_json("sales_corrections.json", data)


def read_sales_audit_logs() -> list[dict]:
    return read_json("sales_audit_logs.json")


def save_sales_audit_logs(data: list[dict]) -> None:
    write_json("sales_audit_logs.json", data)


def get_staff_by_employee_code(employee_code: str) -> dict:
    staff = next(
        (
            user for user in read_users()
            if user.get("role") == "STAFF"
            and str(user.get("employee_code")) == str(employee_code)
        ),
        None,
    )
    if not staff:
        raise HTTPException(status_code=404, detail="Employee not found")
    return staff


def get_sale_by_order_id(order_id: str) -> dict:
    sale = next(
        (
            item for item in read_daily_sales()
            if str(item.get("order_id")) == str(order_id)
        ),
        None,
    )
    if not sale:
        raise HTTPException(status_code=404, detail="Sales order not found")
    return sale


def log_sales_audit(actor: dict, action_type: str, order_id: str, before: dict | None, after: dict | None) -> dict:
    logs = read_sales_audit_logs()
    log = {
        "id": f"sales-audit-{order_id}-{datetime.utcnow().strftime('%Y-%m-%d-%H%M%S%f')}",
        "order_id": order_id,
        "action_type": action_type,
        "actor_id": actor.get("id"),
        "actor_name": actor.get("full_name"),
        "actor_role": actor.get("role"),
        "before": before,
        "after": after,
        "created_at": now_iso(),
    }
    logs.append(log)
    save_sales_audit_logs(logs)
    return log


def create_sales_order(payload: dict, actor: dict) -> dict:
    staff = get_staff_by_employee_code(str(payload.get("employee_code")))
    sales = read_daily_sales()

    order_id = str(payload.get("order_id"))
    if any(str(item.get("order_id")) == order_id for item in sales):
        raise HTTPException(status_code=409, detail="Order ID already exists")

    if payload.get("order_status") not in VALID_ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid order_status")

    if payload.get("payment_status") not in VALID_PAYMENT_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid payment_status")

    sale = {
        "id": f"sale-{staff.get('employee_code')}-{payload.get('sales_date')}-{datetime.utcnow().strftime('%H%M%S%f')}",
        "sales_date": payload.get("sales_date"),
        "period_key": period_key_from_date(payload.get("sales_date")),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_id": staff.get("store_id"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "department": staff.get("department"),
        "designation": staff.get("designation"),
        "role_key": staff.get("role_key"),
        "order_id": order_id,
        "customer_name": payload.get("customer_name"),
        "customer_mobile": payload.get("customer_mobile"),
        "product_category": payload.get("product_category"),
        "product_name": payload.get("product_name"),
        "order_amount": float(payload.get("order_amount") or 0),
        "quantity": int(payload.get("quantity") or 1),
        "payment_status": payload.get("payment_status") or "paid",
        "order_status": payload.get("order_status") or "confirmed",
        "remarks": payload.get("remarks"),
        "source": "manual_entry",
        "created_by": actor.get("id"),
        "created_by_name": actor.get("full_name"),
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }

    sales.append(sale)
    save_daily_sales(sales)

    recalculate_employee_target(staff.get("id"), staff.get("employee_code"), sale["period_key"])
    recalculate_store_target(staff.get("store_code"), sale["period_key"])

    log_sales_audit(actor, "sales_order_created", order_id, None, sale)

    return sale


def update_sales_order(order_id: str, payload: dict, actor: dict) -> dict:
    sales = read_daily_sales()
    index = next(
        (i for i, item in enumerate(sales) if str(item.get("order_id")) == str(order_id)),
        None,
    )
    if index is None:
        raise HTTPException(status_code=404, detail="Sales order not found")

    before = sales[index]
    clean_payload = {k: v for k, v in payload.items() if v is not None}

    if "order_status" in clean_payload and clean_payload["order_status"] not in VALID_ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid order_status")

    if "payment_status" in clean_payload and clean_payload["payment_status"] not in VALID_PAYMENT_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid payment_status")

    updated = {**before, **clean_payload, "updated_at": now_iso()}
    if "order_amount" in updated:
        updated["order_amount"] = float(updated.get("order_amount") or 0)
    if "quantity" in updated:
        updated["quantity"] = int(updated.get("quantity") or 1)

    sales[index] = updated
    save_daily_sales(sales)

    recalculate_employee_target(updated.get("staff_id"), updated.get("employee_code"), updated.get("period_key"))
    recalculate_store_target(updated.get("store_code"), updated.get("period_key"))

    log_sales_audit(actor, "sales_order_updated", order_id, before, updated)

    return updated


def cancel_sales_order(order_id: str, actor: dict, remarks: str | None = None) -> dict:
    return update_sales_order(
        order_id,
        {"order_status": "cancelled", "remarks": remarks or "Cancelled"},
        actor,
    )


def get_sales_orders(
    period_key: str | None = None,
    store_code: str | None = None,
    employee_code: str | None = None,
    product_category: str | None = None,
    order_status: str | None = None,
) -> dict:
    if not period_key:
        today = date.today()
        period_key = f"{today.year}-{today.month:02d}"

    sales = [item for item in read_daily_sales() if item.get("period_key") == period_key]

    if store_code:
        sales = [item for item in sales if str(item.get("store_code")) == str(store_code)]
    if employee_code:
        sales = [item for item in sales if str(item.get("employee_code")) == str(employee_code)]
    if product_category:
        sales = [item for item in sales if str(item.get("product_category")) == str(product_category)]
    if order_status:
        sales = [item for item in sales if str(item.get("order_status")) == str(order_status)]

    sales.sort(key=lambda item: item.get("sales_date") or "", reverse=True)

    countable = [item for item in sales if item.get("order_status") in COUNTABLE_ORDER_STATUSES]
    return {
        "period_key": period_key,
        "filters": {
            "store_code": store_code,
            "employee_code": employee_code,
            "product_category": product_category,
            "order_status": order_status,
        },
        "summary": {
            "total_orders": len(sales),
            "countable_orders": len(countable),
            "total_sales_amount": sum(float(item.get("order_amount") or 0) for item in countable),
            "cancelled_orders": sum(1 for item in sales if item.get("order_status") == "cancelled"),
            "returned_orders": sum(1 for item in sales if item.get("order_status") == "returned"),
        },
        "records": sales,
    }


def get_sales_category_summary(period_key: str | None = None, store_code: str | None = None) -> dict:
    data = get_sales_orders(period_key=period_key, store_code=store_code)
    sales = data["records"]

    category_map: dict[str, dict] = {}
    for sale in sales:
        if sale.get("order_status") not in COUNTABLE_ORDER_STATUSES:
            continue
        category = sale.get("product_category") or "UNKNOWN"
        if category not in category_map:
            category_map[category] = {"product_category": category, "orders": 0, "sales_amount": 0}
        category_map[category]["orders"] += 1
        category_map[category]["sales_amount"] += float(sale.get("order_amount") or 0)

    rows = sorted(category_map.values(), key=lambda item: item["sales_amount"], reverse=True)
    return {"period_key": data["period_key"], "store_code": store_code, "categories": rows}


def create_sales_correction_request(staff: dict, payload: dict) -> dict:
    sale = get_sale_by_order_id(payload.get("order_id"))

    if sale.get("staff_id") != staff.get("id") and str(sale.get("employee_code")) != str(staff.get("employee_code")):
        raise HTTPException(status_code=403, detail="This order does not belong to you")

    corrections = read_sales_corrections()
    request = {
        "id": f"sales-correction-{staff.get('employee_code')}-{datetime.utcnow().strftime('%Y-%m-%d-%H%M%S%f')}",
        "order_id": sale.get("order_id"),
        "staff_id": staff.get("id"),
        "employee_code": staff.get("employee_code"),
        "staff_name": staff.get("full_name"),
        "store_code": staff.get("store_code"),
        "store_name": staff.get("store_name"),
        "manager_id": staff.get("manager_id"),
        "manager_name": staff.get("manager_name"),
        "correction_type": payload.get("correction_type"),
        "current_order_amount": sale.get("order_amount"),
        "requested_order_amount": payload.get("requested_order_amount"),
        "current_order_status": sale.get("order_status"),
        "requested_order_status": payload.get("requested_order_status"),
        "reason": payload.get("reason"),
        "status": "pending",
        "manager_remarks": None,
        "reviewed_by": None,
        "reviewed_at": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    corrections.append(request)
    save_sales_corrections(corrections)
    return request


def review_sales_correction(manager: dict, correction_id: str, payload: dict) -> dict:
    corrections = read_sales_corrections()
    index = next((i for i, item in enumerate(corrections) if item.get("id") == correction_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="Correction request not found")

    request = corrections[index]
    if str(request.get("store_code")) != str(manager.get("store_code")):
        raise HTTPException(status_code=403, detail="This request does not belong to your store")

    status = payload.get("status")
    if status not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Status must be approved or rejected")

    corrections[index] = {
        **request,
        "status": status,
        "manager_remarks": payload.get("manager_remarks"),
        "reviewed_by": manager.get("id"),
        "reviewed_by_name": manager.get("full_name"),
        "reviewed_at": now_iso(),
        "updated_at": now_iso(),
    }
    save_sales_corrections(corrections)

    if status == "approved":
        update_payload: dict = {}
        if request.get("requested_order_amount") is not None:
            update_payload["order_amount"] = request.get("requested_order_amount")
        if request.get("requested_order_status"):
            update_payload["order_status"] = request.get("requested_order_status")
        if update_payload:
            update_sales_order(request.get("order_id"), update_payload, manager)

    return corrections[index]


def get_manager_sales_corrections(manager: dict, status: str | None = None) -> dict:
    records = [
        item for item in read_sales_corrections()
        if str(item.get("store_code")) == str(manager.get("store_code"))
    ]
    if status:
        records = [item for item in records if item.get("status") == status]
    records.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return {"store_code": manager.get("store_code"), "status": status, "count": len(records), "records": records}


def get_admin_sales_corrections(status: str | None = None) -> dict:
    records = read_sales_corrections()
    if status:
        records = [item for item in records if item.get("status") == status]
    records.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return {"status": status, "count": len(records), "records": records}


def get_staff_sales(staff: dict, period_key: str | None = None) -> dict:
    if not period_key:
        today = date.today()
        period_key = f"{today.year}-{today.month:02d}"

    sales = [
        item for item in read_daily_sales()
        if item.get("period_key") == period_key
        and (
            item.get("staff_id") == staff.get("id")
            or str(item.get("employee_code")) == str(staff.get("employee_code"))
        )
    ]
    sales.sort(key=lambda item: item.get("sales_date") or "", reverse=True)

    countable = [item for item in sales if item.get("order_status") in COUNTABLE_ORDER_STATUSES]
    return {
        "period_key": period_key,
        "summary": {
            "total_orders": len(sales),
            "countable_orders": len(countable),
            "total_sales_amount": sum(float(item.get("order_amount") or 0) for item in countable),
        },
        "records": sales,
    }
