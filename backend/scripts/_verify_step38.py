import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app
from app.services.manager_service import get_all_managers
from app.services.store_service import get_all_stores

managers = get_all_managers()
stores = get_all_stores(active_only=False)

print(f"App import OK")
print(f"Managers: {len(managers)}, Stores: {len(stores)}")

for m in managers:
    print(f"  {m['id']:15s} | {m['full_name']:30s} | {m['email']:45s} | zone={m.get('zone')} | store={m.get('store_id')}")

print()
# verify store-6500 has manager
s = next((s for s in stores if s["id"] == "store-6500"), None)
print(f"store-6500 manager: {s.get('manager_id')} / {s.get('manager_name')}")

# verify store-6144 has coords
s2 = next((s for s in stores if s["id"] == "store-6144"), None)
print(f"store-6144 coords: lat={s2.get('latitude')}, lng={s2.get('longitude')}, conf={s2.get('coordinate_confidence')}")
