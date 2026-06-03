from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status

from app.core.json_store import read_json, write_json


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _stores() -> list[dict]:
    return read_json("stores")


def _save(stores: list[dict]) -> None:
    write_json("stores", stores)


def get_all_stores(active_only: bool = True) -> list[dict]:
    stores = _stores()
    if active_only:
        return [s for s in stores if s.get("status") == "active"]
    return stores


def get_store_by_id(store_id: str) -> dict:
    stores = _stores()
    store = next((s for s in stores if s["id"] == store_id), None)
    if not store:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Store '{store_id}' not found")
    return store


def get_store_by_code(store_code: str) -> dict:
    stores = _stores()
    store = next((s for s in stores if s.get("store_code") == store_code), None)
    if not store:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Store code '{store_code}' not found")
    return store


def create_store(payload: dict) -> dict:
    stores = _stores()
    store_code = payload.get("store_code", "")
    if any(s.get("store_code") == store_code for s in stores):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Store code '{store_code}' already exists")
    store_id = f"store-{store_code}"
    now = _now()
    new_store = {
        "id": store_id,
        **payload,
        "geofence_radius_meters": payload.get("geofence_radius_meters", 200),
        "status": payload.get("status", "active"),
        "created_at": now,
        "updated_at": now,
    }
    stores.append(new_store)
    _save(stores)
    return new_store


def update_store(store_id: str, updates: dict) -> dict:
    stores = _stores()
    for i, store in enumerate(stores):
        if store["id"] == store_id:
            stores[i] = {**store, **{k: v for k, v in updates.items() if v is not None}, "updated_at": _now()}
            _save(stores)
            return stores[i]
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Store '{store_id}' not found")


def deactivate_store(store_id: str) -> dict:
    return update_store(store_id, {"status": "inactive"})


def validate_coordinates(latitude: Optional[float], longitude: Optional[float]) -> bool:
    if latitude is None or longitude is None:
        return False
    return -90 <= latitude <= 90 and -180 <= longitude <= 180


def import_stores(patches: dict[str, dict], new_stores: list[dict]) -> dict:
    """
    Enrich existing stores with coordinate patches and append new stores.
    patches: {store_id: {latitude, longitude, geofence_radius_meters, coordinate_confidence}}
    new_stores: list of complete store dicts to append if not already present
    Returns summary of changes.
    """
    stores = _stores()
    updated = 0
    now = _now()

    for store in stores:
        sid = store["id"]
        if sid in patches:
            patch = patches[sid]
            store.update(patch)
            store["updated_at"] = now
            updated += 1

    existing_ids = {s["id"] for s in stores}
    added = 0
    for ns in new_stores:
        if ns["id"] not in existing_ids:
            stores.append({**ns, "created_at": now, "updated_at": now})
            added += 1

    _save(stores)
    return {"updated": updated, "added": added, "total": len(stores)}
