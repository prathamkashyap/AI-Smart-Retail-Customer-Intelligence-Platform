# Database migrations

M1 uses Alembic and does not create or alter the schema during application
startup. PostgreSQL is the production reference dialect; SQLite is the local
development option. PostgreSQL 16 is the M1 compatibility reference; final
local acceptance used PostgreSQL 16.16.

## Explicit commands

Create or advance a known development database only by supplying its complete
URL:

```bash
python scripts/migrate.py --database-url sqlite:////absolute/path/to/retail.db
python scripts/migrate.py --database-url postgresql+psycopg://user:password@host/database
```

For fixtures, add `--disposable`. SQLite fixture paths must then be directly
under `/private/tmp` and start with `smart-retail-m1-`. The command rejects an
empty URL and the repository's preserved `smart_retail.db`. It snapshots the
preserved runtime database and face pickle before and after the operation and
fails if either changes.

## Legacy adoption

Revision `20261201_01` creates an empty schema or adopts a complete M0-style
schema by adding provenance, idempotency, check constraints, and indexes. It
does not stamp incomplete schemas. A legacy store must have all five historic
tables and their required columns; otherwise migration fails with a clear
incompatibility error. Test adoption only against a disposable copy.

SQLite DDL is not fully transactional, so the safe recovery path is a verified
backup, not downgrade. The M1 migration deliberately has no downgrade action.
Alembic temporarily leaves SQLite foreign-key enforcement off only while it
batch-rebuilds legacy tables; normal application/test engines enable it on
every connection, and the legacy-adoption test verifies the resulting foreign
key rejects an invalid visit.
