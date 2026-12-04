"""Optional verification caches, kept in the machine-local layout nodes github-cache and link-cache."""
import json

import private_inventory as storage

# layout.json addresses of the machine-local verification caches
GH_CACHE_PATH = "github-cache"
L0_CACHE_PATH = "link-cache"


def _decode(payload):
    try:
        cache = json.loads(payload) if payload.strip() else {}
    except (ValueError, UnicodeError) as exc:
        raise storage.InventoryError("private verification cache is malformed; preserve and repair it") from exc
    if not isinstance(cache, dict):
        raise storage.InventoryError("private verification cache must be an object")
    return cache


def load_cache(address, *, enabled=True):
    """An explicit disabled cache neither reads nor resolves persistent storage."""
    if enabled is False:
        return None, {}
    destination = storage.resolve_destination(address)
    try:
        payload = destination.path.read_text(encoding="utf-8") if destination.path.exists() else ""
    except (OSError, UnicodeError) as exc:
        raise storage.InventoryError("private verification cache is unreadable") from exc
    return destination, _decode(payload)


def prepare_write(address, destination, *, enabled=True):
    """Preflight enabled persistence before observations; disabled mode performs no I/O."""
    if enabled is False:
        return None
    def preserve(previous):
        _decode(previous)
        return previous or "{}\n"
    return storage.update_text(preserve, address, destination)


def save_entries(address, entries, destination, *, enabled=True):
    """Merge enabled persistence; only an explicit disabled policy skips the write."""
    if enabled is False:
        return None
    def merge(previous):
        cache = _decode(previous)
        cache.update(entries)
        return json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return storage.update_text(merge, address, destination)
