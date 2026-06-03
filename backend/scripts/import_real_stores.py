"""
Run from backend/ directory:
    $env:PYTHONPATH = "."; .\venv\Scripts\python.exe scripts/import_real_stores.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.seed.real_stores_seed import COORDINATE_PATCHES, NEW_STORES
from app.services.store_service import import_stores, get_all_stores

if __name__ == "__main__":
    result = import_stores(COORDINATE_PATCHES, NEW_STORES)
    print(f"Import complete: {result}")

    stores = get_all_stores(active_only=False)
    print(f"\nAll {len(stores)} stores after import:")
    for s in stores:
        lat = s.get("latitude")
        lng = s.get("longitude")
        conf = s.get("coordinate_confidence", "—")
        coord_str = f"{lat}, {lng}" if lat is not None else "NO COORDS"
        print(f"  [{s['id']:15s}] {s['store_name'][:45]:45s} | {coord_str} | {conf}")
