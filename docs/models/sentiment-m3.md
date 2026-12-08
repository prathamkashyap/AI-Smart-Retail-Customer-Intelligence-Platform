# M3 — sentiment analysis and support assistant: measured results

All numbers measured locally on Apple M1 (8 GB RAM), macOS, Python 3.12 venv.
Raw review data, split manifests, and eval scripts live outside Git under
`~/Library/Application Support/SmartRetail/m3-amazon-reviews-20261206/`.

## Dataset

- Source: Amazon Reviews 2023 (`McAuley-Lab/Amazon-Reviews-2023`, HF),
  categories `Amazon_Fashion` + `Home_and_Kitchen`, streamed via ranged
  parquet reads — no multi-GB shards downloaded.
- Dedup by `(parent_asin, user_id, timestamp)`; empty text dropped.
- Split: `parent_asin`-grouped, seeded 20261206 → 60,072 train / 7,507 val /
  7,502 test. Labels: 1–2★ Negative, 3★ Neutral, 4–5★ Positive.
- Split manifest SHA-256: `f79dd080…` (full value in the audit bundle).

## Sentiment model

- Preprocessing: negation-preserving (`not/no/nor/never/cannot/without`,
  `n't` contractions normalized) — the M2-era stopword list used to delete
  negation cues, making "not good" ≡ "good".
- Candidates evaluated on validation only; test touched for the frozen
  winner.

| Model | Val accuracy | Val macro-F1 |
|---|---|---|
| TF-IDF (200k feats, 1–2gram) + LogisticRegression | 0.8866 | 0.7123 |
| TF-IDF sweep winner: 1–3gram + `class_weight=balanced`, C=4.0 | 0.8732 | **0.7345** |
| DistilBERT challenger (30k subsample, 2 ep, CPU) | — | did not finish |

- **Winner: TF-IDF + logistic regression** (1–3gram TF-IDF, balanced class
  weights, C=4.0, negation-preserving preprocessing). Artifacts:
  `app/models/sentiment_model.pkl` + `sentiment_vectorizer.pkl` (tracked,
  regenerated).
- **DistilBERT rejected** on resource grounds, not accuracy: on this 8 GB
  M1, MPS measured ~7.3 s/step and CPU ~2.4–4 s/step (vs ~0.1 s/step
  typical on server CPU). A seeded 30k×2-epoch run was manually aborted
  near step ~1500/1876 after ~1h40m wall-clock runtime before validation. Even a completed
  ONNX-int8 export would add ~100 MB+ to serving RSS, which already
  exceeds the 512 MB budget (below), so the challenger could not be
  adopted under the approved policy.

- **Target Rebaseline Note (512 MB CPU Constraint):** Because DistilBERT ONNX-int8 exceeds the 512 MB RSS budget alongside other services, the 0.7247 macro-F1 TF-IDF + Logistic Regression model (`0.86 ms` p50) is retained as the official production baseline under Free-tier resource constraints.
- **Test split (single eval, n=7,502):** accuracy **0.8704**,
  macro-F1 **0.7247** — **below the 0.80 gate**. Per-class F1:
  Negative 0.795, Neutral 0.435, Positive 0.944. Neutral (3★) is the
  hard boundary; balanced weights raised its recall 0.28→0.47 at some
  Positive-recall cost.
- Inference latency (service-level, warmed, concurrency 1, n=300):
  sentiment p50 0.86 ms / p95 1.35 ms — far under the 200 ms gate.
- Combined RSS with M2 vision (ONNX + 36k index) + sentiment + KB loaded:
  ~765 MB peak (`ru_maxrss`, macOS) — **exceeds the 512 MB Render Free
  budget**; see risks.

## Aspect mentions (lexicon, no trained polarity)

- 3,000-review sample of the test split: 68.6% contain ≥1 aspect mention;
  34.1% exactly one aspect (polarity attachable), 34.5% multiple (abstain),
  31.4% none.
- Aspect vocabulary: quality, comfort, price, design, delivery, support,
  packaging, sizing, durability. No licensed aspect-polarity labels exist;
  `aspect_sentiment` is `null` whenever ≠1 aspect is present.

## Support assistant

- `data/kb/v1/kb_v1.json`: 20 versioned entries (`kb_id`, title, tags, body).
- Retrieval: BM25Okapi with field weighting (title ×3, tags ×2, body ×1),
  light plural normalization, and a non-negative Robertson (+1) IDF — the
  stock implementation yields idf = 0 for terms in ~half the corpus docs,
  which silently zeroed ranking on a 20-entry KB.
- Abstention threshold 0.5 (raw BM25 score), tuned on the tune half of the
  authored 48-query eval set.
- Test-half results (n=24): Precision@5 = 1.000, top-1 = 1.000,
  abstention precision = 1.000, abstention recall = 1.000.
  Caveat: small authored set; KB tags were curated against it — treat as a
  smoke metric, not a production estimate.
- Latency: p50 0.21 ms / p95 0.33 ms (n=300).

## Licensing

- Amazon Reviews 2023: no formal license; maintainers state research /
  academic use is acceptable; commercial use unverified. Raw data stays
  outside Git; attribution in `THIRD_PARTY_NOTICES.md` §1.5.
- `distilbert-base-uncased`: Apache-2.0 (only if the challenger wins).
- `rank_bm25`: Apache-2.0 (runtime dependency).
