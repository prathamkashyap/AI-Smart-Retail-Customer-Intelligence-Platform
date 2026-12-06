from datetime import datetime
from decimal import Decimal

import pytest

from app.database import RetailTransaction


def _txn(invoice, stock, qty, price, ts, customer="1", doc="sale", row=0):
    return RetailTransaction(
        invoice_no=invoice, stock_code=stock, row_index=row,
        description=f"Item {stock}", quantity=qty, unit_price=Decimal(str(price)),
        line_amount=Decimal(str(qty)) * Decimal(str(price)),
        invoice_ts=datetime.fromisoformat(ts), customer_id=customer,
        country="United Kingdom", doc_type=doc)


@pytest.fixture
def seg_db(db_session):
    rows = []
    # customer 1: 3 sale invoices, latest 2011-06-01, returns reduce spend
    rows += [_txn("S1", "A", 1, 100.0, "2011-01-01 10:00:00", customer="1"),
             _txn("S2", "A", 2, 50.0, "2011-03-01 10:00:00", customer="1"),
             _txn("S3", "B", 1, 20.0, "2011-06-01 10:00:00", customer="1"),
             _txn("R1", "A", -1, 100.0, "2011-06-02 10:00:00", customer="1", doc="return")]
    # customer 2: 1 sale invoice, older
    rows += [_txn("S4", "A", 1, 10.0, "2010-06-01 10:00:00", customer="2")]
    # customer 3: only a return (frequency 0 sales, negative-ish net)
    rows += [_txn("R2", "B", -1, 20.0, "2011-05-01 10:00:00", customer="3", doc="return")]
    # null-customer lines must be excluded from RFM
    rows += [_txn("S5", "A", 5, 999.0, "2011-12-01 10:00:00", customer=None)]
    db_session.add_all(rows)
    db_session.commit()
    return db_session


def test_rfm_metrics_and_null_exclusion(client, operator_headers, seg_db):
    r = client.get("/api/v1/retail-analytics/rfm-segmentation", headers=operator_headers)
    assert r.status_code == 200
    body = r.json()
    meta = body["meta"]
    # observation = max(invoice_ts) 2011-12-01 + 1 day
    assert meta["observation_date"] == "2011-12-02"
    assert meta["identified_customers"] == 3
    assert meta["excluded_null_share"] == pytest.approx(1 / 7, abs=0.001)
    segs = body["quintile_segments"]
    assert "business interpretations" in segs["caveat"]
    assert sum(s["customers"] for s in segs["segments"]) == 3
    km = body["kmeans"]
    assert km["n_customers"] == 3
    assert [x["k"] for x in km["results"]] == [3, 4, 5, 6, 7, 8]
    for res in km["results"]:
        if "skipped" in res:
            continue
        assert sum(res["cluster_sizes"]) == 3
        assert res["stability_ari_mean"] is not None


def test_rfm_endpoint_requires_operator(client, seg_db):
    assert client.get("/api/v1/retail-analytics/rfm-segmentation").status_code == 401
    assert client.get("/api/v1/retail-analytics/rfm-segmentation",
                      headers={"X-API-Key": "bad"}).status_code == 401
