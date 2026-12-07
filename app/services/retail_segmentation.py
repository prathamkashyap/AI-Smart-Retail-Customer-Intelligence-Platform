"""M4-B customer segmentation for UCI Online Retail II (UK online retailer,
wholesale-heavy) — CC BY 4.0. Revenue is nominal GBP, not profit.

RFM rules (owner-approved):
- observation_date = max(invoice_ts) + 1 day (fixed, reproducible)
- Frequency = count of distinct 'sale' invoices per identified customer
- Monetary = net GBP spend with returns subtracted (line_amount sums,
  returns already carry negative amounts)
- customer_id IS NULL lines are excluded from customer-level analytics;
  their share is always reported.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import RetailTransaction


@dataclass
class RfmParams:
    observation_date: Any = None
    k_range: tuple[int, ...] = (3, 4, 5, 6, 7, 8)
    n_resamples: int = 20
    random_state: int = 20261210


def compute_rfm(db: Session) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return (rfm_df, meta). rfm_df has one row per identified customer."""
    obs = db.scalar(select(func.max(RetailTransaction.invoice_ts)))
    observation = obs + timedelta(days=1) if obs else None
    total_lines = db.scalar(select(func.count()).select_from(RetailTransaction)) or 0
    null_lines = db.scalar(select(func.count()).select_from(RetailTransaction)
                           .where(RetailTransaction.customer_id.is_(None))) or 0

    rows = db.execute(
        select(
            RetailTransaction.customer_id,
            func.max(RetailTransaction.invoice_ts).label("last_ts"),
            func.sum(RetailTransaction.line_amount).label("monetary"),
        ).where(RetailTransaction.customer_id.is_not(None))
        .group_by(RetailTransaction.customer_id)).all()

    # Frequency = distinct SALE invoices only (returns/adjustments excluded).
    freq_rows = db.execute(
        select(RetailTransaction.customer_id,
               func.count(func.distinct(RetailTransaction.invoice_no)).label("frequency"))
        .where(RetailTransaction.customer_id.is_not(None),
               RetailTransaction.doc_type == "sale")
        .group_by(RetailTransaction.customer_id)).all()
    freq = {r.customer_id: int(r.frequency) for r in freq_rows}

    data = []
    for r in rows:
        last = pd.Timestamp(r.last_ts)
        recency = (pd.Timestamp(observation) - last).days if observation else None
        data.append({
            "customer_id": r.customer_id,
            "recency": recency,
            "frequency": freq.get(r.customer_id, 0),
            "monetary": float(r.monetary or 0),
        })
    df = pd.DataFrame(data)
    meta = {
        "observation_date": str(observation.date()) if observation else None,
        "identified_customers": len(df),
        "null_customer_id_lines": null_lines,
        "total_lines": total_lines,
        "excluded_null_share": round(null_lines / total_lines, 4) if total_lines else None,
    }
    return df, meta


def _quintile_scores(series: pd.Series, ascending_good: bool) -> tuple[pd.Series, dict[str, Any]]:
    """Map values to 1..5 scores via qcut(duplicates='drop'). Returns scores
    (higher = better) and bin metadata."""
    bins = pd.qcut(series, 5, labels=False, duplicates="drop")
    if bins.isna().all():
        return (pd.Series(3, index=series.index),
                {"n_bins": 0, "bin_counts": {}, "note": "constant series"})
    n_bins = int(bins.max()) + 1 if len(bins) else 0
    counts = bins.value_counts().sort_index().to_dict() if n_bins else {}
    if n_bins <= 1:
        scores = pd.Series(3, index=series.index)
    else:
        norm = bins.astype(float) / (n_bins - 1)  # 0..1
        score = np.ceil(norm * 4 + 1).astype(int)
        scores = score if ascending_good else (6 - score)
        scores = pd.Series(scores, index=series.index)
    return scores, {"n_bins": n_bins, "bin_counts": {str(k): int(v) for k, v in counts.items()}}


SEGMENT_NAMES = [
    (13, 15, "Champions"), (10, 12, "Loyal Customers"), (6, 9, "Potential Loyalists"),
    (4, 5, "At Risk"), (3, 3, "Hibernating"),
]


