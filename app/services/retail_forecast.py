"""M4-D weekly demand forecasting for UCI Online Retail II (UK online
retailer, wholesale-heavy) — CC BY 4.0. Revenue is nominal GBP, not profit.

- Target: weekly units and nominal GBP revenue from `sale` invoices,
  aggregated by ISO week in Europe/London local time.
- Baseline: seasonal-naive (lag = 52 ISO weeks).
- Challenger: Ridge regression on trend + annual harmonics + lag features.
- Rolling out-of-time backtest over the second year; primary metric WAPE,
  secondary MAE. If the challenger does not beat seasonal-naive on WAPE,
  seasonal-naive is selected and the failure is reported.
- Limit: only ~2 years of data => a single repeat of yearly seasonality;
  yearly patterns are barely estimable.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import RetailTransaction

LAG = 52
MIN_SERIES_POINTS = LAG + 4  # need >1 year before forecasting is meaningful


@dataclass
class ForecastParams:
    top_items: int = 20
    horizon: int = 4
    alpha: float = 1.0
    random_state: int = 20261210


def load_weekly_demand(db: Session) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Weekly units + revenue per stock_code at ISO-week (Europe/London)
    grain. Returns long-format frame plus boundary-week metadata."""
    rows = db.execute(
        select(RetailTransaction.stock_code, RetailTransaction.quantity,
               RetailTransaction.line_amount, RetailTransaction.invoice_ts)
        .where(RetailTransaction.doc_type == "sale")).all()
    df = pd.DataFrame(rows, columns=["stock_code", "quantity",
                                     "line_amount", "invoice_ts"])
    local = df["invoice_ts"].dt.tz_localize("Europe/London")
    iso = local.dt.isocalendar()
    df["iso_year"] = iso["year"].astype(int)
    df["iso_week"] = iso["week"].astype(int)

    wk = (df.groupby(["stock_code", "iso_year", "iso_week"], as_index=False)
            .agg(units=("quantity", "sum"), revenue=("line_amount", "sum")))
    # ISO week index -> sortable period key
    wk["period"] = wk["iso_year"].astype(str) + "-W" + wk["iso_week"].astype(str).str.zfill(2)

    # boundary-week coverage: distinct calendar days present in first/last period
    df["date"] = local.dt.date
    days = df.groupby(["iso_year", "iso_week"])["date"].nunique().rename("days_with_data")
    wk = wk.merge(days.reset_index(), on=["iso_year", "iso_week"], how="left")

    periods = sorted(wk["period"].unique())

    def _boundary_days(period: str) -> int | None:
        y, w = int(period[:4]), int(period[-2:])
        try:
            return int(days.loc[(y, w)])
        except KeyError:
            return None

    meta = {
        "timezone": "Europe/London",
        "week_definition": "ISO week (Mon-Sun)",
        "n_periods": len(periods),
        "first_period": periods[0] if periods else None,
        "last_period": periods[-1] if periods else None,
        "first_period_days_with_data": _boundary_days(periods[0]) if periods else None,
        "last_period_days_with_data": _boundary_days(periods[-1]) if periods else None,
        "boundary_note": "First/last ISO weeks may be partial (dataset bounds); "
                         "days_with_data reports covered days out of 7.",
        "seasonality_limit": "~2 years => one yearly repeat; yearly seasonality "
                             "barely estimable, weekly patterns only.",
        "revenue_note": "Nominal GBP revenue, not profit.",
    }
    return wk, meta


def _series_matrix(wk: pd.DataFrame, stock_codes: list[str]) -> pd.DataFrame:
    """Pivot to period x item matrix of units, reindexed to full period range."""
    periods = sorted(wk["period"].unique())
    mat = (wk[wk["stock_code"].isin(stock_codes)]
           .pivot_table(index="period", columns="stock_code",
                        values="units", aggfunc="sum", fill_value=0)
           .reindex(periods, fill_value=0).astype(float))
    return mat


def _features(t: int, y_hist: np.ndarray) -> np.ndarray:
    """Features for predicting index t from history y_hist (len t)."""
    n = len(y_hist)
    trend = t / max(n, 1)
    w = (t % 52) / 52.0 * 2 * np.pi
    lag1 = y_hist[-1] if n else 0.0
    lag52 = y_hist[-52] if n >= 52 else (y_hist[0] if n else 0.0)
    return np.array([1.0, trend, np.sin(w), np.cos(w), lag1, lag52])


def seasonal_naive_predict(y: np.ndarray, origin: int) -> float:
    return float(y[origin - LAG]) if origin >= LAG else float(y[origin - 1])


def ridge_predict(y: np.ndarray, origin: int, alpha: float) -> float:
    """One-step-ahead Ridge fit on expanding window y[:origin]."""
    if origin < 8:
        return float(y[origin - 1]) if origin else 0.0
    X = np.array([_features(t, y[:t]) for t in range(LAG, origin)])
    yy = y[LAG:origin]
    if len(yy) < 4:
        return float(y[origin - 1])
    model = Ridge(alpha=alpha)
    model.fit(X, yy)
    return float(model.predict(_features(origin, y[:origin]).reshape(1, -1))[0])


