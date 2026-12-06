# M1 review

## Security boundary

Public inference is stateless and accepts bounded input only. Stored customer
records, check-ins, reviews, logs, and analytics require server-side operator
authorization and fail closed without a configured key. Retired biometric
routes return HTTP 410 under both prefixes.

## Data safety

Migration commands require an explicit URL. Disposable SQLite tests are
constrained to named temporary targets; the preserved runtime database is
rejected. Migration and integration fixtures snapshot runtime-artifact hashes
before and after each operation. The application no longer needs a mutable
face-pickle data store and does not deserialize it during M1 work.

## Open concerns

- PostgreSQL migration behavior required a live disposable PostgreSQL
  verification; final acceptance completed it on PostgreSQL 16.16. See
  `m1-verification.md` for the isolated container configuration and results.
  before production acceptance.
- Existing model artifacts may emit scikit-learn version warnings; M1 records
  artifact checksums/readiness and does not regenerate the baseline models.
- Token rotation and historical data review remain external owner actions.
