from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime

from fastapi import HTTPException

from app.core.json_store import read_json, write_json

_AOV = 15000  # estimated average order value (rupees)

CATEGORIES = [
    "Sofa & Sectional",
    "Mattress",
    "Modular Kitchen",
    "Bedroom",
    "Home Decor",
    "Dining",
]


def _now_iso() -> str:
    return datetime.utcnow().isoformat()


def _current_period() -> str:
    today = date.today()
    return f"{today.year}-{today.month:02d}"


def _pct(num: float, den: float) -> float:
    if not den:
        return 0.0
    return round(num / den * 100, 2)


def _store_seed(store_code: str) -> int:
    """Deterministic integer seed from store code — same store always same values."""
    return sum(ord(c) * (i + 1) for i, c in enumerate(str(store_code)))


def _store_conv_rate(store_code: str) -> float:
    """Per-store order-conversion rate in range 0.15–0.48."""
    seed = _store_seed(store_code)
    return round(0.15 + (seed % 34) / 100, 4)


def _category_weights(store_code: str) -> list[float]:
    """Category lead-share weights, unique per store (sum to 1.0)."""
    seed = _store_seed(store_code)
    raw = [(seed * (i + 3) * 37 + i * 53) % 100 + 8 for i in range(len(CATEGORIES))]
    total = sum(raw)
    return [r / total for r in raw]


def _category_conv_rates(store_code: str) -> list[float]:
    """Per-category conversion-rate modifier unique to this store."""
    seed = _store_seed(store_code)
    base = _store_conv_rate(store_code)
    rates = []
    for i in range(len(CATEGORIES)):
        delta = ((seed * (i + 7) * 41) % 30 - 15) / 100  # ±0.15
        rate = max(0.05, min(0.70, base + delta))
        rates.append(round(rate, 4))
    return rates


def build_category_breakdown(
    store_code: str,
    total_leads: int,
    total_orders: int,
    sales_amount: float,
) -> list[dict]:
    """Return per-category breakdown that sums up to totals."""
    weights = _category_weights(store_code)
    conv_rates = _category_conv_rates(store_code)

    rows = []
    remaining_leads = total_leads
    remaining_orders = total_orders
    remaining_sales = sales_amount

    for i, (cat, w, cr) in enumerate(zip(CATEGORIES, weights, conv_rates)):
        is_last = i == len(CATEGORIES) - 1
        cat_leads = remaining_leads if is_last else max(1, round(total_leads * w))
        cat_orders = remaining_orders if is_last else max(0, round(cat_leads * cr))
        # clamp so we don't overshoot
        cat_orders = min(cat_orders, remaining_orders - (len(CATEGORIES) - 1 - i))
        cat_orders = max(0, cat_orders)
        cat_sales = remaining_sales if is_last else round((cat_orders / max(total_orders, 1)) * sales_amount, 2)

        rows.append({
            "category": cat,
            "leads": cat_leads,
            "converted": cat_orders,
            "conversion_pct": _pct(cat_orders, cat_leads),
            "sales_amount": max(0.0, cat_sales),
        })

        if not is_last:
            remaining_leads -= cat_leads
            remaining_orders -= cat_orders
            remaining_sales -= cat_sales

    return rows


def _performance_status(achievement_pct: float) -> str:
    if achievement_pct >= 100:
        return "excellent"
    if achievement_pct >= 80:
        return "good"
    if achievement_pct >= 60:
        return "needs_push"
    return "critical"


def _enrich(row: dict) -> dict:
    sales = float(row.get("sales_amount") or 0)
    target = float(row.get("target_amount") or 0)
    # Support both field naming conventions
    orders = int(row.get("orders_count") or row.get("total_converted") or row.get("bills") or 0)
    leads = int(row.get("leads") or row.get("total_leads") or 0)
    footfall = int(row.get("footfall") or row.get("total_footfall") or row.get("walkins") or 0)
    # Normalise region field (zone/region both used)
    if not row.get("region") and row.get("zone"):
        row = dict(row, region=row["zone"])

    achievement_pct = _pct(sales, target)
    return {
        **row,
        "sales_amount": round(sales, 2),
        "target_amount": round(target, 2),
        "shortfall_amount": round(max(target - sales, 0), 2),
        "orders_count": orders,
        "leads": leads,
        "footfall": footfall,
        "average_order_value": round(sales / orders, 2) if orders else _AOV,
        "target_achievement_percentage": achievement_pct,
        "lead_conversion_percentage": _pct(leads, footfall),
        "order_conversion_percentage": _pct(orders, leads),
        "performance_status": _performance_status(achievement_pct),
    }