def _wape_mae(actual: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    actual = np.asarray(actual, dtype=float)
    pred = np.asarray(pred, dtype=float)
    denom = np.abs(actual).sum()
    return {
        "wape": round(float(np.abs(actual - pred).sum() / denom), 4) if denom else None,
        "mae": round(float(np.abs(actual - pred).mean()), 4),
        "n": int(len(actual)),
    }


def rolling_backtest(y: np.ndarray, params: ForecastParams | None = None) -> dict[str, Any]:
    """One-step-ahead rolling origin over the second year (indices LAG..end).
    Both models only see y[:origin] — no future leakage."""
    params = params or ForecastParams()
    n = len(y)
    if n <= LAG:
        return {"skipped": "series shorter than 52 weeks"}
    origins = list(range(LAG, n))
    act, sn, rg = [], [], []
    for o in origins:
        act.append(y[o])
        sn.append(seasonal_naive_predict(y, o))
        rg.append(max(0.0, ridge_predict(y, o, params.alpha)))
    return {
        "seasonal_naive": _wape_mae(act, sn),
        "ridge": _wape_mae(act, rg),
        "n_origins": len(origins),
    }


def select_model(bt: dict[str, Any]) -> str:
    """Gate rule: challenger must beat seasonal-naive on WAPE."""
    sn, rg = bt.get("seasonal_naive", {}), bt.get("ridge", {})
    if sn.get("wape") is None or rg.get("wape") is None:
        return "seasonal_naive"
    return "ridge" if rg["wape"] < sn["wape"] else "seasonal_naive"


def final_forecast(y: np.ndarray, model: str, horizon: int,
                   params: ForecastParams | None = None) -> list[float]:
    """Multi-step forecast: seasonal-naive repeats lag-52; ridge iterates
    one-step ahead using its own predictions appended to history."""
    params = params or ForecastParams()
    y = np.asarray(y, dtype=float)
    hist = y.copy()
    out = []
    for h in range(horizon):
        origin = len(hist)
        if model == "ridge":
            pred = max(0.0, ridge_predict(hist, origin, params.alpha))
        else:
            pred = seasonal_naive_predict(hist, origin)
        out.append(round(float(pred), 2))
        hist = np.append(hist, pred)
    return out


def run_demand_forecast(db: Session, params: ForecastParams | None = None) -> dict[str, Any]:
    params = params or ForecastParams()
    wk, meta = load_weekly_demand(db)
    if wk.empty:
        return {"meta": meta, "error": "no sale rows"}

    # overall series + top items by total units
    overall = (wk.groupby("period", as_index=False)["units"].sum()
               .sort_values("period"))
    top_items = (wk.groupby("stock_code")["units"].sum()
                 .sort_values(ascending=False).head(params.top_items).index.tolist())
    mat = _series_matrix(wk, top_items)
    overall_units = overall.set_index("period")["units"].reindex(mat.index, fill_value=0.0)

    series = {"overall": overall_units.to_numpy()}
    for col in mat.columns:
        series[f"item:{col}"] = mat[col].to_numpy()

    per_series, forecasts = {}, {}
    for name, y in series.items():
        if len(y) < MIN_SERIES_POINTS:
            per_series[name] = {"skipped": f"only {len(y)} periods"}
            continue
        bt = rolling_backtest(y, params)
        model = select_model(bt)
        per_series[name] = {"backtest": bt, "selected_model": model}
        forecasts[name] = {
            "model": model,
            "next_periods": final_forecast(y, model, params.horizon, params),
        }

    def agg(key):
        rows = [p["backtest"][key] for p in per_series.values()
                if isinstance(p.get("backtest"), dict) and key in p["backtest"]]
        wapes = [r["wape"] for r in rows if r.get("wape") is not None]
        maes = [r["mae"] for r in rows if r.get("mae") is not None]
        return {"wape": round(float(np.mean(wapes)), 4) if wapes else None,
                "mae": round(float(np.mean(maes)), 4) if maes else None,
                "n_series": len(wapes)}

    n_eval = sum(1 for p in per_series.values()
                 if isinstance(p.get("backtest"), dict))

    overall_bt = rolling_backtest(series["overall"], params)
    overall_model = select_model(overall_bt)

    return {
        "meta": meta,
        "horizon_weeks": params.horizon,
        "n_series_evaluated": n_eval,
        "aggregate_backtest": {
            "seasonal_naive": agg("seasonal_naive"),
            "ridge": agg("ridge"),
        },
        "overall_series": {
            "backtest": overall_bt,
            "selected_model": overall_model,
            "forecast_units_next_weeks": forecasts.get("overall", {}).get("next_periods"),
        },
        "per_series": per_series,
        "forecasts": forecasts,
        "gate": ("Challenger (Ridge) must beat seasonal-naive on WAPE; "
                 "otherwise seasonal-naive is selected and the loss reported."),
        "caveats": [meta["seasonality_limit"], meta["revenue_note"],
                    "Forecasts are units only; revenue is nominal GBP, not profit.",
                    "Association of ISO weeks uses Europe/London local time."],
    }
