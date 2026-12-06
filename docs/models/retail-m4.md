# M4 — UCI Online Retail II analytics (measured results)

Dataset: **UCI Online Retail II** (UK online retailer, wholesale-heavy),
CC BY 4.0 — see `THIRD_PARTY_NOTICES.md` §1.6. Raw files live outside Git
(`~/Library/Application Support/SmartRetail/m4-online-retail-ii/`).
**Revenue is nominal GBP, not profit.** All `/api/v1/retail-analytics/*`
routes are operator-only (`X-API-Key`); anonymous callers get 401 and no
customer-level rows are ever returned.

Source: 1,067,371 lines, 2009-12-01 → 2011-12-09, 22.77% null `CustomerID`,
19,494 `C*` returns, 6 `A*` adjustments. Loader reconciliation vs pandas
source: rows diff 0, revenue diff £0.018 on £19,287,250.55 (per-line 2-dp
rounding). Verified on SQLite dev DB; PostgreSQL path written, untested.

## M4-A — schema + sales analytics

Tables `retail_transactions` (natural key `(invoice_no, stock_code,
row_index)`, `doc_type ∈ {sale, return, adjustment}`), `retail_products`,
`retail_customers`; Alembic `20261206_02`. Endpoints: `summary`,
`revenue-trend`, `top-products`, `countries`, `repeat-customer-rate`.

## M4-B — RFM + K-means segmentation

Observation date `max(invoice_ts)+1d` = **2011-12-10**; Frequency = distinct
`sale` invoices; Monetary = net GBP spend (returns subtract). 5,942
identified customers; null-customer share reported (22.77% of lines).

- Rule quintiles (duplicate edges dropped, actual bin counts reported):
  Champions 21.6% (avg £9,612, freq 18.1), Loyal 22.2%, Potential Loyalists
  31.9%, At Risk 16.2%, Hibernating 8.1% (avg monetary **−£33.64**).
  Names are business interpretations, not ground truth.
- K-means on log1p+StandardScaler (monetary shifted by `1−min` before
  log1p for zero/negative net spend), k∈{3..8}, 20-resample bootstrap ARI:
  silhouette 0.40–0.43; best stability k=4 (ARI 0.886) / k=8 (0.888);
  inertia ↓ with k. **Every k produced a singleton cluster** (one extreme
  wholesale account); dominant shares 0.31–0.51.
- Endpoint: `GET /retail-analytics/rfm-segmentation` (aggregates only).

## M4-C — Apriori + recommendation comparison

Sale invoices only; chronological 80/20 holdout by `(invoice_ts,
invoice_no)`: cutoff **2011-08-11 16:12**; train 36,253 invoices /
808,875 lines / 5,183 customers; holdout 9,077 / 238,996 / 3,120.

- Apriori (hand-rolled, min_support 0.005, min_confidence 0.30,
  max itemset 3): 500 frequent items, 3,849 frequent itemsets, top-200
  rules by lift (top lift ≈166, e.g. stock 22916↔22917 conf ≈0.92).
  Holdout stability: **100% of top-200 rules keep lift > 1** (mean holdout
  lift 78.8). Association ≠ causation.
- Holdout eval (2,336 users with train history + novel holdout purchases;
  cold-start: 22.4% of holdout customers unseen in train, 7.2% of holdout
  items unseen in train). Recs exclude train-purchased items; targets are
  holdout-only purchases.

| Method | P@5 | R@5 | NDCG@5 | Coverage |
|---|---|---|---|---|
| Popularity | 0.0417 | 0.0062 | 0.0430 | 0.0009 |
| Item-item co-purchase | 0.0385 | 0.0110 | 0.0388 | 0.118 |
| CF (TruncatedSVD-64) | **0.0783** | **0.0198** | **0.0870** | 0.097 |

CF-SVD ≈ 2× popularity on P@5/NDCG@5. Endpoints: `basket-rules`,
`recommendation-eval`.

## M4-D — weekly demand forecasting

ISO weeks (Mon–Sun) in **Europe/London** local time; sale invoices only;
units + nominal GBP revenue. 104 periods (2009-W49 → 2011-W49); boundary
weeks partial (first 6/7 days, last 5/7 days — documented in response).
Top-20 stock_codes + overall series; rolling one-step-ahead backtest over
the second year (52 origins), expanding window, no future leakage.

- **Gate: Challenger (Ridge: trend + annual harmonics + lag1/lag52) vs
  seasonal-naive (lag 52).** Aggregate macro WAPE across 21 series:
  seasonal-naive **0.9157** vs Ridge **0.7909** → Ridge wins aggregate;
  MAE 1970.5 vs 1931.9. Per-series mixed (some items keep seasonal-naive).
- Overall series: SN WAPE 0.2798 / Ridge 0.2638 → **ridge selected**;
  next-4-week unit forecast emitted (e.g. ≈185.6k, 137.7k, 102.1k, 99.0k).
- Selected model is per-series via the WAPE gate; failure cases keep
  seasonal-naive.
- Endpoint: `GET /retail-analytics/demand-forecast`.

## Caveats / limits

- ~2 years ⇒ **one** yearly seasonality repeat; yearly patterns barely
  estimable — weekly patterns only. Stated in every response.
- Revenue ≠ profit; wholesale-heavy mix distorts per-capita metrics.
- On-demand compute is heavy (Apriori ~2 min, eval ~6 min, forecast ~9 s
  locally); precompute/caching deferred to Stage 8.
- PostgreSQL loader path untested (SQLite verified only).
