# M1 design

## Scope and compatibility

M1 keeps the existing product classification, sentiment, and FAQ models as
synthetic baseline demonstrations. It introduces `/api/v1` as the canonical
API prefix. The unversioned routes remain compatibility aliases during M1,
including the retired biometric routes, which return HTTP 410 at both paths.
The frontend client moves to `/api/v1`.

Public inference stays stateless. Operator credentials authorize database
writes and analytics reads. Public analytics, when added to the frontend, use
only declared synthetic fixtures and are distinct from operator analytics.

## Data and migrations

PostgreSQL is the reference deployment database. SQLite remains the local
option. Alembic is the only schema creation and upgrade mechanism. Application
startup checks schema readiness and never calls `create_all` or runs a
migration.

The initial migration creates the latest V1 schema for an empty database. It
also adopts compatible M0 tables by adding required fields and constraints in
place where SQLite and PostgreSQL support that operation. It rejects a legacy
database with unexpected missing columns or incompatible data instead of
stamping it as current. A migration is transactional where the dialect
supports transactional DDL. SQLite table rebuilds use Alembic batch mode.

Every migration and database integration fixture uses an explicit URL and
resolves its target before execution. Disposable SQLite fixtures are constrained
to named temporary paths. The preserved local runtime database is refused as a
migration target; it and the legacy face pickle are hash-snapshotted before and
after each operation. M1 neither deserializes nor relies on the face pickle.

All persisted timestamps are timezone-aware UTC timestamps. API timestamps
are serialized as RFC 3339 values with a `Z` suffix. Constraints protect
confidence values, sentiment and prediction types. Query-pattern indexes cover
event timestamps, customers, idempotency keys, and prediction aggregation.

## Transactions and idempotency

Customer registration and operator check-ins are separate transactions.
Check-ins require a client supplied idempotency key, scoped to the operator
check-in route. The request payload is hashed after canonical serialization.
The same key and payload returns the original event. Reusing a key with a
different payload returns `idempotency_conflict`. The unique key constraint is
the concurrency backstop. Expensive inference completes before any persistence
transaction begins.

## Execution model

Synchronous model libraries run in an AnyIO worker thread through a process
local bounded executor. Admission has a finite queue and waiting deadline.
Execution has a configurable concurrency limit and execution deadline. If an
already-running thread outlives a request deadline, its permit remains held
until that thread finishes. Cancellation of the awaiting request does not
pretend to cancel native or threaded work. This avoids orphaned unbounded work
while documenting that Python cannot safely cancel arbitrary native inference.

## Errors, observability, and safety

Every request receives an `X-Request-ID`. Error responses use a stable
`code`, a safe message, and the request ID. Logs and metrics exclude input
text, images, operator tokens, and customer names. Readiness exposes component
availability, schema state, and artifact checksums. Liveness only verifies that
the process can answer.

Operator access fails closed without a configured key. The static token remains
appropriate for this single-operator project. CORS allows configured explicit
origins. Public inference uses body, decoded-image, concurrency, queue, and
in-process rate limits. The rate limiter is deliberately local to this modular
monolith and is documented as a deployment limitation.

## Failure-oriented verification

M1 tests cover migrations, legacy adoption and rejection, constraints,
transaction rollback, idempotency races, authorization, retired biometrics,
anonymous non-persistence, overload, timeout permit retention, model absence,
analytics boundaries, pagination, and error envelopes. PostgreSQL verification
uses Docker only when the daemon is available.
