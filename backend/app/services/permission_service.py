from __future__ import annotations

from app.core.json_store import read_json, write_json
from app.core.exceptions import AppException


def get_permissions_for_role(role_key: str) -> list[str]:
    role_perms = read_json("role_permissions")
    for entry in role_perms:
        if entry.get("role_key") == role_key:
            return entry.get("permissions", [])
    return []


def get_permissions_for_user(user: dict) -> list[str]:
    role_key = user.get("role", "STAFF")
    role_perms = set(get_permissions_for_role(role_key))

    uid = user.get("id", "")
    user_overrides = read_json("user_permissions")
    for entry in user_overrides:
        if entry.get("user_id") == uid:
            granted = set(entry.get("granted", []))
            revoked = set(entry.get("revoked", []))
            role_perms = (role_perms | granted) - revoked
            break

    return sorted(role_perms)


def user_has_permission(user: dict, permission_key: str) -> bool:
    permissions = get_permissions_for_user(user)
    if "*" in permissions:
        return True
    if permission_key in permissions:
        return True
    # Check wildcard prefix: "employees:*" covers "employees:read"
    resource = permission_key.split(":")[0]
    if f"{resource}:*" in permissions:
        return True
    return False


def assert_permission(user: dict, permission_key: str) -> None:
    if not user_has_permission(user, permission_key):
        raise AppException(status_code=403, message=f"Permission denied: {permission_key}")


# ── Admin CRUD ────────────────────────────────────────────────────────────────

def list_roles() -> list[dict]:
    return read_json("roles")


def list_permissions() -> list[dict]:
    return read_json("permissions")


def list_role_permissions() -> list[dict]:
    return read_json("role_permissions")


def get_role_permissions(role_key: str) -> dict | None:
    for entry in read_json("role_permissions"):
        if entry.get("role_key") == role_key:
            return entry
    return None


def update_role_permissions(role_key: str, permissions: list[str]) -> dict:
    data = read_json("role_permissions")
    for entry in data:
        if entry.get("role_key") == role_key:
            entry["permissions"] = permissions
            write_json("role_permissions", data)
            return entry
    raise AppException(status_code=404, message=f"Role not found: {role_key}")


def get_user_permissions(user_id: str) -> dict:
    for entry in read_json("user_permissions"):
        if entry.get("user_id") == user_id:
            return entry
    return {"user_id": user_id, "granted": [], "revoked": []}


def update_user_permissions(
    user_id: str,
    granted: list[str],
    revoked: list[str],
) -> dict:
    data = read_json("user_permissions")
    for entry in data:
        if entry.get("user_id") == user_id:
            entry["granted"] = granted
            entry["revoked"] = revoked
            write_json("user_permissions", data)
            return entry
    new_entry = {"user_id": user_id, "granted": granted, "revoked": revoked}
    data.append(new_entry)
    write_json("user_permissions", data)
    return new_entry
