# M4 design — retail intelligence on UCI Online Retail II

Status: **design only — awaiting owner approval.** No dataset download, no
schema migration, and no training in this step.

## 0. Dataset and scope declaration

- **Source:** UCI Machine Learning Repository, *Online Retail II* —
  https://archive.ics.uci.edu/dataset/502/online+retail+ii
- **License:** CC BY 4.0 (verified on the dataset page).
- **Contents:** 1,067,371 transaction lines, December 2009 – December 2011.
- **Provenance labelling (required):** this is a **UK online/wholesale
  retailer's** transaction log — **not** this application's fictional store,
  and **not** related to the ABO catalog (M2) or Amazon review text (M3).
  It must never be joined to ABO or review data; it is a standalone sales
  dataset. All UI/report copy must label it "UCI Online Retail II (UK online
  retailer, wholesale-heavy)".
- **Known fields:** `InvoiceNo`, `StockCode`, `Description`, `Quantity`,
  `InvoiceDate`, `UnitPrice`, `CustomerID` (many missing), `Country`.
  **No cost, stock-on-hand, or lead-time columns exist** — revenue ≠ profit,
  and anything resembling margin/inventory must be labelled an assumption.
- **Storage:** raw CSV/parquet stays outside Git under
  `~/Library/Application Support/SmartRetail/m4-online-retail-ii/`; only
  derived aggregates and docs enter the repo.

## A. PostgreSQL schema & sales analytics

### A.1 Grain and keys

- **Fact table `retail_transactions`** — one row per source line.
  - `id` surrogate PK; natural key `(invoice_no, stock_code, row_index)` —
    UCI rows have no line ID, so keep the original row index to preserve
    duplicates (the dataset contains genuine repeated lines).
  - `invoice_no` (string — leading zeros matter; store as `text`, not int),
    `stock_code` (text), `description` (text, nullable),
    `quantity` (int), `unit_price` (numeric), `line_amount`
    (generated: `quantity * unit_price`), `invoice_ts` (timestamptz),
    `customer_id` (text, nullable), `country` (text, nullable).
- **Returns/cancellations:** `InvoiceNo` starting with `C` = cancellation/
  return, `A` = adjustment (6 rows). Store `doc_type ∈ {sale, return,
  adjustment}` derived from the prefix; negative `Quantity`/`UnitPrice`
  lines are kept as-is — do **not** silently filter. All analytics define
  whether returns net against revenue per query, documented per metric.
- **Missing `CustomerID`:** ~24% of lines have none. They stay in the fact
  table (`customer_id NULL`) and are **excluded from customer-level
  analytics only** (RFM, recommendations), never from revenue aggregates.
  Count and report the excluded share.
- **Currency:** all prices are GBP (dataset is UK). Store as `numeric(12,2)`;
  no FX conversion. Document that "revenue" is nominal GBP line totals.
- **Timezone:** `InvoiceDate` is naive local UK time. Load as
  `timestamp` (without tz) and document "Europe/London local"; do **not**
  convert to UTC — weekly buckets use ISO weeks in Europe/London and say so.
- **Dimensional tables:** only where a query needs them —
  `retail_products(stock_code PK, description, category_derived)` for
  product grouping, `retail_customers(customer_id PK)` materialized from
  distinct fact IDs. No snowflake, no second warehouse; everything lives in
  the existing PostgreSQL via Alembic.

### A.2 Analytics queries (operator-authorized only)

- Revenue trend (daily/weekly, gross vs net-of-returns), top products by
  revenue and units, country breakdown, repeat-customer rate
  (customers with ≥2 distinct invoice dates / customers with ≥1 invoice).
- Every route is operator-gated (`X-API-Key`); anonymous callers get
  aggregates-free responses. No customer-level rows ever leave the API.

## B. Customer segmentation (RFM)

- **Observation date:** fixed at `max(invoice_ts) + 1 day` in the loaded
  data (documented constant, not "today" — makes backtests reproducible).
- **RFM:** Recency = days since last purchase; Frequency = distinct invoice
  count; Monetary = net GBP spend (returns subtracted, documented).
- **Stage 1 — rule-based quintiles** on each of R/F/M (5 bins, qcut with
  duplicate-edge handling → report actual bin counts). Segment names are
  business labels (Champions, Loyal, At-risk, …), explicitly *not* ground
  truth.
- **Stage 2 — K-means comparison:** RFM is heavily zero-inflated and
  power-law skewed → apply `log1p` (or Yeo-Johnson where zeros allow) +
  `StandardScaler` before KMeans; choose k ∈ {3..8} by stability, not
  silhouette alone.
- **Report:** cluster sizes, inertia vs k, and **bootstrap stability**
  (Jaccard-ish overlap across 20 resamples) — the reference reports ~70%
  of customers in one cluster; if our split reproduces that, say so.

## C. Basket analysis & recommendations

- **Chronological holdout:** train baskets on invoices ≤ cutoff, evaluate
  on later invoices (cutoff stated; e.g. last 20% of the timeline).
- **Apriori** (mlxtend or hand-rolled, whichever is already available —
  check deps before adding): min_support and min_confidence thresholds
  stated up front (start 0.005/0.3 on this dataset's basket sizes), lift
  reported; association ≠ causation noted in output.
- **Methods compared on the holdout:** popularity baseline, item–item
  co-purchase, and user–item collaborative filtering (implicit-feedback
  matrix factorization or item-KNN — pick after measuring matrix size;
  ~4k customers × ~4k stock codes is small enough for either).
- **Metrics:** Precision@K, Recall@K, NDCG@K (K=5 stated), catalog coverage,
  and cold-start share (items/customers unseen in train) — all against the
  popularity baseline.

## D. Demand forecasting

- **Target:** weekly units (and revenue) per `stock_code` and per derived
  category; ISO weeks, Europe/London.
- **Baseline:** seasonal-naive (same week last year where available).
- **Challenger:** simple statistical model first (e.g. weekly aggregation +
  trend/seasonal decomposition or ETS/Theta — no deep learning needed at
  this scale); rolling **out-of-time** backtests (expanding or sliding
  window, predeclared).
- **Limit to state:** 2 years = only **one** repeat of yearly seasonality;
  weekly patterns are estimable, yearly ones barely. Report per-series and
  aggregate skill vs seasonal-naive; if the challenger loses, keep the
  baseline and report the failure.

## Authorization boundary (anonymous demo)

- All M4 analytics routes require operator auth. Anonymous users may see
  only pre-aggregated, non-customer-level demo content (if any) — **no**
  customer IDs, per-customer RFM, or transaction rows. Authorization tests
  must prove customer-level fields cannot reach anonymous responses.

## M4 gates (from handoff, unchanged)

1. Aggregates reconcile with source transactions (reconciliation query +
   reported max deviation).
2. Recommendations report Precision@K / Recall@K / NDCG@K / coverage /
   cold-start vs popularity.
3. Forecasting beats seasonal-naive on the predeclared metric, or the
   failure is reported and the baseline kept.
4. Authorization tests show no customer-level data reaches anonymous users.
5. Reference-repository figures are never presented as this project's
   results; dataset labelled UK online/wholesale throughout.

## Open decisions for owner

1. Dataset download approval (single ~70 MB CSV from UCI — no HF needed).
2. K range and Apriori thresholds (proposed above; adjustable at execution).
3. Whether customer-level analytics get any anonymous-facing aggregate
   view, or operator-only entirely (proposed: operator-only).