def _build_from_incentives(period_key: str) -> list[dict]:
    incentives = read_json("employee_incentives.json")
    stores_list = read_json("stores.json")
    # index by both store_code and site_code so we match regardless of which field is used
    store_map: dict[str, dict] = {}
    for s in stores_list:
        for key in ("store_code", "site_code"):
            if s.get(key):
                store_map[str(s[key])] = s

    # support both "period_key" and "month" field names
    records = [
        r for r in incentives
        if (r.get("period_key") or r.get("month")) == period_key
    ]

    grouped: dict[str, dict] = defaultdict(lambda: {
        "target_amount": 0.0,
        "sales_amount": 0.0,
        "store_name": "",
    })
    for r in records:
        sc = str(r.get("store_code") or "")
        if not sc:
            continue
        # support both rupee fields and lakh fields
        target = float(r.get("target_amount") or 0) or float(r.get("monthly_target_lakh") or 0) * 100000
        achieved = float(r.get("achieved_amount") or 0) or float(r.get("achieved_lakh") or 0) * 100000
        grouped[sc]["target_amount"] += target
        grouped[sc]["sales_amount"] += achieved
        if not grouped[sc]["store_name"]:
            grouped[sc]["store_name"] = r.get("store_name") or ""

    result = []
    for sc, values in grouped.items():
        store_info = store_map.get(sc, {})
        sales = values["sales_amount"]
        orders = round(sales / _AOV) if sales else 0
        conv_rate = _store_conv_rate(sc)
        leads = round(orders / conv_rate) if conv_rate else orders * 4
        footfall = max(leads, round(leads * (1.5 + (_store_seed(sc) % 10) / 10)))

        categories = build_category_breakdown(sc, leads, orders, sales)

        row = _enrich({
            "id": f"conversion-{sc}-{period_key}",
            "period_key": period_key,
            "store_code": sc,
            "store_name": values["store_name"] or store_info.get("store_name", ""),
            "city": store_info.get("city", ""),
            "region": store_info.get("region", ""),
            "target_amount": values["target_amount"],
            "sales_amount": sales,
            "orders_count": orders,
            "leads": leads,
            "footfall": footfall,
            "status": "calculated",
            "remarks": "Auto-calculated from employee incentive records.",
            "category_breakdown": categories,
        })
        result.append(row)

    result.sort(key=lambda x: float(x.get("target_achievement_percentage") or 0), reverse=True)
    return result


def list_store_conversions(
    period_key: str | None = None,
    zone: str | None = None,
    performance_status: str | None = None,
) -> list[dict]:
    period_key = period_key or _current_period()

    stored = [r for r in read_json("store_conversions.json") if r.get("period_key") == period_key]
    if stored:
        rows = []
        for r in stored:
            enriched = _enrich(r)
            if not enriched.get("category_breakdown"):
                sc = str(enriched.get("store_code") or "")
                enriched["category_breakdown"] = build_category_breakdown(
                    sc, enriched["leads"], enriched["orders_count"], enriched["sales_amount"]
                )
            rows.append(enriched)
    else:
        rows = _build_from_incentives(period_key)

    if zone:
        rows = [r for r in rows if r.get("region") == zone]
    if performance_status:
        rows = [r for r in rows if r.get("performance_status") == performance_status]

    rows.sort(key=lambda x: float(x.get("target_achievement_percentage") or 0), reverse=True)
    return rows


def get_store_category_breakdown(
    store_code: str,
    period_key: str | None = None,
) -> dict:
    period_key = period_key or _current_period()
    rows = list_store_conversions(period_key=period_key)
    store_row = next(
        (r for r in rows if str(r.get("store_code")) == str(store_code)), None
    )
    if not store_row:
        raise HTTPException(status_code=404, detail="Store conversion data not found")

    categories = store_row.get("category_breakdown") or build_category_breakdown(
        store_code,
        store_row.get("leads", 0),
        store_row.get("orders_count", 0),
        store_row.get("sales_amount", 0.0),
    )
    top_cat = max(categories, key=lambda c: c["converted"]) if categories else None
    return {
        "store_code": store_code,
        "store_name": store_row.get("store_name", ""),
        "city": store_row.get("city", ""),
        "period_key": period_key,
        "total_leads": store_row.get("leads", 0),
        "total_converted": store_row.get("orders_count", 0),
        "total_conversion_pct": store_row.get("order_conversion_percentage", 0),
        "top_category": top_cat.get("category") if top_cat else None,
        "categories": sorted(categories, key=lambda c: c["converted"], reverse=True),
    }


