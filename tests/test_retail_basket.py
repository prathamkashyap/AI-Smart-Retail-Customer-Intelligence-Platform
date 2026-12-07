from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from app.database import RetailTransaction
from app.services import retail_basket as bk


def _txn(invoice, stock, ts, customer="1"):
    return RetailTransaction(
        invoice_no=invoice, stock_code=stock, row_index=0,
        description=f"Item {stock}", quantity=1, unit_price=Decimal("10"),
        line_amount=Decimal("10"), invoice_ts=datetime.fromisoformat(ts),
        customer_id=customer, country="United Kingdom", doc_type="sale")


@pytest.fixture
def basket_db(db_session):
    rows = []
    base = datetime(2011, 1, 1)
    # 8 train invoices (Jan), 2 holdout invoices (Jun) — chronological split
    for i in range(8):
        ts = (base + timedelta(days=i)).strftime("%Y-%m-%d 10:00:00")
        cust = str(i % 4 + 1)
        rows += [_txn(f"T{i}a", "A", ts, cust), _txn(f"T{i}a", "B", ts, cust)]
        if i % 2 == 0:
            rows.append(_txn(f"T{i}a", "C", ts, cust))
    for i in range(2):
        ts = (datetime(2011, 6, 1) + timedelta(days=i)).strftime("%Y-%m-%d 10:00:00")
        rows += [_txn(f"H{i}a", "A", ts, "1"), _txn(f"H{i}a", "D", ts, "1")]
    # a return doc must be ignored by basket analysis
    rows.append(RetailTransaction(
        invoice_no="H0a", stock_code="Z", row_index=1, description="ret",
        quantity=-1, unit_price=Decimal("5"), line_amount=Decimal("-5"),
        invoice_ts=datetime(2011, 6, 1, 11), customer_id="1",
        country="UK", doc_type="return"))
    db_session.add_all(rows)
    db_session.commit()
    return db_session


def test_chronological_split_no_leakage(basket_db):
    df = bk.load_sale_lines(basket_db)
    assert set(df["doc_type"]) == {"sale"} if "doc_type" in df else True
    train, holdout, meta = bk.chronological_split(df)
    assert meta["train_invoices"] == 8 and meta["holdout_invoices"] == 2
    assert train["invoice_ts"].max() <= holdout["invoice_ts"].min()
    assert meta["cutoff_invoice_ts"] <= meta["holdout_start_ts"]
    # return lines excluded: only sale docs loaded
    assert "Z" not in set(df["stock_code"])


def test_apriori_finds_expected_rule(basket_db):
    df = bk.load_sale_lines(basket_db)
    train, _, _ = bk.chronological_split(df)
    baskets = bk.invoice_baskets(train)
    out = bk.apriori_rules(baskets, len(baskets), bk.HoldoutParams(min_support=0.1))
    pairs = {(tuple(r["antecedent"]), tuple(r["consequent"])) for r in out["rules"]}
    assert (("A",), ("B",)) in pairs or (("B",), ("A",)) in pairs
    for r in out["rules"]:
        assert 0 < r["confidence"] <= 1 and r["lift"] > 0


def test_recommendation_eval_methods(basket_db):
    df = bk.load_sale_lines(basket_db)
    train, holdout, _ = bk.chronological_split(df)
    ev = bk.recommendation_eval(train, holdout, bk.HoldoutParams(svd_components=2))
    assert ev["eval_users"] >= 1
    for name in ("popularity", "item_item", "cf_svd"):
        m = ev["methods"][name]
        assert {"precision_at_k", "recall_at_k", "ndcg_at_k",
                "catalog_coverage"} <= set(m)
    assert "cold_start" in ev


def test_basket_endpoints_auth_and_shape(client, operator_headers, basket_db):
    r = client.get("/api/v1/retail-analytics/basket-rules")
    assert r.status_code == 401
    r = client.get("/api/v1/retail-analytics/recommendation-eval")
    assert r.status_code == 401
    r = client.get("/api/v1/retail-analytics/basket-rules", headers=operator_headers)
    assert r.status_code == 200
    body = r.json()
    assert "split" in body and "rules" in body and "holdout_stability" in body
    r = client.get("/api/v1/retail-analytics/recommendation-eval",
                   headers=operator_headers)
    assert r.status_code == 200
    assert "methods" in r.json()["eval"]
