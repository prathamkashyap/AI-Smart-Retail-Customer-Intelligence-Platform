# Smart Retail V2 acceptance criteria

## M0 local review

- Record the exact local and GitHub main baseline, environment, original test and frontend results, and relevant Docker results or blockers.
- Reconcile documented claims with code and published artifacts. Give every finding a severity, owner and verification method.
- Safely retire both biometric routes for every caller and remove capture and enrollment from the browser. A blank-image detector test must return no boxes.
- Require valid server-side authorization on all analytics reads. Reject the formerly published key and keep valid credentials out of browser bundles. Verify that anonymous inference writes no review, chat or prediction records.
- Preserve existing local data and exclude runtime databases, their journals, and face encodings from Git additions and Docker images. Confirm demo seeding refuses existing rows.
- Model health must report a missing artifact, and product inference must fail with 503 if it cannot produce model probabilities. Empty dashboards must report zero stored counts.
- Bound public inference requests and validate oversized JSON, multipart bodies and decoded images. Verify the local dev proxy targets the local API.
- Deliver the reviewed M0 branch and evidence for user review. The local gate and live rollout have separate verdicts.

## Live rollout

Require approval before making changes to the deployment. Rotate or remove the exposed key, verify both deployed services against the reviewed revision, and check that a fresh browser bundle contains no privileged credential. Inspect restricted route status, persistence behavior, previous deployment or rollback URLs, and history exposure as described in the [risk register](audit/risk-register.md#deployment-and-key-rotation).

## M1 local review

- Run an explicit Alembic migration against fresh disposable SQLite and PostgreSQL databases. Do not migrate the preserved runtime database.
- Demonstrate compatible legacy adoption and clear rejection of incomplete legacy schemas on disposable copies only.
- Verify constraints, transaction rollback, check-in idempotency conflicts, authorization, anonymous non-persistence, retired biometric routes, and bounded inference recovery.
- Verify actual grouped analytics, UTC period boundaries, empty results, deterministic pagination, and synthetic-data provenance.
- Require a clean staged-path and secret review. PostgreSQL or browser gates that were not actually run keep the milestone partially verified.

### M1 final verification status

- SQLite migrations, data preservation, constraints, rollback, idempotency,
  concurrent duplicate handling, API boundaries, bounded inference, analytics,
  frontend lint/build, and isolated Chromium browser smoke passed locally.
- PostgreSQL 16.16 verification passed on a disposable Docker container bound
  only to localhost, using a tmpfs data directory, no persistent volume, and
  temporary credentials. Fresh/repeat migrations, schema inspection, rollback
  policy, legacy adoption, constraints, transactions, concurrent idempotency,
  API authorization, anonymous non-persistence, analytics, filtering, and
  pagination were exercised by five PostgreSQL integration tests.
- The complete backend suite passed 54 tests with that explicit disposable URL;
  SQLite migration/regression, frontend lint/build/audit, and isolated Chromium
  smoke had already passed. M1 is fully verified locally. Deployment and
  external operational actions remain separate gates.

## V2 release targets

| Area | Acceptance |
| --- | --- |
| Backend | Aim for 100+ meaningful automated tests and at least 85% backend coverage, with authentication, persistence, availability, and privacy paths covered. |
| Vision | Beat the classical baseline on the same held-out retail split. Publish rejection behavior and image inference p95 under 500 ms on documented hardware. |
| NLP and support | Target sentiment macro F1 of 0.80 on a fixed held-out set and lightweight text inference p95 under 200 ms on documented hardware. Report aspect performance, FAQ retrieval quality and abstention results. |
| Forecasting | Compare out-of-time results with a seasonal naive baseline. Record the metric, horizon, cutoffs, and variance across backtests. |
| Recommendations | Improve over popularity on chronological holdout. Report Precision@K, Recall@K and NDCG@K with catalog coverage and cold-start behavior. |
| Public product | Use sourced or explicitly labeled synthetic statistics. Exercise sample inputs and prove public demo isolation in browser and API checks. |
| Release | Run CI, locked installs and deployment smoke checks. Document benchmark limitations and require independent review. |

These are V2 targets. M0 results are baseline evidence only.
