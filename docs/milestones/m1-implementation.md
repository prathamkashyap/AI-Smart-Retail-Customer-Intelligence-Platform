# M1 implementation

M1 establishes a migration-managed, operator-controlled data boundary while
leaving the existing local ML baseline unchanged.

## Delivered

- Alembic revision `20261201_01`, fresh SQLite initialization, compatible
  legacy adoption, and deliberate rejection of unknown/incomplete schemas.
- SQLite foreign-key enforcement, bounded PostgreSQL pooling, UTC timestamp
  defaults, confidence/type/status constraints, and query-pattern indexes.
- Versioned `/api/v1` routes with temporary compatibility aliases, typed
  request/response models, uniform safe errors, request IDs, pagination and
  date-range validation.
- Operator-only customer-code registration and idempotent check-ins. No image,
  face, biometric, or webcam data participates in this flow.
- The idempotency key has both request replay semantics and a database unique
  constraint; a two-session SQLite race test verifies that exactly one event
  survives a concurrent duplicate submission.
- Operator-only persistence and analytics. Anonymous inference continues to
  retain no submitted image, review text, or chat text.
- Bounded AnyIO thread execution for synchronous models, local rate limiting,
  timeouts, overload responses, readiness metadata, artifact checksums, and
  no fabricated model fallback.
- Grouped daily/monthly analytics with distinct total, unique, and returning
  customer semantics. Synthetic demonstration data remains explicitly separate.

## Deliberate limits

The static operator token and local rate limiter are suitable only for the
single-operator scope. A timed-out native/threaded inference operation cannot
be forcibly stopped safely; its admission permit stays held until it exits.
The API reports that distinction rather than pretending the work was cancelled.
Shutdown waits up to the configured execution deadline for admitted workers,
then logs a bounded pending-worker count; it never claims to cancel native work.
