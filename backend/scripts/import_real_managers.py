"""
Upserts real manager data into users.json and builds manager_store_mapping.json.

Run from backend/ directory:
    $env:PYTHONPATH = "."; .\\venv\\Scripts\\python.exe scripts/import_real_managers.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.seed.real_managers_seed import REAL_MANAGERS
from app.services.manager_service import import_managers, get_all_managers

if __name__ == "__main__":
    result = import_managers(REAL_MANAGERS)

    print(f"Imported/updated : {result['imported_count']}")
    print(f"Skipped          : {result['skipped_count']}")
    print(f"Errors           : {result['error_count']}")

    if result["errors"]:
        print("\nErrors:")
        for e in result["errors"]:
            print(f"  {e}")

    managers = get_all_managers()
    print(f"\nAll {len(managers)} managers in users.json:")
    for m in managers:
        print(f"  [{m['id']:15s}] {m['full_name']:30s} | {m['email']:45s} | zone={m.get('zone','?')} | store={m.get('store_id','?')}")
