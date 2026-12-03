# M1 final review

## Scope and review outcome

This review independently examined the staged M1 changes on
`codex/smart-retail-m1` from M0 checkpoint
`689517c9b3b493e7fe873f0127ed8b2fe8ee81ec`. The staged diff was reviewed for
authorization, migration safety, transaction boundaries, API compatibility,
bounded inference, analytics correctness, artifact handling, frontend behavior,
and documentation claims.

Review fixes made during final verification:

- SQLite legacy adoption now runs Alembic batch table replacement with foreign
  keys disabled only for that migration connection. Runtime SQLite connections
  still enforce foreign keys, and a legacy fixture with the historic customer
  foreign key verifies both migration and enforcement.
- Daily returning-customer counts now require two check-ins by the same customer
  on that UTC day; the aggregate metric uses the documented selected-period
  threshold.
- The frontend consumes the v1 `{items, page}` logs contract, renders
  pagination controls, uses the new safe `message` error field, and removes the
  retired face-recognition filter/claims.
- NLTK no longer trusts the group-writable repository tree. Three vendored
  archives are SHA-256 verified and copied to an owner-only local cache without
  downloads or startup network access.

## Security and data review

Anonymous model requests do not persist input content. Operator writes and
stored analytics require the server-only static token and fail closed when it
is absent. The browser bundle and normal browser API requests contained no
operator token. Retired biometric paths returned `410 retired_endpoint` at
both API prefixes. No face pickle was deserialized or used for M1 work.

All M1 database work used named disposable SQLite paths under `/private/tmp` or
the final PostgreSQL container described below. The migration guard rejects the
preserved runtime database. Staged-path, secret-pattern, and runtime-data scans
found no staged database, face pickle, PDF, private dataset, or credential.

## PostgreSQL

PostgreSQL 16.16 was verified using a local Docker Desktop container based on
`postgres:16-alpine`, bound only to `127.0.0.1:55432`, capped at 512 MiB and one
CPU, with no volume and a 256 MiB tmpfs data directory. It was created with
`--rm` and temporary local-only credentials. The explicitly named acceptance
database migrated from empty state to `20261201_01`, accepted a repeat upgrade,
and exposed the expected tables, indexes, foreign key, and check constraints.
The migration's deliberately unsupported downgrade produced its documented
failure and a subsequent upgrade remained at head.

Five real PostgreSQL integration tests passed: constraints and foreign-key
enforcement; all-or-nothing persistence; two independent concurrent database
transactions sharing an idempotency key; operator/API/anonymous-persistence and
biometric retirement behavior; grouped analytics, UTC filtering and stable
pagination; and compatible synthetic legacy adoption with preserved rows. The
application was also started against this database: `/health` and `/ready`
returned 200 with head revision, anonymous analytics returned structured 401,
and `/api/v1/recognize-face` returned 410. The container was removed after
verification.

## Verdict

**Fully verified locally.** SQLite and PostgreSQL migrations, backend and
frontend regressions, browser smoke, authorization and privacy boundaries,
NLTK trusted-data handling, and preserved-artifact checks passed. This verdict
is local verification only: it does not replace production deployment,
credential rotation, historical-data review, or an independent release review.
