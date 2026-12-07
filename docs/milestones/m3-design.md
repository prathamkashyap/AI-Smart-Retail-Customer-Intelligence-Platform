# M3 design — sentiment analysis and support assistant

Status: **awaiting owner approval**. No M3 dataset download or training has
started. All M3 work remains uncommitted. This document verifies dataset
licensing before any acquisition, per the Stage 5 stop condition.

## 0. Current-state audit (verified in code)

- `app/services/nlp_service.py` `preprocess_text()` removes the full NLTK
  English stopword list, which **includes negations** (`not`, `no`, `nor`,
  `never`, `cannot`-adjacent forms). Punctuation stripping (`[^\w\s]`) also
  destroys `n't` contractions before tokenization. "not good" and "good"
  produce identical feature vectors — confirmed defect.
- `scripts/train_all_models.py` `train_sentiment_model()` trains TF-IDF +
  logistic regression on **26 hand-authored examples**; no held-out set,
  no provenance, no measured metric.
- `app/services/chatbot_service.py` `_check_rule_match()` uses loose matching:
  `pat in raw_lower or raw_lower in pat` (a user message that is a substring
  of a pattern, or vice versa, fires at confidence 0.95) plus a
  token-overlap rule (`>= len(pat_tokens)-1` shared tokens). Short patterns
  can match unintended inputs; there is no abstention path in rule matching.
- `data/intents.json`: 10 intents / 63 patterns describing a **fictional
  store**; the ML intent classifier is trained on the same patterns it
  classifies (no held-out split), so its confidence is not a measured
  generalization estimate.
- Routers (`nlp.py`, `chatbot.py`) already enforce bounded input, public
  rate limits, operator-gated persistence, and 503-on-missing-model. These
  boundaries are kept unchanged.

## 1. Sentiment dataset — Amazon Reviews 2023 (proposed)

