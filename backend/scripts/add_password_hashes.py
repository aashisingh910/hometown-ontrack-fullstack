"""
Adds password_hash to all users in users.json and inserts the ADMIN user at the top.
Safe to run multiple times — skips users that already have password_hash.
"""
import json
from pathlib import Path

USERS_FILE = Path(__file__).resolve().parent.parent / "storage" / "users.json"

ADMIN_HASH    = "$2b$12$3WWjSp4jTF2hgcBFYUIpGusC45cAP7I6WeO2bP/l/IJ.kc/q7eLqi"
MANAGER_HASH  = "$2b$12$JhXY/I8gDN3vg36MKVAsAu.YafAmkKK3aa20gQjZGyHtZwPZ7swxG"
STAFF_HASH    = "$2b$12$o9MjX.M6d454XX13Ew3dNu9uJIT.ZWYIJY8Jxsx/RSJJpV5TgaN.2"

ADMIN_USER = {
    "id": "admin-hometown-001",
    "employee_code": "ADMIN-001",
    "full_name": "HomeTown Admin",
    "email": "admin@hometown.in",
    "password_hash": ADMIN_HASH,
    "role": "ADMIN",
    "status": "active",
    "is_active": True,
    "department": "ADMIN",
    "designation": "System Admin",
    "store_id": None,
    "store_code": None,
    "store_name": None,
    "must_change_password": False,
}

users = json.loads(USERS_FILE.read_text(encoding="utf-8"))

# Insert ADMIN only if not already present
admin_exists = any(u.get("id") == "admin-hometown-001" for u in users)
if not admin_exists:
    users.insert(0, ADMIN_USER)
    print("Inserted ADMIN user.")
else:
    print("ADMIN user already present — skipping insert.")

added = 0
for user in users:
    if "password_hash" in user:
        continue
    role = str(user.get("role", "")).upper()
    if role == "ADMIN":
        user["password_hash"] = ADMIN_HASH
    elif role == "MANAGER":
        user["password_hash"] = MANAGER_HASH
    else:
        user["password_hash"] = STAFF_HASH
    added += 1

USERS_FILE.write_text(json.dumps(users, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Added password_hash to {added} users. Total users: {len(users)}.")
