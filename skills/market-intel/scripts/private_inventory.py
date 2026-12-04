"""Resolve companion destinations by layout address before inventory, cache or ledger writes.

Every destination comes from layout.json through fleet_guards.runtime: a companion node, or a
machine-local node under the local root. An explicit --out path must resolve outside this source
tree and Git metadata. An unresolved companion is an error; there is no in-repo fallback.
Repository visibility is not checked at runtime; commit-time hooks enforce PRIVATE publication.
"""
from __future__ import annotations

from dataclasses import dataclass
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
INVENTORY = "inventory"


class InventoryError(RuntimeError):
    """An expected destination or persistence failure, safe to report in the CLI."""


@dataclass(frozen=True)
class Destination:
    path: Path
    address: str
    params: tuple = ()
    requested_path: Path | None = None

    @property
    def where(self):
        """A short label for messages: the node address, never the private path."""
        return self.address


def _layout():
    from config_paths import layout
    try:
        return layout()
    except (OSError, ValueError, RuntimeError) as exc:
        raise InventoryError(str(exc)) from exc


def resolve_destination(address=INVENTORY, *, path=None, **params):
    """The file an address names, its parent created; an explicit path overrides the node."""
    try:
        if path is not None:
            lexical = Path(path).expanduser().absolute()
            target = lexical.resolve()
            if lexical.is_relative_to(ROOT) or target.is_relative_to(ROOT.resolve()):
                raise InventoryError("output cannot be stored inside the consumer source tree")
            if any(part.lower() == ".git" for part in target.parts):
                raise InventoryError("output cannot be stored inside Git metadata")
            if target.exists() and not target.is_file():
                raise InventoryError("output destination is not a file")
            return Destination(target, address, tuple(sorted(params.items())), lexical)
        target = _layout().write_path(address, **params)
        return Destination(Path(target), address, tuple(sorted(params.items())))
    except InventoryError:
        raise
    except (OSError, ValueError, RuntimeError) as exc:
        raise InventoryError("%s destination is inaccessible or invalid: %s" % (address, exc)) from exc


def write_snapshot(snapshot, destination=None):
    """Atomic replacement preserves an earlier snapshot on serialization/write failure."""
    try:
        payload = json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    except (TypeError, ValueError, UnicodeError) as exc:
        raise InventoryError("inventory serialization failed; previous snapshot was preserved") from exc
    return write_text(payload, INVENTORY, destination)


def write_text(payload, address, destination=None, **params):
    """Atomically publish UTF-8 text; retain unpublished temporaries after failure."""
    return _publish(payload, _revalidate(address, destination, params))


def _publish(payload, current):
    """Replace ``current.path`` (already checked by the caller) through a staged file."""
    temporary = None
    try:
        current.path.parent.mkdir(parents=True, exist_ok=True)
        import uuid
        # The candidate sits beside its destination (same volume, *.tmp is never versioned).
        temporary = current.path.with_name(current.path.name + "." + uuid.uuid4().hex + ".tmp")
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1:
                raise InventoryError("inventory temporary must be a single-link regular file")
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, current.path)
        temporary = None
    except (OSError, UnicodeError) as exc:
        raise InventoryError("inventory persistence failed; previous snapshot was preserved") from exc
    finally:
        if temporary is not None:
            # The unpublished candidate is kept for recovery review, not deleted.
            print(f"inventory temporary cleanup refused after publication failure; "
                  f"unpublished candidate retained (created at {temporary})", file=sys.stderr)
    return current


def _revalidate(address, destination, params=None):
    params = dict(params or {})
    kwargs = {"path": destination.requested_path} if destination is not None and destination.requested_path is not None else {}
    current = resolve_destination(address, **kwargs, **params)
    if destination is not None and current != destination:
        raise InventoryError("inventory destination changed during refresh; retry after checking the companion")
    return current


def _update_lock_path(destination):
    """One machine-local lock (the layout's locks node) per destination file."""
    key = hashlib.sha256(os.path.normcase(str(destination.path)).encode("utf-8")).hexdigest()
    try:
        return Path(_layout().write_path("locks", lock=key))
    except (OSError, ValueError, RuntimeError) as exc:
        raise InventoryError("lock destination is inaccessible or invalid: %s" % exc) from exc


@contextmanager
def _exclusive_update(destination, timeout=10):
    """An exclusive lock file serializes cooperating processes; stale locks fail closed."""
    lock = _update_lock_path(destination)
    lock.parent.mkdir(parents=True, exist_ok=True)
    descriptor = None
    directory = None
    transaction_failed = False
    deadline = time.monotonic() + timeout
    try:
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        if os.name == "nt":
            flags |= os.O_TEMPORARY
        elif (not hasattr(os, "O_DIRECTORY")
              or any(operation not in os.supports_dir_fd for operation in (os.open, os.stat, os.unlink))
              or os.stat not in os.supports_follow_symlinks):
            raise InventoryError("private ledger requires anchored lock operations on this platform")
        destination.path.parent.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            directory = os.open(lock.parent, os.O_RDONLY | os.O_DIRECTORY)
        while descriptor is None:
            try:
                if directory is None:
                    descriptor = os.open(lock, flags, 0o600)
                else:
                    descriptor = os.open(lock.name, flags, 0o600, dir_fd=directory)
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise InventoryError("private ledger lock is busy; check active writers or recover a stale lock")
                time.sleep(0.025)
        yield
    except OSError as exc:
        transaction_failed = True
        raise InventoryError("private ledger lock failed; previous ledger was preserved") from exc
    except BaseException:
        transaction_failed = True
        raise
    finally:
        cleanup_error = None
        try:
            if descriptor is not None and directory is not None:
                owned = os.fstat(descriptor)
                current = os.stat(lock.name, dir_fd=directory, follow_symlinks=False)
                if (not stat.S_ISREG(current.st_mode)
                        or (owned.st_dev, owned.st_ino) != (current.st_dev, current.st_ino)):
                    raise InventoryError("private ledger lock identity changed")
                # The directory handle anchors cleanup across parent renames.
                # Cooperating writers must not replace the live lock entry itself.
                os.unlink(lock.name, dir_fd=directory)
        except (OSError, NotImplementedError, InventoryError) as exc:
            cleanup_error = exc
        finally:
            # Windows deletes the owned temporary lock when its descriptor closes.
            for handle in (descriptor, directory):
                if handle is not None:
                    try:
                        os.close(handle)
                    except OSError as exc:
                        if cleanup_error is None:
                            cleanup_error = exc
        if cleanup_error is not None:
            message = ("private ledger lock cleanup refused; owned lock may remain "
                       f"(created at {lock}); inspect the private companion")
            if transaction_failed:
                print(message, file=sys.stderr)
            else:
                raise InventoryError(message) from cleanup_error


def update_text(transform, address, destination=None, **params):
    """Check once, then lock the read/transform/atomic-write transaction."""
    current = _revalidate(address, destination, params)
    with _exclusive_update(current):
        try:
            previous = current.path.read_text(encoding="utf-8-sig") if current.path.exists() else ""
        except (OSError, UnicodeError) as exc:
            raise InventoryError("private ledger is unreadable; previous ledger was preserved") from exc
        return _publish(transform(previous), current)
