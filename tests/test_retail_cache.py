from __future__ import annotations

from datetime import datetime

from app.database import RetailTransaction
from app.services import retail_cache


def test_retail_cache_hits_and_invalidates_on_data_change(db_session, monkeypatch, tmp_path):
    cache_file = tmp_path / "retail_cache.json"
    monkeypatch.setenv("RETAIL_ANALYTICS_CACHE_PATH", str(cache_file))

    db_session.add(
        RetailTransaction(
            invoice_no="500001",
            row_index=0,
            doc_type="sale",
            stock_code="SKU1",
            description="Sample",
            quantity=2,
            unit_price=5.0,
            line_amount=10.0,
            invoice_ts=datetime(2011, 1, 10, 10, 0, 0),
            customer_id="C1",
            country="United Kingdom",
        )
    )
    db_session.commit()

    calls = 0

    def compute() -> dict:
        nonlocal calls
        calls += 1
        return {"value": calls}

    first = retail_cache.get_or_compute(db_session, "sample_key", compute)
    second = retail_cache.get_or_compute(db_session, "sample_key", compute)
    assert first == {"value": 1}
    assert second == {"value": 1}
    assert calls == 1

    # Mutating underlying rows invalidates fingerprint automatically
    db_session.add(
        RetailTransaction(
            invoice_no="500002",
            row_index=1,
            doc_type="sale",
            stock_code="SKU2",
            description="Sample 2",
            quantity=1,
            unit_price=8.0,
            line_amount=8.0,
            invoice_ts=datetime(2011, 1, 11, 10, 0, 0),
            customer_id="C2",
            country="United Kingdom",
        )
    )
    db_session.commit()

    third = retail_cache.get_or_compute(db_session, "sample_key", compute)
    assert third == {"value": 2}
    assert calls == 2
