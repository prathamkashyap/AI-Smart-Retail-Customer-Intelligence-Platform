# API contracts

`/api/v1` is the canonical M1 API prefix. The earlier unversioned routes remain
temporary compatibility aliases. All responses are JSON, timestamps are UTC
RFC 3339 datetimes, and all error responses are:

```json
{"code":"machine_readable_code","message":"safe explanation","request_id":"request identifier"}
```

`X-Request-ID` is returned for every response. Callers may supply a 8–64
character alphanumeric, underscore, or hyphen request ID.

| Area | Contract |
| --- | --- |
| Public inference | `POST /classify-product`, `/visual-search`, `/analyze-sentiment`, `/chatbot`; stateless unless a valid operator token is supplied. Inputs are bounded and public callers are locally rate-limited. |
| Operator customers | `POST /customers`, then `POST /customers/{customer_code}/check-ins` with `Idempotency-Key`. Registration and check-ins require `X-API-Key`. |
| Operator analytics | `GET /dashboard/stats`, `/visits`, `/logs`, `/reviews`; require `X-API-Key`, deterministic `created_at`/`visit_time` descending pagination, and offset/limit metadata. |
| Retired biometrics | `/recognize-face` and `/register-customer`, both versioned and compatibility aliases, return `410 retired_endpoint`. |

Date filters must contain an offset, use an inclusive start and exclusive end,
and span at most 366 days. Reusing an idempotency key for a different check-in
payload returns `409 idempotency_conflict`; replaying the same payload returns
the original record. Product-classification distributions describe model output
events, never sales.

Product uploads are limited to 5 MiB and 12 megapixels and are validated by
decoded content, not the filename or MIME header. `classify-product` returns a
category only when its validation-selected confidence threshold is met;
otherwise it returns `rejected: true` and `category: null`. `visual-search`
uses normalized genuine-model embeddings and returns `no_match: true` when no
catalog entry reaches its configured similarity threshold. Both routes return
`503 vision_model_unavailable` until the checksum-verified model, classifier
head, catalog manifest, and catalog index are all compatible. Anonymous image
uploads and resulting search/classification data are not persisted.

`returning_customers` counts a customer with at least two check-ins in the
selected period. The daily series applies the same threshold separately to
each UTC calendar day.

`analyze-sentiment` returns `sentiment`, `confidence`, `clean_tokens`, and an
`aspects` list of curated lexicon mentions (`aspect`, matched `terms`, and
`aspect_sentiment`). `aspect_sentiment` is populated only when exactly one
distinct aspect is detected; otherwise it is `null` (explicit abstention —
no licensed aspect-polarity labels exist).

`chatbot` answers from the versioned knowledge base `data/kb/v1/kb_v1.json`
using BM25 retrieval. A response carries `citations` (`kb_id`, `title`) for
the matched entry. When the top retrieval score is below the abstention
threshold, `abstained` is `true`, `citations` is empty, and `bot_response`
is a generic help-center fallback — never a fabricated answer.
