"""Real PostgreSQL acceptance coverage.

This module is intentionally opt-in: the caller must supply POSTGRES_TEST_URL
for a disposable database that was migrated explicitly before pytest starts.
It never uses the runtime SQLite database or the face-encoding artifact.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from secrets import token_hex
import os
import subprocess
import sys
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.database import Customer, CustomerVisit, PredictionLog, Review, canonical_payload_hash, configure_database, new_session, schema_revision
from app.database_safety import artifact_snapshot, assert_artifacts_unchanged, assert_migration_target
from app.main import app
from app.pipeline import pipeline
from app.services.nlp_service import nlp_service


POSTGRES_TEST_URL = os.environ.get("POSTGRES_TEST_URL")
if not POSTGRES_TEST_URL:
    pytest.skip("POSTGRES_TEST_URL is required for disposable PostgreSQL acceptance tests", allow_module_level=True)

assert make_url(POSTGRES_TEST_URL).get_backend_name() == "postgresql"
assert_migration_target(POSTGRES_TEST_URL, require_disposable=True)


@pytest.fixture(scope="session")
def postgres_engine():
    snapshot = artifact_snapshot()
    engine = configure_database(POSTGRES_TEST_URL)
    try:
        assert engine.dialect.name == "postgresql"
        assert schema_revision(engine) == "20261201_01"
        yield engine
    finally:
        engine.dispose()
        assert_artifacts_unchanged(snapshot)


@pytest.fixture(autouse=True)
def clean_postgres(postgres_engine):
    with postgres_engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE predictions, chat_logs, reviews, customer_visits, customers RESTART IDENTITY CASCADE"))
    yield
    with postgres_engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE predictions, chat_logs, reviews, customer_visits, customers RESTART IDENTITY CASCADE"))


@pytest.fixture
def operator_key(monkeypatch):
    key = token_hex(32)
    monkeypatch.setattr(settings, "API_KEY", SecretStr(key))
    return {"X-API-Key": key}


def test_postgresql_schema_revision_constraints_indexes_and_foreign_keys(postgres_engine):
    inspector = inspect(postgres_engine)
    assert {"customers", "customer_visits", "reviews", "chat_logs", "predictions", "alembic_version"} <= set(inspector.get_table_names())
    assert {"ix_customer_visits_customer_time", "ix_customer_visits_time"} <= {row["name"] for row in inspector.get_indexes("customer_visits")}
    assert any(row["referred_table"] == "customers" for row in inspector.get_foreign_keys("customer_visits"))

    with pytest.raises(IntegrityError):
        with new_session() as session, session.begin():
            session.add(CustomerVisit(customer_id=9999, customer_code="MISSING", confidence=1.0, status="Known"))
            session.flush()
    with pytest.raises(IntegrityError):
        with new_session() as session, session.begin():
            session.add(PredictionLog(prediction_type="sentiment_analysis", category="Positive", confidence=1.01))
            session.flush()


def test_postgresql_transaction_rollback_and_concurrent_idempotency():
    with pytest.raises(IntegrityError):
        with new_session() as session, session.begin():
            session.add(Review(text="rollback fixture", sentiment="Positive", confidence=0.9))
            session.add(PredictionLog(prediction_type="sentiment_analysis", category="Positive", confidence=-0.1))
            session.flush()
    with new_session() as session:
        assert session.query(Review).filter_by(text="rollback fixture").count() == 0

    code = "PG-RACE-01"
    key = "postgres-concurrent-idempotency-001"
    occurred_at = datetime(2026, 1, 1, tzinfo=UTC)
    fingerprint = canonical_payload_hash({"customer_code": code, "occurred_at": occurred_at.isoformat()})
    with new_session() as session, session.begin():
        session.add(Customer(customer_code=code, name="PostgreSQL race fixture", source="test"))
    barrier = Barrier(2)

    def insert_once() -> str:
        with new_session() as session:
            customer = session.query(Customer).filter_by(customer_code=code).one()
            barrier.wait(timeout=5)
            session.add(CustomerVisit(customer_id=customer.id, customer_code=code, visit_time=occurred_at, confidence=1.0, status="Known", source="test", idempotency_key=key, payload_hash=fingerprint))
            try:
                session.commit()
                return "created"
            except IntegrityError:
                session.rollback()
                persisted = session.query(CustomerVisit).filter_by(idempotency_key=key).one()
                assert persisted.payload_hash == fingerprint
                return "replay"

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(lambda _value: insert_once(), range(2)))
    assert sorted(outcomes) == ["created", "replay"]
    with new_session() as session:
        assert session.query(CustomerVisit).filter_by(idempotency_key=key).count() == 1


def test_postgresql_api_authorization_idempotency_anonymous_non_persistence_and_retired_routes(operator_key, monkeypatch):
    pipeline.initialize()
    monkeypatch.setattr(nlp_service, "analyze_sentiment", lambda *_args: {"text": "synthetic request", "sentiment": "Positive", "confidence": 0.9, "clean_tokens": ["synthetic"]})
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200
        assert client.get("/api/v1/dashboard/stats").status_code == 401
        assert client.post("/api/v1/customers", json={"customer_code": "PG-LOYAL-01", "name": "Operator fixture"}).status_code == 401
        assert client.post("/api/v1/customers", json={"customer_code": "PG-LOYAL-01", "name": "Operator fixture"}, headers=operator_key).status_code == 201

        request = {"occurred_at": "2026-01-01T12:00:00Z"}
        headers = {**operator_key, "Idempotency-Key": "postgres-api-idempotency-001"}
        created = client.post("/api/v1/customers/PG-LOYAL-01/check-ins", json=request, headers=headers)
        replay = client.post("/api/v1/customers/PG-LOYAL-01/check-ins", json=request, headers=headers)
        conflict = client.post("/api/v1/customers/PG-LOYAL-01/check-ins", json={"occurred_at": "2026-01-02T12:00:00Z"}, headers=headers)
        assert created.status_code == replay.status_code == 201
        assert replay.json()["id"] == created.json()["id"]
        assert replay.json()["idempotent_replay"] is True
        assert conflict.status_code == 409 and conflict.json()["code"] == "idempotency_conflict"

        assert client.post("/api/v1/analyze-sentiment", json={"text": "Anonymous fixture"}).status_code == 200
        with new_session() as session:
            assert session.query(Review).count() == 0
            assert session.query(PredictionLog).count() == 0
        assert client.post("/api/v1/analyze-sentiment", json={"text": "Operator fixture"}, headers=operator_key).status_code == 200
        with new_session() as session:
            assert session.query(Review).count() == 1
            assert session.query(PredictionLog).count() == 1

        for path in ("/recognize-face", "/api/v1/recognize-face", "/register-customer", "/api/v1/register-customer"):
            retired = client.post(path)
            assert retired.status_code == 410
            assert retired.json()["code"] == "retired_endpoint"


def test_postgresql_analytics_date_filtering_and_deterministic_pagination(operator_key):
    start = datetime(2026, 1, 1, tzinfo=UTC)
    with new_session() as session, session.begin():
        first = Customer(customer_code="PG-ANALYTICS-01", name="First", source="test")
        second = Customer(customer_code="PG-ANALYTICS-02", name="Second", source="test")
        session.add_all([first, second])
        session.flush()
        session.add_all([
            CustomerVisit(customer_id=first.id, customer_code=first.customer_code, visit_time=start, confidence=1, status="Known", source="test"),
            CustomerVisit(customer_id=first.id, customer_code=first.customer_code, visit_time=datetime(2026, 1, 1, 23, 59, tzinfo=UTC), confidence=1, status="Known", source="test"),
            CustomerVisit(customer_id=second.id, customer_code=second.customer_code, visit_time=datetime(2026, 1, 2, tzinfo=UTC), confidence=1, status="Known", source="test"),
            CustomerVisit(customer_id=None, customer_code="UNKNOWN", visit_time=datetime(2026, 1, 2, 1, tzinfo=UTC), confidence=1, status="Unknown", source="test"),
            PredictionLog(prediction_type="product_classification", category="Synthetic Category", confidence=0.8, created_at=datetime(2026, 1, 2, tzinfo=UTC)),
            PredictionLog(prediction_type="product_classification", category="Synthetic Category", confidence=0.8, created_at=datetime(2026, 1, 2, tzinfo=UTC)),
        ])
    with TestClient(app) as client:
        headers = operator_key
        stats = client.get("/api/v1/dashboard/stats?start=2026-01-01T00:00:00Z&end=2026-01-03T00:00:00Z", headers=headers)
        assert stats.status_code == 200
        body = stats.json()
        assert (body["total_visits"], body["unique_customers"], body["returning_customers"], body["unknown_customers"]) == (4, 2, 1, 1)
        assert body["top_product_categories"] == {"Synthetic Category": 2}
        daily = {row["date"]: row for row in body["daily_visits"]}
        assert daily["2026-01-01"]["returning_customers"] == 1
        assert daily["2026-01-02"]["returning_customers"] == 0
        visits = client.get("/api/v1/dashboard/visits?limit=2&offset=0&start=2026-01-01T00:00:00Z&end=2026-01-03T00:00:00Z", headers=headers)
        next_visits = client.get("/api/v1/dashboard/visits?limit=2&offset=2&start=2026-01-01T00:00:00Z&end=2026-01-03T00:00:00Z", headers=headers)
        assert visits.status_code == next_visits.status_code == 200
        assert visits.json()["page"] == {"limit": 2, "offset": 0, "total": 4}
        assert [item["id"] for item in visits.json()["items"] + next_visits.json()["items"]] == sorted([item["id"] for item in visits.json()["items"] + next_visits.json()["items"]], reverse=True)


def test_postgresql_compatible_legacy_database_is_preserved_and_migrated(postgres_engine):
    legacy_url = make_url(POSTGRES_TEST_URL).set(database="smart_retail_legacy_acceptance").render_as_string(hide_password=False)
    admin_url = make_url(POSTGRES_TEST_URL).set(database="postgres").render_as_string(hide_password=False)
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.execute(text("DROP DATABASE IF EXISTS smart_retail_legacy_acceptance"))
            connection.execute(text("CREATE DATABASE smart_retail_legacy_acceptance"))
        legacy = create_engine(legacy_url)
        try:
            with legacy.begin() as connection:
                connection.execute(text("CREATE TABLE customers (id INTEGER PRIMARY KEY, customer_code VARCHAR(50) NOT NULL UNIQUE, name VARCHAR(100) NOT NULL, created_at TIMESTAMPTZ NOT NULL)"))
                connection.execute(text("CREATE TABLE customer_visits (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id), customer_code VARCHAR(50) NOT NULL, visit_time TIMESTAMPTZ NOT NULL, confidence DOUBLE PRECISION NOT NULL, status VARCHAR(20) NOT NULL)"))
                connection.execute(text("CREATE TABLE reviews (id INTEGER PRIMARY KEY, text TEXT NOT NULL, sentiment VARCHAR(20) NOT NULL, confidence DOUBLE PRECISION NOT NULL, created_at TIMESTAMPTZ NOT NULL)"))
                connection.execute(text("CREATE TABLE chat_logs (id INTEGER PRIMARY KEY, user_message TEXT NOT NULL, bot_response TEXT NOT NULL, intent VARCHAR(50) NOT NULL, confidence DOUBLE PRECISION NOT NULL, created_at TIMESTAMPTZ NOT NULL)"))
                connection.execute(text("CREATE TABLE predictions (id INTEGER PRIMARY KEY, prediction_type VARCHAR(50) NOT NULL, category VARCHAR(100), confidence DOUBLE PRECISION NOT NULL, created_at TIMESTAMPTZ NOT NULL)"))
                connection.execute(text("INSERT INTO customers (id, customer_code, name, created_at) VALUES (1, 'PG-LEGACY-01', 'Synthetic legacy fixture', '2026-01-01T00:00:00+00:00')"))
                connection.execute(text("INSERT INTO customer_visits (id, customer_id, customer_code, visit_time, confidence, status) VALUES (1, 1, 'PG-LEGACY-01', '2026-01-01T00:00:00+00:00', 1, 'Known')"))
        finally:
            legacy.dispose()
        script = Path(__file__).resolve().parents[1] / "scripts" / "migrate.py"
        migrated = subprocess.run([sys.executable, str(script), "--database-url", legacy_url], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        assert migrated.returncode == 0, migrated.stderr
        adopted = create_engine(legacy_url)
        try:
            with adopted.connect() as connection:
                assert connection.execute(text("SELECT customer_code FROM customers WHERE id = 1")).scalar_one() == "PG-LEGACY-01"
                assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "20261201_01"
                assert {"source", "idempotency_key", "payload_hash"} <= {column["name"] for column in inspect(adopted).get_columns("customer_visits")}
        finally:
            adopted.dispose()
    finally:
        with admin.connect() as connection:
            connection.execute(text("DROP DATABASE IF EXISTS smart_retail_legacy_acceptance"))
        admin.dispose()
