# AI Smart Retail & Customer Intelligence Platform

An experimental retail intelligence application built with FastAPI, SQLAlchemy, OpenCV, scikit-learn, NLTK, and React. The V2 upgrade starts with a baseline audit and safety fixes. The current models are small demonstrations with no held-out retail benchmark.

| Demo | Current implementation |
| --- | --- |
| Product classification and visual search | Frozen ImageNet-pretrained MobileNetV2 backbone exported to ONNX, served via `onnxruntime` with a checksum-verified catalog index and a linear head trained on the Amazon Berkeley Objects (ABO, CC BY 4.0) dataset. Artifacts live outside Git under `app/models/`; without them the routes return HTTP 503 rather than use any synthetic fallback. |
| Review sentiment | TF-IDF (1–3gram) + logistic regression with balanced class weights, trained on the Amazon Reviews 2023 dataset (60k/7.5k/7.5k `parent_asin`-grouped split, negation-preserving preprocessing). Measured test macro-F1 0.725 / accuracy 0.870 — below the 0.80 target; see `docs/models/sentiment-m3.md`. |
| Store FAQ | Versioned BM25 knowledge base (`data/kb/v1/`) with cited answers and explicit abstention below a score threshold. The answers describe a fictional store. |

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

Vite development requests use the local `/api` proxy without requiring `VITE_API_URL` or production credentials. **Live demo:** [UI](https://smart-retail-v2-ui.vercel.app) · [API](https://smart-retail-v2-api.onrender.com) (Render Free — spins down after inactivity; first request may take ~50 s). The live backend runs without `VISION_*` artifacts, so product classification/visual search return HTTP 503 there by design; anonymous sentiment, chatbot, and the operator-gated retail analytics boundary are live. For production builds, supply `VITE_API_URL` via build-time environment variables, or use `VITE_API_URL=/api npm run build` for a local production preview. Keep all operator credentials out of `VITE_*` variables and frontend files. [Local UI](http://localhost:3000) · [Local API documentation](http://127.0.0.1:8000/docs)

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

The seeder requires an empty development database. The shipped sentiment and FAQ
artifacts support their demonstrations. Product vision requires the separately
documented, checksum-verified M2 artifacts; never substitute the retired
synthetic classifier.

## API

| Route | Access |
| --- | --- |
| `GET /health`, `GET /ready`, `GET /live` | Public model/schema health, deployment readiness, and process liveness. |
| `POST /classify-product`, `POST /visual-search` | Public genuine product classification and catalog retrieval, one decoded multipart `file`, at most 5 MiB and 12 megapixels. Both return explicit HTTP 503 until the verified M2 ONNX/catalog artifacts are provisioned via the `VISION_*` environment variables. |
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

M2 references: [initial audit](docs/milestones/m2-audit.md), [genuine vision contract and measured results](docs/models/vision-m2.md), and [browser smoke setup](docs/testing/browser-smoke.md).

Measured M2 results (ABO test split, group-disjoint; details and caveats in `docs/models/vision-m2.md`): MobileNetV2-head test accuracy 0.977, macro-F1 0.855 (HSV+logreg baseline macro-F1 0.474); visual-search Recall@1/@5/@10 0.143/0.238/0.281 against the shipped 36k-image catalog; out-of-scope rejection 80.1% at a threshold keeping 93.2% of known items. Latency (Apple Silicon, not Render): model-only p50 17.8 ms; end-to-end p50 26.6 ms.

M3/M4 references: [sentiment + assistant results](docs/models/sentiment-m3.md) and [UCI Online Retail II analytics](docs/models/retail-m4.md) — operator-only routes; measured M4 highlights: RFM over 5,942 identified customers (22.77% of lines null-customer, excluded and reported); Apriori top-200 rules 100% lift>1 on chronological holdout; recommendation eval CF-SVD P@5 0.078 vs popularity 0.042; weekly demand forecast Ridge beats seasonal-naive on aggregate WAPE (0.791 vs 0.916) with per-series fallback. Revenue is nominal GBP, not profit; ~2 years of data limits yearly seasonality.

## Licensing and Third-Party Notices

First-party source code in this repository is licensed under the [MIT License](LICENSE). Third-party dependencies, preserved upstream notices (including the Intel License Agreement for the Haar Cascade and the Princeton WordNet 3.0 License), runtime font attribution, dataset terms (ABO CC BY 4.0, UCI Online Retail II CC BY 4.0, Amazon Reviews 2023 research-only), and excluded components (bundled NLTK `stopwords`, `punkt`, `punkt_tab`, and legacy model/starter assets) remain governed by [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Author

Pratham Kashyap · B.Tech CSE (AI & ML), VIT Bhopal University · [GitHub](https://github.com/prathamkashyap)
