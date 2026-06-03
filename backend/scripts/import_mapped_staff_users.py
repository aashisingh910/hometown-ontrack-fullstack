import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.core.security import hash_password


STORAGE_DIR = ROOT_DIR / "storage"

USERS_FILE = STORAGE_DIR / "users.json"
STAFF_IMPORT_FILE = STORAGE_DIR / "staff_users_import_clean.json"


def read_json(path: Path):
    if not path.exists():
        return []

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        return data

    return []


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def remove_sensitive_plain_password(user: dict):
    user.pop("password", None)
    return user


def ensure_staff_password_hash(staff: dict):
    if staff.get("password_hash"):
        return staff

    raw_password = staff.get("password") or "staff@123"
    staff["password_hash"] = hash_password(raw_password)

    return staff


def main():
    existing_users = read_json(USERS_FILE)
    staff_users = read_json(STAFF_IMPORT_FILE)

    existing_ids = {user.get("id") for user in existing_users}
    existing_employee_codes = {
        str(user.get("employee_code"))
        for user in existing_users
        if user.get("employee_code")
    }
    existing_emails = {
        str(user.get("email")).strip().lower()
        for user in existing_users
        if user.get("email")
    }

    imported = []
    skipped = []

    for staff in staff_users:
        staff_id = staff.get("id")
        employee_code = str(staff.get("employee_code"))
        email = str(staff.get("email", "")).strip().lower()

        if staff_id in existing_ids:
            skipped.append(
                {
                    "id": staff_id,
                    "employee_code": employee_code,
                    "reason": "duplicate_id",
                }
            )
            continue

        if employee_code in existing_employee_codes:
            skipped.append(
                {
                    "id": staff_id,
                    "employee_code": employee_code,
                    "reason": "duplicate_employee_code",
                }
            )
            continue

        if email and email in existing_emails:
            skipped.append(
                {
                    "id": staff_id,
                    "employee_code": employee_code,
                    "email": email,
                    "reason": "duplicate_email",
                }
            )
            continue

        staff["role"] = "STAFF"
        staff["status"] = staff.get("status") or "active"

        ensure_staff_password_hash(staff)
        remove_sensitive_plain_password(staff)

        existing_users.append(staff)

        imported.append(
            {
                "id": staff_id,
                "employee_code": employee_code,
                "full_name": staff.get("full_name"),
                "store_code": staff.get("store_code"),
                "manager_id": staff.get("manager_id"),
            }
        )

        existing_ids.add(staff_id)
        existing_employee_codes.add(employee_code)

        if email:
            existing_emails.add(email)

    write_json(USERS_FILE, existing_users)

    print("Staff import complete")
    print("Imported:", len(imported))
    print("Skipped:", len(skipped))

    if skipped:
        print("Skipped records:")
        print(json.dumps(skipped[:30], indent=2))


if __name__ == "__main__":
    main()
