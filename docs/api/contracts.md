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
| Public inference | `POST /classify-product`, `/analyze-sentiment`, `/chatbot`; stateless unless a valid operator token is supplied. Inputs are bounded and public callers are locally rate-limited. |
| Operator customers | `POST /customers`, then `POST /customers/{customer_code}/check-ins` with `Idempotency-Key`. Registration and check-ins require `X-API-Key`. |
| Operator analytics | `GET /dashboard/stats`, `/visits`, `/logs`, `/reviews`; require `X-API-Key`, deterministic `created_at`/`visit_time` descending pagination, and offset/limit metadata. |
| Retired biometrics | `/recognize-face` and `/register-customer`, both versioned and compatibility aliases, return `410 retired_endpoint`. |

Date filters must contain an offset, use an inclusive start and exclusive end,
and span at most 366 days. Reusing an idempotency key for a different check-in
payload returns `409 idempotency_conflict`; replaying the same payload returns
the original record. Product-classification distributions describe model output
events, never sales.

`returning_customers` counts a customer with at least two check-ins in the
selected period. The daily series applies the same threshold separately to
each UTC calendar day.
