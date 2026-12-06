from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.database import RetailTransaction, get_db


def _txn(invoice, stock, qty, price, ts, customer="C1", country="United Kingdom", doc="sale", row=0):
    return RetailTransaction(
        invoice_no=invoice, stock_code=stock, row_index=row,
        description=f"Item {stock}", quantity=qty, unit_price=Decimal(str(price)),
        line_amount=Decimal(str(qty)) * Decimal(str(price)),
        invoice_ts=datetime.fromisoformat(ts), customer_id=customer,
        country=country, doc_type=doc)


@pytest.fixture
def retail_db(db_session):
    db_session.add_all([
        _txn("100001", "A", 2, 10.0, "2011-01-05 10:00:00", customer="1"),
        _txn("100001", "B", 1, 5.0, "2011-01-05 10:05:00", customer="1"),
        _txn("100002", "A", 3, 10.0, "2011-01-12 09:00:00", customer="1"),
        _txn("100003", "B", 1, 5.0, "2011-01-20 12:00:00", customer="2"),
        _txn("100004", "A", 1, 10.0, "2011-02-01 08:00:00", customer="3"),
        _txn("100005", "C", 2, 4.0, "2011-02-02 08:00:00", customer=None, country="Germany"),
        _txn("C100006", "A", -1, 10.0, "2011-02-03 08:00:00", customer="1", doc="return"),
        _txn("A100007", "B", 1, 0.0, "2011-02-04 08:00:00", customer="2", doc="adjustment"),
    ])
    db_session.commit()
    return db_session


def test_retail_analytics_requires_operator(client, retail_db):
    for path in ["/retail-analytics/summary", "/retail-analytics/revenue-trend",
                 "/retail-analytics/top-products", "/retail-analytics/countries",
                 "/retail-analytics/repeat-customer-rate"]:
        assert client.get(f"/api/v1{path}").status_code == 401, path
        assert client.get(f"/api/v1{path}", headers={"X-API-Key": "wrong"}).status_code == 401


def test_retail_summary_and_reconciliation(client, operator_headers, retail_db):
    r = client.get("/api/v1/retail-analytics/summary", headers=operator_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["total_lines"] == 8
    assert body["doc_type_counts"] == {"sale": 6, "return": 1, "adjustment": 1}
    assert body["null_customer_id_lines"] == 1
    # source-to-aggregate reconciliation: sum(line_amount) matches direct query
    direct = retail_db.scalar(select(func.sum(RetailTransaction.line_amount)))
    assert abs(body["total_line_amount_gbp"] - float(direct)) < 0.01
    # returns counted as negative line amounts
    assert body["total_line_amount_gbp"] == pytest.approx(20 + 5 + 30 + 5 + 10 + 8 - 10 + 0, abs=0.01)


def test_revenue_trend_gross_vs_net(client, operator_headers, retail_db):
    r = client.get("/api/v1/retail-analytics/revenue-trend?granularity=weekly", headers=operator_headers)
    assert r.status_code == 200
    periods = {p["period"]: p for p in r.json()["periods"]}
    # 2011-W01 contains only invoice 100001 (sales): gross = net = 25
    wk1 = periods["2011-W01"]
    assert wk1["gross_revenue_gbp"] == pytest.approx(25.0)
    assert wk1["net_revenue_gbp"] == pytest.approx(25.0)
    # 2011-W05 holds the return: gross counts sales only, net includes the -10 return
    wk5 = periods["2011-W05"]
    assert wk5["gross_revenue_gbp"] == pytest.approx(18.0)
    assert wk5["net_revenue_gbp"] == pytest.approx(8.0)


def test_top_products_and_countries(client, operator_headers, retail_db):
    r = client.get("/api/v1/retail-analytics/top-products?by=revenue&limit=5", headers=operator_headers)
    assert r.status_code == 200
    prods = r.json()["products"]
    assert prods[0]["stock_code"] == "A"  # net revenue 50 (incl. -10 return) vs B 10
    r2 = client.get("/api/v1/retail-analytics/countries", headers=operator_headers)
    countries = {c["country"]: c for c in r2.json()["countries"]}
    assert "United Kingdom" in countries and "Germany" in countries


def test_repeat_customer_rate_excludes_nulls(client, operator_headers, retail_db):
    r = client.get("/api/v1/retail-analytics/repeat-customer-rate", headers=operator_headers)
    body = r.json()
    # identified customers 1,2,3; repeat = customers 1 (3 invoices) and 2 (sale+adjustment)
    assert body["identified_customers"] == 3
    assert body["repeat_customers"] == 2
    assert body["repeat_rate"] == pytest.approx(2 / 3, abs=0.001)
    assert body["null_customer_id_lines"] == 1
    assert body["excluded_null_share"] == pytest.approx(1 / 8, abs=0.001)
