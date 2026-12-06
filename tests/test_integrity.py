from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier

import pytest
from sqlalchemy.exc import IntegrityError

from app.database import Customer, CustomerVisit, PredictionLog, Review, canonical_payload_hash, new_session


def test_operator_customer_check_in_is_idempotent_and_conflicts_are_rejected(client, operator_headers, db_session):
    assert client.post("/api/v1/customers", json={"customer_code": "LOYAL-01", "name": "Synthetic Test"}).status_code == 401
    created = client.post(
        "/api/v1/customers",
        json={"customer_code": "LOYAL-01", "name": "Synthetic Test"},
        headers=operator_headers,
    )
    assert created.status_code == 201
    request = {"occurred_at": "2026-01-01T12:00:00Z"}
    headers = {**operator_headers, "Idempotency-Key": "integration-check-in-001"}
    first = client.post("/api/v1/customers/LOYAL-01/check-ins", json=request, headers=headers)
    replay = client.post("/api/v1/customers/LOYAL-01/check-ins", json=request, headers=headers)
    conflict = client.post(
        "/api/v1/customers/LOYAL-01/check-ins",
        json={"occurred_at": "2026-01-02T12:00:00Z"},
        headers=headers,
    )
    assert first.status_code == 201
    assert replay.status_code == 201
    assert replay.json()["id"] == first.json()["id"]
    assert replay.json()["idempotent_replay"] is True
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "idempotency_conflict"
    assert db_session.query(CustomerVisit).filter(CustomerVisit.idempotency_key == headers["Idempotency-Key"]).count() == 1
    assert client.post(
        "/api/v1/customers",
        json={"customer_code": "LOYAL-01", "name": "Duplicate"},
        headers=operator_headers,
    ).json()["code"] == "customer_code_exists"


def test_failed_transaction_rolls_back_all_related_rows(test_engine):
    with pytest.raises(IntegrityError):
        with new_session() as session, session.begin():
            session.add(Review(text="synthetic", sentiment="Positive", confidence=0.9))
            session.add(
                PredictionLog(
                    prediction_type="sentiment_analysis",
                    category="Positive",
                    confidence=2.0,
                    created_at=datetime(2026, 1, 1, tzinfo=UTC),
                )
            )
            session.flush()
    with new_session() as session:
        assert session.query(Review).filter(Review.text == "synthetic").count() == 0
        assert session.query(PredictionLog).filter(PredictionLog.category == "Positive").count() == 0


def test_concurrent_duplicate_check_in_is_backstopped_by_the_unique_constraint():
    code = "RACE-01"
    key = "concurrent-check-in-001"
    occurred_at = datetime(2026, 1, 1, tzinfo=UTC)
    fingerprint = canonical_payload_hash({"customer_code": code, "occurred_at": occurred_at.isoformat()})
    with new_session() as session, session.begin():
        customer = Customer(customer_code=code, name="Synthetic Race", source="test")
        session.add(customer)
    barrier = Barrier(2)

    def insert_once() -> str:
        with new_session() as session:
            customer = session.query(Customer).filter(Customer.customer_code == code).one()
            barrier.wait(timeout=2)
            session.add(
                CustomerVisit(
                    customer_id=customer.id,
                    customer_code=code,
                    visit_time=occurred_at,
                    confidence=1.0,
                    status="Known",
                    source="test",
                    idempotency_key=key,
                    payload_hash=fingerprint,
                )
            )
            try:
                session.commit()
                return "created"
            except IntegrityError:
                session.rollback()
                existing = session.query(CustomerVisit).filter(CustomerVisit.idempotency_key == key).one()
                assert existing.payload_hash == fingerprint
                return "replay"

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(lambda _index: insert_once(), range(2)))
    assert sorted(outcomes) == ["created", "replay"]
    with new_session() as session:
        assert session.query(CustomerVisit).filter(CustomerVisit.idempotency_key == key).count() == 1


def test_error_contract_and_versioned_biometric_retirement(client, sample_image_bytes):
    invalid = client.post("/api/v1/analyze-sentiment", json={"text": ""}, headers={"X-Request-ID": "contracttest001"})
    assert invalid.status_code == 422
    assert invalid.json() == {
        "code": "validation_error",
        "message": "Request validation failed.",
        "request_id": "contracttest001",
    }
    for path in ("/recognize-face", "/api/v1/recognize-face", "/register-customer", "/api/v1/register-customer"):
        response = client.post(path, files={"file": ("synthetic.jpg", sample_image_bytes, "image/jpeg")})
        assert response.status_code == 410
        assert response.json()["code"] == "retired_endpoint"