**Source:** McAuley Lab, UC San Diego — `McAuley-Lab/Amazon-Reviews-2023`
(https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023,
project site https://amazon-reviews-2023.github.io/). 571.54M reviews,
33 categories, per-category JSON/Parquet shards.

**License findings (verified 2026-12-06):**

- The dataset carries **no SPDX/OSL license**. The HF dataset card has no
  license tag; the loading scripts are deprecated on the Hub.
- McAuley-Lab's official answer in the pinned HF discussion
  (https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/discussions/1):
  *"we are not in a position to assign a license to this dataset… We have
  made the dataset available primarily for research purposes."* They
  confirmed academic/thesis use is acceptable.
- Review text is Amazon customer content; item metadata is Amazon catalog
  data. Redistribution of raw reviews is not granted.
- **Decision:** usable for this non-commercial portfolio/research project
  with attribution (McAuley Lab citation + dataset URL recorded in
  `THIRD_PARTY_NOTICES.md`), local-only storage outside Git, and no
  redistribution of raw data. **Commercial use is unverified — flag before
  any commercial deployment**, same posture as the ImageNet weights in M2.
- Alternative considered: none needed — this is the standard licensed-for-
  research choice at this scale. Smaller permissively-licensed review sets
  (e.g., SST-2, MR) are movie/plot-domain and would not represent retail
  reviews.

**Sampling and split protocol (proposed, fixed before training):**

- Categories: `Amazon_Fashion` and `Home_and_Kitchen` (aligns loosely with
  the M2 retail categories; sizes ~2.5M / ~4M reviews — sample, do not
  mirror).
- Labels: map star rating to the existing 3-class contract —
  1–2★ → Negative, 3★ → Neutral, 4–5★ → Positive. Reviews with empty text
  are dropped. Title + text concatenated, deduplicated by
  `(parent_asin, user_id, timestamp)`.
- Sample: seeded RNG, up to **60,000 train / 7,500 validation / 7,500 test**,
  stratified by label. Split is **grouped by `parent_asin`** so no product
  appears in two splits (prevents product-specific leakage). Seed and exact
  counts recorded in the training manifest (outside Git) with SHA-256.
- Validation is used only for preprocessing choice, model selection, and
  threshold/rejection calibration. Test is touched once.

## 2. Model plan — TF-IDF vs small transformer, inside 512 MB

| Candidate | Serving footprint | Expected latency | Notes |
|---|---|---|---|
| TF-IDF (≤200k features) + logistic regression | ~10–40 MB pickle/npz | <5 ms text | Current stack; trivially fits Render Free |
| DistilBERT-base-uncased fine-tuned, ONNX int8 | ~65–250 MB | ~30–80 ms/text on CPU | Only if it beats TF-IDF macro-F1 by ≥3 pts; int8 quantization required to coexist with the ~185 MB vision index |
| Frozen embeddings + linear head | depends on encoder | similar | Cheaper to train; likely middle ground |

- **Preprocessing fix (both candidates):** negation-preserving tokenizer —
  keep `not/no/never/nor/cannot/hardly/barely/without/scarcely` and `n't`
  contractions (normalize `n't` → `not` before stopword removal, or attach
  negation prefixes like `not_good` before stopword filtering). Stopword
  list becomes a curated retail list that excludes all negation cues.
  Token unigrams + bigrams retained.
- **Selection rule:** train both; ship the winner only if it meets the
  macro-F1 gate *and* the measured RSS stays within budget alongside the
  vision index. Default expectation: TF-IDF wins on cost; DistilBERT is the
  honest comparison, not a foregone conclusion.
- Serving stays `onnxruntime`/pickle-free where possible; transformer, if
  chosen, is exported to ONNX (opset 17) with a torch/ONNX parity test like
  M2's. PyTorch remains training-only (`requirements-train.txt`).
- Fallback: if neither candidate reaches macro-F1 ≥ 0.80, report the
  failure honestly and keep the better model with the gap documented —
  no threshold weakening.

## 3. Aspect-level sentiment — honest scope

**Finding: no verified permissively-licensed dataset provides aspect labels
for retail aspects (quality, comfort, delivery, support).**

- Star ratings carry no aspect information — confirmed.
- Amazon Reviews 2023 has review text + ratings only; no aspect annotations.
- **SemEval ABSA** (2014 Task 4, 2015 Task 12, 2016 Task 5; restaurant +
  laptop domains) is the standard aspect benchmark but is licensed
  **CC BY-NC-SA 3.0 / MS-NC-NoReD — academic non-commercial, no
  redistribution** (META-SHARE records). Its aspect schema (food, service,
  ambience, price, battery, screen…) does not match retail
  quality/comfort/delivery/support anyway.
- **Proposal (recommended):** implement aspect *mention* detection with a
  curated, versioned lexicon (quality, comfort/fit, price/value, design,
  delivery, support, packaging) that returns aspect spans + the review's
  overall sentiment per aspect only when a single aspect dominates; emit
  explicit `aspect_sentiment: null` + abstention otherwise. Report aspect
  coverage and abstention rate as metrics. No aspect-polarity accuracy
  claim is made without labels.
- **Alternative (owner decision):** use SemEval-2016 ABSA to validate an
  aspect-polarity *method* on restaurant/laptop aspects, clearly labelled
  as out-of-domain validation only, data never committed or redistributed,
  weights flagged NC. This demonstrates the pipeline without claiming
  retail aspect performance.
- Delivery/support aspect labels would require either purchased/licensed
  data or owner-authored labels (hundreds of examples — insufficient for a
  macro-F1 claim). Recommend deferring true aspect-polarity to a later
  milestone.

## 4. Support assistant architecture

Replace phrase-substring matching with a versioned, evidence-bound FAQ:

- **Knowledge base:** `data/kb/v1/*.md` (or JSON) — each entry has
  `id`, `title`, `tags`, `body`, `source_url`, `version`. Store policy is
  fictional/demo, clearly labelled; entries cite their own KB id.
- **Retrieval:** BM25 (e.g., `rank_bm25`, MIT) over KB entries as primary;
  optional light embedding channel only if it fits the memory budget —
  default OFF for Render Free. Hybrid score = BM25 + optional cosine,
  weights fixed on a small authored query set.
- **Answer selection:** top entry returned only if score ≥ threshold tuned
  on validation queries; response includes `citations: [{kb_id, title}]`.
  Below threshold → explicit abstention ("I don't have that in the help
  center") — never a fabricated answer.
- **Intent layer:** the TF-IDF intent classifier is retained only as a
  router to KB categories, trained on a fixed held-out split of authored
  queries (expanded `data/intents.json` patterns are training data, not
  evaluation data). Rule substring matching is removed or tightened to
  token-boundary matching.
- **Offline:** no external calls; KB and models are local artifacts with
  checksums, same trust model as M2 vision.
- API contract change: `ChatbotResponse` gains `citations` and
  `abstained: bool`; frontend renders citations and the abstention state.
  Versioned route stays `/api/v1/chatbot`.

## 5. M3 gates (unchanged targets from roadmap)

| Gate | Requirement |
|---|---|
| Sentiment quality | macro-F1 ≥ 0.80 on the fixed held-out test split (3-class) |
| Latency | text inference p95 < 200 ms, warmed, concurrency 1, documented hardware (local ARM approximates Render; container check deferred to Stage 8 as with M2) |
| Runtime | total serving footprint (sentiment + vision index + ORT) within 512 MB — measured RSS reported |
| Aspect | aspect-mention coverage/abstention reported; no polarity claim without labels |
| Assistant | retrieval Precision@5 on authored query set; abstention precision/recall reported; every non-abstain answer cites a resolvable KB id |
| Reproducibility | dataset sample manifest + SHA-256, preprocessing version, model checksum recorded outside Git |
| Regression | backend tests incl. PostgreSQL, lint, build, Playwright, M0–M2 security checks pass |
| Claims | README states only measured results; Amazon Reviews 2023 + SemEval (if used) attribution in THIRD_PARTY_NOTICES |

## 6. Open decisions for owner

1. Approve Amazon Reviews 2023 as the sentiment source under the verified
   "research purposes, no formal license" terms + attribution.
2. Approve 60k/7.5k/7.5k grouped split and 3-class rating mapping.
3. Choose aspect scope: (a) lexicon + abstention only (recommended), or
   (b) additionally validate method on SemEval-2016 ABSA under its
   non-commercial/no-redistribution terms.
4. Confirm TF-IDF-first with DistilBERT as measured challenger is
   acceptable within the 512 MB budget.
5. Confirm `data/kb/` versioned-FS knowledge base approach for the
   assistant.
