"""Guards for migrations and integration tests that must not touch runtime data."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import tempfile

from sqlalchemy.engine import make_url

from app.config import settings

RUNTIME_DATABASE = (Path(settings.BASE_DIR) / "smart_retail.db").resolve()
RUNTIME_FACE_PICKLE = (Path(settings.MODEL_DIR) / "face_db.pkl").resolve()


def artifact_snapshot() -> dict[Path, str]:
    """Return SHA-256 hashes without opening artifacts as model data."""
    result: dict[Path, str] = {}
    for path in (RUNTIME_DATABASE, RUNTIME_FACE_PICKLE):
        if path.exists():
            result[path] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def assert_artifacts_unchanged(snapshot: dict[Path, str]) -> None:
    current = artifact_snapshot()
    if current != snapshot:
        raise RuntimeError("Preserved runtime artifacts changed; refusing database operation.")


def sqlite_target_path(database_url: str) -> Path | None:
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite") or url.database in (None, "", ":memory:"):
        return None
    return Path(url.database).expanduser().resolve()


def assert_migration_target(database_url: str, *, require_disposable: bool) -> Path | None:
    """Reject the default runtime store and non-disposable SQLite test targets."""
    if not database_url:
        raise RuntimeError("An explicit database URL is required for migrations.")
    target = sqlite_target_path(database_url)
    if target is None:
        return None
    if target == RUNTIME_DATABASE:
        raise RuntimeError("Refusing to migrate the preserved smart_retail.db runtime database.")
    if require_disposable:
        temporary_roots = {Path(tempfile.gettempdir()).resolve(), Path("/private/tmp").resolve()}
        if not any(root == target.parent for root in temporary_roots) or not target.name.startswith("smart-retail-m1-"):
            raise RuntimeError("Disposable SQLite migrations must target /private/tmp/smart-retail-m1-*.")
    return target
