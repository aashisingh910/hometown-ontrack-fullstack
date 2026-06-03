from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.json_store import read_json

router = APIRouter(tags=["Admin Targets"])

_DATA_FILE = "monthly_targets_may_2026.json"


def _safe_str(v) -> str:
    return str(v) if v is not None else ""


@router.get("/admin/targets/stores")
def admin_store_targets(_=Depends(get_current_admin)):
    rows = read_json(_DATA_FILE)

    store_target: dict[str, int] = defaultdict(int)
    store_achieved: dict[str, int] = defaultdict(int)
    store_name_map: dict[str, str] = {}

    for r in rows:
        sc = _safe_str(r.get("store_code"))
        if not sc:
            continue
        store_name_map.setdefault(sc, r.get("store_name") or sc)
        store_target[sc] += int(r.get("monthly_target_rupees") or 0)
        store_achieved[sc] += int(r.get("achieved_rupees") or 0)

    result = []
    for sc, name in store_name_map.items():
        tgt = store_target[sc]
        achv = store_achieved[sc]
        pct = round((achv / tgt) * 100) if tgt else 0
        result.append({
            "id": sc,
            "scope": name,
            "target": tgt,
            "achievement": achv,
            "pct": pct,
        })

    result.sort(key=lambda x: x["scope"])
    return result


@router.get("/admin/targets/store/{store_code}/employees")
def admin_store_employee_targets(store_code: str, _=Depends(get_current_admin)):
    rows = read_json(_DATA_FILE)

    result = []
    for r in rows:
        if _safe_str(r.get("store_code")) != store_code:
            continue
        tgt_lakh = float(r.get("monthly_target_lakh") or 0)
        achv_rupees = int(r.get("achieved_rupees") or 0)
        achv_lakh = round(achv_rupees / 100000, 1)
        pct = round((achv_lakh / tgt_lakh) * 100) if tgt_lakh else 0
        result.append({
            "id": _safe_str(r.get("staff_id") or r.get("employee_code")),
            "name": r.get("staff_name") or "",
            "department": r.get("department") or "",
            "designation": r.get("designation") or "",
            "target": round(tgt_lakh, 1),
            "achievement": achv_lakh,
            "pct": pct,
        })

    result.sort(key=lambda x: x["name"])
    return result
