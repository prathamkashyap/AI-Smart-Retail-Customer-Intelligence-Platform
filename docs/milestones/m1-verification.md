# M1 verification record

This document records completed commands only after the final review run. The
test fixture always migrates a named disposable SQLite database under
`/private/tmp`; it never migrates the repository runtime database.

| Gate | Evidence | Status |
| --- | --- | --- |
| SQLite fresh and repeatable migration | `tests/test_migrations.py` | Verified during M1 |
| Compatible legacy preservation | `tests/test_migrations.py` | Verified during M1 |
| Incompatible legacy rejection | `tests/test_migrations.py` | Verified during M1 |
| API, integrity, bounded inference, and PostgreSQL integration | `POSTGRES_TEST_URL=postgresql+psycopg://smart_retail_test:<ephemeral>@127.0.0.1:55432/smart_retail_acceptance env -u API_KEY ENVIRONMENT=development /private/tmp/smart-retail-m1-venv/bin/python -m pytest -q` | Verified: 54 passed (including 5 real PostgreSQL acceptance tests) |
| Frontend lint/build | `npm --prefix frontend run lint`, `npm --prefix frontend run build`, `npm --prefix frontend audit --audit-level=high` | Verified; audit found 0 vulnerabilities |
| PostgreSQL fresh/repeat migration and integration | Docker Desktop, `postgres:16-alpine` (PostgreSQL 16.16), isolated 127.0.0.1-only container and `POSTGRES_TEST_URL` above | Verified: fresh migration, repeat upgrade, schema inspection, constraints/FKs, rollback handling, concurrent idempotency, API, analytics, pagination, and compatible legacy adoption |
| Browser smoke flow | Playwright Chromium 153 against isolated Vite/API services | Verified: dashboard restriction, anonymous v1 sentiment, retired-route 410, error state, mock contract pagination, and no browser token/bundle token |

No result here is a production capacity claim. Any local benchmark records a
small-machine configuration, workload, latency distribution, and its limits.

## PostgreSQL acceptance run

The Docker daemon became available during final verification. A disposable
PostgreSQL 16.16 container used `postgres:16-alpine`, `--rm`, no volume mounts,
`--tmpfs /var/lib/postgresql/data:rw,noexec,nosuid,size=256m`, `--memory=512m`,
`--cpus=1.0`, and `-p 127.0.0.1:55432:5432`. The temporary role, password, and
database were local-only and destroyed with the container. The explicit primary
test URL was `postgresql+psycopg://smart_retail_test:<ephemeral>@127.0.0.1:55432/smart_retail_acceptance`; the compatible-legacy fixture used the same isolated
server with database `smart_retail_legacy_acceptance` and was dropped by the
test.

Completed commands included:

- `python scripts/migrate.py --database-url "$POSTGRES_TEST_URL"` against an
  empty database, then a second identical invocation (both reached revision
  `20261201_01`).
- `alembic -x database_url="$POSTGRES_TEST_URL" downgrade base`, which
  deliberately failed with the documented backup-only downgrade policy, then a
  repeat `scripts/migrate.py` upgrade to head.
- `POSTGRES_TEST_URL="$POSTGRES_TEST_URL" python -m pytest -q tests/test_postgresql_integration.py`
  (5 passed) and the complete 54-test suite above.

The acceptance suite verified actual PostgreSQL foreign keys, confidence checks,
transaction rollback without partial records, two concurrent independent
sessions sharing an idempotency key, conflicting idempotency reuse, operator
authorization, anonymous sentiment non-persistence, database analytics,
UTC date filtering, deterministic pagination, retired biometric routes, and
data-preserving compatible legacy adoption. It also inspected `alembic_version`,
the six public tables, customer-visit indexes, and named constraints. M1 has no
automatic downgrade because restoring a verified backup is the documented
recovery method.

## Local benchmark

`INFERENCE_MAX_CONCURRENCY=2 INFERENCE_MAX_QUEUE=4 python
scripts/benchmark_inference.py --requests 20 --concurrency 2` completed 20/20
sentiment demo requests with zero errors or timeouts. It measured 399.27
requests/second, p50/p95/p99 latency of 2.79/25.06/25.14 ms, and 188,268,544
bytes peak process RSS on the local Apple Silicon machine. The database was not
used, and preserved runtime-artifact hashes were unchanged before and after.
This is a small in-process synthetic benchmark, not a production capacity
claim.

## NLTK trusted-data resolution

The original warning came from NLTK refusing group-writable
`data/nltk_data` (mode `775`). M1 now SHA-256 verifies the existing vendored
stopwords, WordNet, and Punkt-tab archives and provisions them to an owner-only
private cache. Verification confirmed active WordNet lemmatization with no
network download and no ownership change to repository data.

## Preserved runtime-artifact check

The current-before/after-final-verification SHA-256 values matched their
byte-for-byte recovery copies outside the repository:

- `smart_retail.db`: `2860bd6d817276e495c95330dfd3577b21958c9197e7cfe845a4c51672116280`
- `app/models/face_db.pkl`: `e9f3daf29019793333409f34db416af7dfc819808db2881e5ea7e9afc4a9ef1a`

Copies are at `/private/tmp/smart-retail-runtime-recovery-20261201/` and are
not Git paths. They were not deserialized, migrated, restored, trained from,
or used as test fixtures.
