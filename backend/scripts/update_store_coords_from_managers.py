"""
Refines stores.json coordinates using the manager-verified data.
Also updates store-6500 (Ahmedabad) with manager-6501 info.
Also gives store-6144 (Raipur Pandri) its real coordinates from manager data.

Run from backend/ directory:
    $env:PYTHONPATH = "."; .\\venv\\Scripts\\python.exe scripts/update_store_coords_from_managers.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.json_store import read_json, write_json
from datetime import datetime, timezone

MANAGER_VERIFIED_COORDS = {
    "store-6068": {"latitude": 19.8776, "longitude": 75.3747, "coordinate_confidence": "manager_verified"},
    "store-6036": {"latitude": 20.2907, "longitude": 85.8382, "coordinate_confidence": "manager_verified"},
    "store-6098": {"latitude": 26.179,  "longitude": 91.762,  "coordinate_confidence": "manager_verified"},
    "store-6063": {"latitude": 19.9931, "longitude": 73.7646, "coordinate_confidence": "manager_verified"},
    "store-6500": {"latitude": 23.0507, "longitude": 72.5162, "coordinate_confidence": "manager_verified"},
    "store-6352": {"latitude": 22.5326, "longitude": 88.3447, "coordinate_confidence": "manager_verified"},
    "store-6357": {"latitude": 22.6154, "longitude": 88.4123, "coordinate_confidence": "manager_verified"},
    "store-6140": {"latitude": 26.8666, "longitude": 81.0092, "coordinate_confidence": "manager_verified"},
    "store-6343": {"latitude": 21.1371, "longitude": 79.0796, "coordinate_confidence": "manager_verified"},
    "store-6139": {"latitude": 25.6091, "longitude": 85.0675, "coordinate_confidence": "manager_verified"},
    "store-6150": {"latitude": 18.5195, "longitude": 73.9317, "coordinate_confidence": "manager_verified"},
    # store-6144: real coords provided by manager roster
    "store-6144": {"latitude": 21.2393, "longitude": 81.6807, "coordinate_confidence": "manager_verified"},
    "store-6346": {"latitude": 26.7241, "longitude": 88.3947, "coordinate_confidence": "manager_verified"},
    "store-6095": {"latitude": 17.7354, "longitude": 83.3189, "coordinate_confidence": "manager_verified"},
}

STORE_6500_MANAGER = {
    "manager_id": "manager-6501",
    "manager_name": "Surendra Chaudhary",
    "manager_email": "surendra.chaudhary@praxisretail.in",
}

if __name__ == "__main__":
    stores = read_json("stores")
    now = datetime.now(timezone.utc).isoformat()
    updated = 0

    for store in stores:
        sid = store["id"]
        if sid in MANAGER_VERIFIED_COORDS:
            store.update(MANAGER_VERIFIED_COORDS[sid])
            store["updated_at"] = now
            updated += 1
        if sid == "store-6500":
            store.update(STORE_6500_MANAGER)
            store["updated_at"] = now

    write_json("stores", stores)
    print(f"Updated {updated} stores with manager-verified coordinates")

    stores = read_json("stores")
    print(f"\nAll {len(stores)} stores — final state:")
    for s in stores:
        print(f"  [{s['id']:15s}] lat={s.get('latitude')}, lng={s.get('longitude')} | {s.get('coordinate_confidence','?')}")
