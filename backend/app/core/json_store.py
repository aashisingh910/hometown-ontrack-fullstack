from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage"

STORAGE_DIR.mkdir(exist_ok=True)


JsonDict = dict[str, Any]
JsonList = list[JsonDict]


def now_iso() -> str:
    return datetime.utcnow().isoformat()


def generate_id(prefix: str | None = None) -> str:
    raw_id = str(uuid4())
    if prefix:
        return f"{prefix}-{raw_id}"
    return raw_id


def get_file_path(filename: str) -> Path:
    if not filename.endswith(".json"):
        filename = f"{filename}.json"
    return STORAGE_DIR / filename


def ensure_json_file(filename: str) -> Path:
    path = get_file_path(filename)
    if not path.exists():
        path.write_text("[]", encoding="utf-8")
        return path
    try:
        content = path.read_text(encoding="utf-8").strip()
    except UnicodeDecodeError:
        # File saved with non-UTF-8 encoding (e.g. cp1252 on Windows) — re-encode it
        content = path.read_text(encoding="cp1252").strip()
        path.write_text(content, encoding="utf-8")
    if not content:
        path.write_text("[]", encoding="utf-8")
    return path


def read_json(filename: str) -> JsonList:
    path = ensure_json_file(filename)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
        return []
    except json.JSONDecodeError:
        broken_backup = path.with_suffix(".broken.json")
        broken_backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        path.write_text("[]", encoding="utf-8")
        return []


def write_json(filename: str, data: JsonList) -> None:
    path = ensure_json_file(filename)
    safe_data = deepcopy(data)
    path.write_text(
        json.dumps(safe_data, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )


def find_item_by_id(filename: str, item_id: str) -> JsonDict | None:
    items = read_json(filename)
    for item in items:
        if str(item.get("id")) == str(item_id):
            return item
    return None


def filter_items(
    filename: str,
    predicate: Callable[[JsonDict], bool],
) -> JsonList:
    items = read_json(filename)
    return [item for item in items if predicate(item)]


def append_item(
    filename: str,
    item: JsonDict,
    id_prefix: str | None = None,
) -> JsonDict:
    items = read_json(filename)
    new_item = deepcopy(item)
    if not new_item.get("id"):
        new_item["id"] = generate_id(id_prefix)
    current_time = now_iso()
    if not new_item.get("created_at"):
        new_item["created_at"] = current_time
    new_item["updated_at"] = current_time
    items.insert(0, new_item)
    write_json(filename, items)
    return new_item


def update_item(
    filename: str,
    item_id: str,
    updates: JsonDict,
) -> JsonDict | None:
    items = read_json(filename)
    updated_item: JsonDict | None = None
    for index, item in enumerate(items):
        if str(item.get("id")) == str(item_id):
            merged = {**item, **updates, "updated_at": now_iso()}
            items[index] = merged
            updated_item = merged
            break
    if updated_item is None:
        return None
    write_json(filename, items)
    return updated_item


def delete_item(filename: str, item_id: str) -> bool:
    items = read_json(filename)
    before_count = len(items)
    items = [item for item in items if str(item.get("id")) != str(item_id)]
    if len(items) == before_count:
        return False
    write_json(filename, items)
    return True


def upsert_item(
    filename: str,
    match_key: str,
    match_value: Any,
    item: JsonDict,
    id_prefix: str | None = None,
) -> JsonDict:
    items = read_json(filename)
    current_time = now_iso()
    for index, existing_item in enumerate(items):
        if existing_item.get(match_key) == match_value:
            updated = {**existing_item, **item, "updated_at": current_time}
            items[index] = updated
            write_json(filename, items)
            return updated
    new_item = deepcopy(item)
    if not new_item.get("id"):
        new_item["id"] = generate_id(id_prefix)
    if not new_item.get("created_at"):
        new_item["created_at"] = current_time
    new_item["updated_at"] = current_time
    items.insert(0, new_item)
    write_json(filename, items)
    return new_item


def bulk_upsert_items(
    filename: str,
    match_key: str,
    new_items: JsonList,
    id_prefix: str | None = None,
) -> JsonList:
    result: JsonList = []
    for item in new_items:
        if match_key not in item:
            continue
        saved = upsert_item(
            filename=filename,
            match_key=match_key,
            match_value=item[match_key],
            item=item,
            id_prefix=id_prefix,
        )
        result.append(saved)
    return result


def clear_file(filename: str) -> None:
    write_json(filename, [])


def count_items(
    filename: str,
    predicate: Callable[[JsonDict], bool] | None = None,
) -> int:
    items = read_json(filename)
    if predicate is None:
        return len(items)
    return len([item for item in items if predicate(item)])


def update_many(
    filename: str,
    predicate: Callable[[JsonDict], bool],
    update_fn: Callable[[JsonDict], JsonDict],
) -> JsonList:
    items = read_json(filename)
    updated_items: JsonList = []
    for index, item in enumerate(items):
        if predicate(item):
            updated = update_fn(deepcopy(item))
            updated["updated_at"] = now_iso()
            items[index] = updated
            updated_items.append(updated)
    write_json(filename, items)
    return updated_items
