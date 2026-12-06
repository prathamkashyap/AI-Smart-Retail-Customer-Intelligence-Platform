# AI Smart Retail & Customer Intelligence Platform

An experimental retail intelligence application built with FastAPI, SQLAlchemy, OpenCV, scikit-learn, NLTK, and React. The V2 upgrade starts with a baseline audit and safety fixes. The current models are small demonstrations with no held-out retail benchmark.

| Demo | Current implementation |
| --- | --- |
| Product classification | Logistic regression over HSV histograms and grayscale spatial features, trained on 250 synthetic patterns across five labels. Its probabilities are uncalibrated. |
| Review sentiment | TF-IDF and logistic regression trained on 26 authored examples, with a lexicon fallback. |
| Store FAQ | Phrase and keyword rules, with a TF-IDF intent classifier trained on the patterns in `data/intents.json`. The answers describe a fictional store. |

Customer biometric enrollment and identification are disabled. The browser supports anonymous inference without storing submissions in the application database. Stored analytics and inference logging are operator functions.

## Run locally

Use Python 3.11 or 3.12 and Node.js 20.19+ or 22.12+ within a supported Node release. From the repository root, run the API on loopback.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/migrate.py --database-url sqlite:////absolute/path/to/retail-dev.db
DATABASE_URL=sqlite:////absolute/path/to/retail-dev.db python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, run:

```sh
cd frontend
npm ci
npm run dev
```

Vite development requests use the local `/api` proxy without requiring `VITE_API_URL` or production credentials. Hosted deployment is currently pending (legacy deployment URLs are retired; fresh Render and Vercel resources are deferred to M6). For future production builds, supply `VITE_API_URL` via build-time environment variables, or use `VITE_API_URL=/api npm run build` for a local production preview. Keep all operator credentials out of `VITE_*` variables and frontend files. [Local UI](http://localhost:3000) · [Local API documentation](http://127.0.0.1:8000/docs)

The app uses three hash-verified, bundled NLTK archives without downloading on startup. By default they are copied into an owner-only local cache; `NLTK_DATA_DIR` may instead point to an owner-only pre-provisioned directory containing the documented archives. The group-writable repository tree is never used as an NLTK runtime path.

The optional server-only `API_KEY` enables operator access. Set a freshly generated value in the backend environment or an ignored local `.env`. `openssl rand -hex 32` generates a suitable key. Privileged routes return HTTP 401 when there is no valid key. Application startup never mutates the schema: migrate an explicit, known database first.

### Docker Compose

```sh
docker compose up --build
```

Compose binds the API to loopback port 8000 and the frontend to loopback port 3000. It uses a separate named volume for the API database. Stop the stack with `docker compose down` to retain the volume. To create isolated synthetic data outside Compose, use an unused path.

```sh
python scripts/migrate.py --database-url sqlite:////absolute/path/to/demo.sqlite
ENVIRONMENT=development DATABASE_URL=sqlite:////absolute/path/to/demo.sqlite python scripts/seed_database.py --demo
```

The seeder requires an empty development database. The shipped model artifacts already support the demos. Use only the trusted artifacts shipped by the repository or produced locally by `scripts/train_all_models.py`.

## API

| Route | Access |
| --- | --- |
| `GET /health`, `GET /ready`, `GET /live` | Public model/schema health, deployment readiness, and process liveness. |
| `POST /classify-product` | Public experimental classification, one multipart `file`, at most 5 MiB and 12 megapixels. A missing or failing classifier returns HTTP 503. |
| `POST /analyze-sentiment` | Public demo, `text` up to 4,000 characters. |
| `POST /chatbot` | Public fictional-store FAQ, `message` up to 2,000 characters. |
| `POST /customers`, `POST /customers/{code}/check-ins` | Operator-only voluntary customer-code registration and idempotent loyalty check-ins. |
| `GET /dashboard/{stats,visits,reviews,logs}` | Requires the server-side operator key via `X-API-Key`. |
| `POST /register-customer`, `POST /recognize-face` | Retired in M0. Both return HTTP 410. |

An operator can include `X-API-Key` on the three inference routes to record the result. Authorized review and chat requests also store their submitted text. Use synthetic or approved data in a demo environment.

## Checks

```sh
python -m pytest -q
npm --prefix frontend run lint
npm --prefix frontend run build
docker compose config --quiet
```

See the [baseline audit](docs/audit/baseline-audit.md), [risk register](docs/audit/risk-register.md), [V2 architecture](docs/architecture-v2.md), [roadmap](docs/roadmap-v2.md), and [acceptance criteria](docs/acceptance-criteria.md). Review the [deployment and key rotation checklist](docs/audit/risk-register.md#deployment-and-key-rotation) before exposing this revision publicly.

M1 references: [migration guide](docs/database/migrations.md), [API contracts](docs/api/contracts.md), and [deployment checklist](docs/security/deployment-checklist.md).

## Licensing and Third-Party Notices

This repository does **not** carry a blanket open-source license; rights and provenance for the baseline codebase, bundled NLTK corpora (`stopwords`, `punkt`, `punkt_tab`), legacy model pickles, and starter assets remain unestablished or restricted. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for preserved third-party licenses (including the Intel License Agreement for the Haar Cascade and the Princeton WordNet 3.0 License), runtime font attribution, dependency licenses, and redistribution exclusions.

## Author

Pratham Kashyap · B.Tech CSE (AI & ML), VIT Bhopal University · [GitHub](https://github.com/prathamkashyap)
