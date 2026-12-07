from datetime import datetime
from decimal import Decimal

import numpy as np
import pytest

from app.database import RetailTransaction
from app.services import retail_forecast as fc


_ROW = [0]


def _txn(stock, qty, price, ts, invoice="I1"):
    _ROW[0] += 1
    return RetailTransaction(
        invoice_no=invoice, stock_code=stock, row_index=_ROW[0],
        description="x", quantity=qty, unit_price=Decimal(str(price)),
        line_amount=Decimal(str(qty)) * Decimal(str(price)),
        invoice_ts=datetime.fromisoformat(ts), customer_id="1",
        country="UK", doc_type="sale")


@pytest.fixture
def fc_db(db_session):
    rows = []
    # two ISO weeks: 2011-01-03 (Mon, W01) and 2011-01-10 (Mon, W02)
    rows.append(_txn("A", 5, 2.0, "2011-01-03 10:00:00", "W1"))
    rows.append(_txn("A", 3, 2.0, "2011-01-08 10:00:00", "W1"))  # Sun, still W01
    rows.append(_txn("A", 7, 2.0, "2011-01-10 10:00:00", "W2"))  # W02
    rows.append(_txn("B", 2, 5.0, "2011-01-10 11:00:00", "W2"))
    # return doc ignored
    rows.append(RetailTransaction(
        invoice_no="W2", stock_code="A", row_index=999, description="r",
        quantity=-1, unit_price=Decimal("2"), line_amount=Decimal("-2"),
        invoice_ts=datetime(2011, 1, 10, 12), customer_id="1",
        country="UK", doc_type="return"))
    db_session.add_all(rows)
    db_session.commit()
    return db_session


def test_iso_week_aggregation(fc_db):
    wk, meta = fc.load_weekly_demand(fc_db)
    assert meta["timezone"] == "Europe/London"
    a = wk[wk["stock_code"] == "A"].set_index("period")["units"]
    # 2011-01-03 is ISO 2011-W01; 2011-01-08 (Sun) also W01; 01-10 is W02
    assert a.loc["2011-W01"] == 8
    assert a.loc["2011-W02"] == 7  # return excluded (sale docs only)
    assert meta["n_periods"] == 2


def test_backtest_no_leakage_and_gate():
    rng = np.random.RandomState(0)
    y = 10 + np.sin(np.arange(120) / 8) * 3 + rng.rand(120) * 0.5
    bt = fc.rolling_backtest(y, fc.ForecastParams())
    assert bt["n_origins"] == 120 - fc.LAG
    # leakage check: predictions at origin o must not depend on y[o:]
    for o in (60, 90, 110):
        y2 = y.copy(); y2[o:] = 9999.0
        assert fc.seasonal_naive_predict(y, o) == fc.seasonal_naive_predict(y2, o)
        assert fc.ridge_predict(y, o, 1.0) == pytest.approx(
            fc.ridge_predict(y2, o, 1.0))
    # gate rule
    assert fc.select_model({"seasonal_naive": {"wape": 0.5},
                            "ridge": {"wape": 0.4}}) == "ridge"
    assert fc.select_model({"seasonal_naive": {"wape": 0.4},
                            "ridge": {"wape": 0.5}}) == "seasonal_naive"
    assert fc.select_model({"seasonal_naive": {"wape": 0.4}}) == "seasonal_naive"


def test_demand_forecast_endpoint(client, operator_headers, fc_db):
    assert client.get("/api/v1/retail-analytics/demand-forecast").status_code == 401
    r = client.get("/api/v1/retail-analytics/demand-forecast",
                   headers=operator_headers)
    assert r.status_code == 200
    res = r.json()["result"]
    assert any("seasonality" in c for c in res["caveats"])
    assert "GBP" in res["caveats"][1] or "profit" in res["caveats"][1]
    assert "revenue" in r.json()["note"].lower() or "GBP" in r.json()["note"]
