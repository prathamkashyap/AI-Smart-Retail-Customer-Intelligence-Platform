# Deployment checklist

- [ ] Generate and store a new server-side operator token of at least 32 ASCII characters. Do not use `VITE_*` variables for it.
- [ ] Set explicit `CORS_ORIGINS`; do not use a wildcard for the operator API.
- [ ] Use PostgreSQL with a restricted account, TLS, backups, and an explicit `DATABASE_URL`.
- [ ] Run `python scripts/migrate.py --database-url ...` before starting the application; startup never migrates.
- [ ] Confirm `/ready` reports the expected schema revision and all required trusted model components.
- [ ] Keep runtime databases, journals, face pickles, customer records, datasets, and model artifacts out of Git and application logs.
- [ ] Configure reverse-proxy request limits in addition to the application image/body limits and local rate limiter.
- [ ] Rotate any historically exposed credentials and review historic databases/logs as an operational action. M1 does not claim either action is complete.
- [ ] Do not enable biometric enrollment, identification, webcam matching, or face-embedding persistence.

The single static operator token is an intentional small-project boundary, not
a multi-user identity system. The in-process rate limiter and inference limits
apply per process; a multi-process deployment needs an independently reviewed
abuse-control design.
