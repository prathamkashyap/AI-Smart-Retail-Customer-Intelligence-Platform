from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from app.database import make_engine
from app.database_safety import artifact_snapshot, assert_artifacts_unchanged


ROOT = Path(__file__).resolve().parents[1]
MIGRATE = ROOT / "scripts" / "migrate.py"


def _disposable_database() -> tuple[Path, str]:
    descriptor, name = tempfile.mkstemp(prefix="smart-retail-m1-migration-test-", dir=tempfile.gettempdir())
    os.close(descriptor)
    path = Path(name)
    return path, f"sqlite:///{path}"


def _migrate(url: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(MIGRATE), "--database-url", url, "--disposable"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def _create_legacy_database(url: str) -> None:
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE customers (id INTEGER PRIMARY KEY, customer_code VARCHAR(50) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL, created_at DATETIME)"))
        connection.execute(text("CREATE TABLE customer_visits (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id), customer_code VARCHAR(50) NOT NULL, visit_time DATETIME, confidence FLOAT, status VARCHAR(20))"))
        connection.execute(text("CREATE TABLE reviews (id INTEGER PRIMARY KEY, text TEXT NOT NULL, sentiment VARCHAR(20), confidence FLOAT, created_at DATETIME)"))
        connection.execute(text("CREATE TABLE chat_logs (id INTEGER PRIMARY KEY, user_message TEXT NOT NULL, bot_response TEXT NOT NULL, intent VARCHAR(50), confidence FLOAT, created_at DATETIME)"))
        connection.execute(text("CREATE TABLE predictions (id INTEGER PRIMARY KEY, prediction_type VARCHAR(50), category VARCHAR(100), confidence FLOAT, created_at DATETIME)"))
        connection.execute(text("INSERT INTO customers (id, customer_code, name, created_at) VALUES (1, 'SAFE-01', 'Synthetic Fixture', '2026-01-01T00:00:00+00:00')"))
        connection.execute(text("INSERT INTO customer_visits (customer_id, customer_code, visit_time, confidence, status) VALUES (1, 'SAFE-01', '2026-01-01T00:00:00+00:00', 1.0, 'Known')"))
        connection.execute(text("INSERT INTO reviews (text, sentiment, confidence, created_at) VALUES ('synthetic', 'Positive', 0.9, '2026-01-01T00:00:00+00:00')"))
        connection.execute(text("INSERT INTO chat_logs (user_message, bot_response, intent, confidence, created_at) VALUES ('synthetic', 'synthetic', 'greeting', 0.9, '2026-01-01T00:00:00+00:00')"))
        connection.execute(text("INSERT INTO predictions (prediction_type, category, confidence, created_at) VALUES ('product_classification', 'Shoes', 0.9, '2026-01-01T00:00:00+00:00')"))
    engine.dispose()


def test_fresh_migration_is_repeatable_and_preserves_runtime_artifacts():
    snapshot = artifact_snapshot()
    path, url = _disposable_database()
    try:
        assert _migrate(url).returncode == 0
        assert _migrate(url).returncode == 0
        engine = create_engine(url)
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261201_01"
        engine.dispose()
    finally:
        path.unlink(missing_ok=True)
        assert_artifacts_unchanged(snapshot)


def test_compatible_legacy_database_is_adopted_without_losing_rows():
    snapshot = artifact_snapshot()
    path, url = _disposable_database()
    try:
        _create_legacy_database(url)
        completed = _migrate(url)
        assert completed.returncode == 0, completed.stderr
        engine = make_engine(url)
        with engine.connect() as connection:
            assert connection.execute(text("SELECT customer_code FROM customers")).scalar_one() == "SAFE-01"
            assert connection.execute(text("SELECT source FROM customers")).scalar_one() == "operator"
            assert connection.execute(text("SELECT COUNT(*) FROM customer_visits")).scalar_one() == 1
            assert connection.execute(text("SELECT model_component FROM predictions")).scalar_one() is None
            assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(text("INSERT INTO customer_visits (customer_id, customer_code, visit_time, confidence, status, source) VALUES (999, 'INVALID', '2026-01-01T00:00:00+00:00', 1.0, 'Known', 'test')"))
        engine.dispose()
    finally:
        path.unlink(missing_ok=True)
        assert_artifacts_unchanged(snapshot)


def test_incompatible_legacy_schema_is_rejected_without_stamping():
    snapshot = artifact_snapshot()
    path, url = _disposable_database()
    try:
        engine = create_engine(url)
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE customers (id INTEGER PRIMARY KEY)"))
        engine.dispose()
        completed = _migrate(url)
        assert completed.returncode != 0
        assert "Legacy schema is incompatible" in completed.stderr
        engine = create_engine(url)
        with engine.connect() as connection:
            assert connection.execute(text("SELECT COUNT(*) FROM alembic_version")).scalar_one() == 0
        engine.dispose()
    finally:
        path.unlink(missing_ok=True)
        assert_artifacts_unchanged(snapshot)
