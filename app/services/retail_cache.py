"""Lightweight precomputed JSON cache for heavy M4 retail analytics endpoints.

Cache entries are keyed by a dataset fingerprint (row count + min/max invoice_ts)
so stale caches are never served if the underlying database changes.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import RetailTransaction

DEFAULT_CACHE_PATH = Path(__file__).resolve().parents[2] / "data" / "cache" / "retail_m4_cache.json"


def cache_path() -> Path:
    override = os.getenv("RETAIL_ANALYTICS_CACHE_PATH")
    return Path(override) if override else DEFAULT_CACHE_PATH


def dataset_fingerprint(db: Session) -> str:
    row = db.execute(
        select(
            func.count().label("cnt"),
            func.min(RetailTransaction.invoice_ts).label("min_ts"),
            func.max(RetailTransaction.invoice_ts).label("max_ts"),
        )
    ).one()
    return f"{int(row.cnt or 0)}|{row.min_ts}|{row.max_ts}"


def _read_cache(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_cache(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, default=str), encoding="utf-8")


def get_or_compute(
    db: Session,
    key: str,
    compute_fn: Callable[[], dict[str, Any]],
    *,
    refresh: bool = False,
) -> dict[str, Any]:
    fp = dataset_fingerprint(db)
    path = cache_path()
    store = _read_cache(path)
    if not refresh and store.get("fingerprint") == fp:
        cached = store.get("entries", {}).get(key)
        if isinstance(cached, dict):
            return cached

    result = compute_fn()
    if store.get("fingerprint") != fp:
        store = {"fingerprint": fp, "entries": {}}
    store.setdefault("entries", {})[key] = result
    _write_cache(path, store)
    return result
