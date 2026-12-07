# Working in Smart Retail

## Repo shape
- Python FastAPI backend in `app/`, entrypoint `app.main:app`. Routers mount under `/api/v1`.
- React + Vite frontend in `frontend/`. Dev server proxies `/api` to the local API; no `VITE_API_URL` needed locally.
- Alembic migrations in `alembic/`; run explicitly via `scripts/migrate.py --database-url <url>`. Startup never mutates the schema (`app/main.py:HEAD_REVISION = "20261206_02"`).
- Data/seeding scripts in `scripts/`. Tests in `tests/` (disposable temp SQLite by default).

## Developer commands (run from repo root unless noted)

Backend:
```
python -m pytest -q
python scripts/migrate.py --database-url sqlite:////absolute/path/to/dev.db
DATABASE_URL=sqlite:////absolute/path/to/dev.db python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
CI runs `PYTHONPATH=. pytest -v`. The PostgreSQL integration test (`tests/test_postgresql_integration.py`) is opt-in: it skips unless `POSTGRES_TEST_URL` points at a disposable, already-migrated database.

Frontend (`cd frontend`):
```
npm ci
npm run lint        # oxlint src
npm run typecheck   # tsc --noEmit
npm run test        # vitest run
npm run build       # vite build (supply VITE_API_URL at build time; never in VITE_* for secrets)
npm run test:e2e    # Playwright
```

Docker:
```
docker compose up --build   # API loopback 8000, frontend loopback 3000
docker compose config --quiet
```

Order when it matters: migrate an explicit, known database first, then start the API. For verification: `lint -> typecheck -> test -> build` (matches CI).

## Protected / never-commit items
- Never open, read, hash, copy, restore, regenerate, or deserialize `smart_retail.db`, `app/models/face_db.pkl`, or anything under `/private/tmp/smart-retail-runtime-recovery-20261201/` (now archived under `~/Library/Application Support/SmartRetail/recovery-archive/`). Use new disposable databases and synthetic fixtures for tests and migrations.
- Do not commit databases, journals, face encodings, `.env`, PDFs, assessment material, or private datasets. `.env`, `*.db`, `*.onnx`, `*.pt`, `*.pth`, `*.h5`, `data/cache/`, `frontend/dist/`, `frontend/node_modules/` are gitignored.
- Review staged paths and contents before every commit. Keep unexpected data in place and ask the owner before deleting or rewriting history.

## Environment and secrets
- Copy `.env.example` to a local, ignored `.env` for local runs. Generate the operator key with `openssl rand -hex 32`; set it in the backend environment only — never in `VITE_*` variables or browser code.
- `API_KEY` is rejected if shorter than 32 chars or non-ASCII (the formerly published key is invalid by design).
- Product vision needs externally provisioned, hash-verified artifacts via `VISION_MODEL_PATH`/`VISION_MODEL_SHA256`, `VISION_CATALOG_INDEX_PATH`/`VISION_CATALOG_INDEX_SHA256`, `VISION_CATALOG_MANIFEST_PATH`. Without them, classification/visual-search return HTTP 503 — never substitute the retired synthetic classifier. Never expose artifact paths/hashes to browser config.
- NLTK uses three hash-verified bundled archives copied to an owner-only local cache; no startup download; `NLTK_DATA_DIR` may point to an owner-only pre-provisioned directory. The repo tree is never an NLTK runtime path.

## Security boundaries (do not weaken)
- Biometric enrollment/identification routes are retired and return HTTP 410.
- Public inference routes are stateless; anonymous submissions are not persisted.
- Operator writes/analytics reads require `X-API-Key` server-side.
- Customer biometric enrollment and identification stay disabled in public builds.

## Git and release
- Milestones M0–M7 are complete on clean rewritten history (`codex/smart-retail-m0` through `codex/smart-retail-m7`); live deployments run on isolated Render (`smart-retail-v2-api`) and Vercel (`smart-retail-v2-ui`) resources.
- No commit, push, merge, tag, release, deployment, history rewrite, or visibility change without explicit approval.
- Never include `Generated with` or `Co-Authored-By` trailers in any commit message.
- Keep `Smart_Retail_Antigravity_Handoff.md` outside the repository.

## Stack
- FastAPI, SQLAlchemy 2, Alembic, OpenCV headless, ONNX Runtime, scikit-learn, NLTK, React 19 + Vite + TanStack Query. Python 3.12 preferred; CPU-friendly; no paid LLM APIs, no Redis/Kafka/Kubernetes without demonstrated need.
- Keep the API modular; prefer the current stack.

## References
- `docs/roadmap-v2.md` (milestones M0–M7), `docs/acceptance-criteria.md` (gates/targets), `docs/architecture-v2.md`, `docs/audit/baseline-audit.md`, `docs/audit/risk-register.md`, `docs/models/vision-m2.md`, `docs/models/sentiment-m3.md`, `docs/models/retail-m4.md`, `docs/testing/browser-smoke.md`, `docs/database/migrations.md`, `docs/api/contracts.md`, `docs/security/deployment-checklist.md`.
- Handoff plan (kept out of the repo): `/Users/prathamkashyap/Documents/Coding.nosync/projects/Smart_Retail_Antigravity_Handoff.md`