def get_conversion_summary(period_key: str | None = None) -> dict:
    rows = list_store_conversions(period_key=period_key)
    period_key = period_key or _current_period()

    total_target = sum(float(r.get("target_amount") or 0) for r in rows)
    total_sales = sum(float(r.get("sales_amount") or 0) for r in rows)
    total_orders = sum(int(r.get("orders_count") or 0) for r in rows)
    total_leads = sum(int(r.get("leads") or 0) for r in rows)
    total_footfall = sum(int(r.get("footfall") or 0) for r in rows)

    return {
        "period_key": period_key,
        "store_count": len(rows),
        "total_target_amount": round(total_target, 2),
        "total_sales_amount": round(total_sales, 2),
        "total_shortfall_amount": round(max(total_target - total_sales, 0), 2),
        "overall_target_achievement_percentage": _pct(total_sales, total_target),
        "total_orders": total_orders,
        "total_leads": total_leads,
        "total_footfall": total_footfall,
        "overall_lead_conversion_percentage": _pct(total_leads, total_footfall),
        "overall_order_conversion_percentage": _pct(total_orders, total_leads),
        "average_order_value": round(total_sales / total_orders, 2) if total_orders else _AOV,
        "excellent_store_count": sum(1 for r in rows if r.get("performance_status") == "excellent"),
        "critical_store_count": sum(1 for r in rows if r.get("performance_status") == "critical"),
        "top_store": rows[0] if rows else None,
        "lowest_store": rows[-1] if rows else None,
    }


def get_region_summary(period_key: str | None = None) -> list[dict]:
    rows = list_store_conversions(period_key=period_key)

    grouped: dict[str, dict] = defaultdict(lambda: {
        "store_count": 0, "target_amount": 0.0, "sales_amount": 0.0,
        "orders_count": 0, "leads": 0, "footfall": 0,
    })
    for r in rows:
        region = r.get("region") or "Unknown"
        grouped[region]["store_count"] += 1
        grouped[region]["target_amount"] += float(r.get("target_amount") or 0)
        grouped[region]["sales_amount"] += float(r.get("sales_amount") or 0)
        grouped[region]["orders_count"] += int(r.get("orders_count") or 0)
        grouped[region]["leads"] += int(r.get("leads") or 0)
        grouped[region]["footfall"] += int(r.get("footfall") or 0)

    result = []
    for region, v in grouped.items():
        result.append({
            "zone": region,
            "name": region,
            "store_count": v["store_count"],
            "target_amount": round(v["target_amount"], 2),
            "sales_amount": round(v["sales_amount"], 2),
            "orders_count": v["orders_count"],
            "leads": v["leads"],
            "footfall": v["footfall"],
            "target_achievement_percentage": _pct(v["sales_amount"], v["target_amount"]),
            "lead_conversion_percentage": _pct(v["leads"], v["footfall"]),
            "order_conversion_percentage": _pct(v["orders_count"], v["leads"]),
            "average_order_value": round(v["sales_amount"] / v["orders_count"], 2) if v["orders_count"] else _AOV,
        })

    result.sort(key=lambda x: float(x.get("target_achievement_percentage") or 0), reverse=True)
    return result


def create_store_conversion(payload: dict) -> dict:
    period_key = payload.get("period_key")
    store_code = str(payload.get("store_code") or "")
    stores_list = read_json("stores.json")
    store_info = next((s for s in stores_list if str(s.get("store_code")) == store_code), None)
    if not store_info:
        raise HTTPException(status_code=404, detail="Store not found")

    rows = read_json("store_conversions.json")
    if any(r.get("period_key") == period_key and str(r.get("store_code")) == store_code for r in rows):
        raise HTTPException(status_code=400, detail="Conversion record already exists for this store and period")

    record = _enrich({
        "id": f"conversion-{store_code}-{period_key}",
        "period_key": period_key,
        "store_code": store_code,
        "store_name": store_info.get("store_name", ""),
        "city": store_info.get("city", ""),
        "region": store_info.get("region", ""),
        "footfall": int(payload.get("footfall") or 0),
        "leads": int(payload.get("leads") or 0),
        "orders_count": int(payload.get("orders_count") or 0),
        "sales_amount": float(payload.get("sales_amount") or 0),
        "target_amount": float(payload.get("target_amount") or 0),
        "status": payload.get("status") or "in_progress",
        "remarks": payload.get("remarks"),
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    })
    rows.append(record)
    write_json("store_conversions.json", rows)
    return record


def update_store_conversion(conversion_id: str, payload: dict) -> dict:
    rows = read_json("store_conversions.json")
    idx = next((i for i, r in enumerate(rows) if r.get("id") == conversion_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Store conversion record not found")

    updated = _enrich({**rows[idx], **{k: v for k, v in payload.items() if v is not None}, "updated_at": _now_iso()})
    rows[idx] = updated
    write_json("store_conversions.json", rows)
    return updated