def rfm_quintile_segments(df: pd.DataFrame) -> dict[str, Any]:
    """Rule-based RFM segments. Segment names are business interpretations,
    not ground truth."""
    r_sc, r_meta = _quintile_scores(df["recency"], ascending_good=False)
    f_sc, f_meta = _quintile_scores(df["frequency"], ascending_good=True)
    m_sc, m_meta = _quintile_scores(df["monetary"], ascending_good=True)
    total = r_sc + f_sc + m_sc
    labels = total.map(lambda s: next(name for lo, hi, name in SEGMENT_NAMES if lo <= s <= hi))
    dist = labels.value_counts()
    seg_rows = []
    for _lo, _hi, name in SEGMENT_NAMES:
        sub = df[labels == name]
        seg_rows.append({
            "segment": name,
            "customers": int(len(sub)),
            "share": round(len(sub) / len(df), 4) if len(df) else 0,
            "avg_recency_days": round(float(sub["recency"].mean()), 1) if len(sub) else None,
            "avg_frequency": round(float(sub["frequency"].mean()), 2) if len(sub) else None,
            "avg_monetary_gbp": round(float(sub["monetary"].mean()), 2) if len(sub) else None,
        })
    return {
        "method": "rule-based RFM quintiles",
        "caveat": "Segment names are business interpretations, not ground truth.",
        "quintile_bins": {"recency": r_meta, "frequency": f_meta, "monetary": m_meta},
        "segments": seg_rows,
        "unsegmented_customers": int((labels.isna()).sum()),
    }


def _features(df: pd.DataFrame) -> np.ndarray:
    """log1p + standardized RFM features. Monetary is shifted by
    (1 - min) before log1p so log arguments stay positive for
    zero/negative net spend (heavy return customers)."""
    from sklearn.preprocessing import StandardScaler
    r = np.log1p(df["recency"].clip(lower=0).to_numpy())
    f = np.log1p(df["frequency"].clip(lower=0).to_numpy())
    m_raw = df["monetary"].to_numpy(dtype=float)
    m_shift = m_raw - m_raw.min() + 1.0
    m = np.log1p(m_shift)
    X = np.column_stack([r, f, m])
    return StandardScaler().fit_transform(X)


def kmeans_comparison(df: pd.DataFrame, params: RfmParams | None = None) -> dict[str, Any]:
    """K-means sweep k in {3..8}: sizes, inertia, silhouette, and 20-resample
    bootstrap stability (mean Adjusted Rand Index vs the full-data fit)."""
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score, silhouette_score

    params = params or RfmParams()
    if len(df) == 0:
        return {"method": "K-means on log1p+StandardScaler RFM features",
                "n_customers": 0, "k_range": list(params.k_range),
                "results": [], "skipped_k": list(params.k_range),
                "note": "No identified customers."}
    X = _features(df)
    n = len(X)
    rng = np.random.RandomState(params.random_state)
    results = []
    skipped = [k for k in params.k_range if k >= n]
    for k in params.k_range:
        if k >= n:
            results.append({"k": k, "skipped": f"k >= n_customers ({n})"})
            continue
        km = KMeans(n_clusters=k, n_init=10, random_state=params.random_state).fit(X)
        labels = km.labels_
        sil = float(silhouette_score(X, labels)) if n > k else None
        sizes = np.bincount(labels, minlength=k).tolist()
        aris = []
        for _ in range(params.n_resamples):
            idx = rng.choice(n, size=n, replace=True)
            sub = KMeans(n_clusters=k, n_init=5, random_state=params.random_state).fit(X[idx])
            pred = sub.predict(X)
            aris.append(float(adjusted_rand_score(labels, pred)))
        results.append({
            "k": k,
            "cluster_sizes": sizes,
            "dominant_cluster_share": round(max(sizes) / n, 4) if n else None,
            "inertia": round(float(km.inertia_), 2),
            "silhouette": round(sil, 4) if sil is not None else None,
            "stability_ari_mean": round(float(np.mean(aris)), 4),
            "stability_ari_std": round(float(np.std(aris)), 4),
        })
    dominant = [r for r in results
                if "skipped" not in r and (r["dominant_cluster_share"] or 0) > 0.6]
    return {
        "method": "K-means on log1p+StandardScaler RFM features",
        "preprocessing": "recency/frequency log1p; monetary shifted by (1-min) then log1p",
        "n_customers": n,
        "k_range": list(params.k_range),
        "n_resamples": params.n_resamples,
        "skipped_k": skipped,
        "stability_metric": "Adjusted Rand Index vs full-data fit, mean over bootstrap resamples",
        "dominant_cluster_warning": (
            f"{len(dominant)} k value(s) put >60% of customers in one cluster — "
            "wholesale-heavy skew; interpret cluster counts cautiously."
            if dominant else None),
        "results": results,
    }
