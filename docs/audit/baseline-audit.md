# Smart Retail M0 baseline audit

**Baseline** · Local `main`, GitHub `refs/heads/main`, and the cited CI run matched `8a21ce4adbdeb97fd91b6b3199bf2fd44164d592`. The local worktree was clean before creating `codex/smart-retail-m0`. The GitHub Actions run recorded a successful completion for that commit. [Baseline source](https://github.com/prathamkashyap/AI-Smart-Retail-Customer-Intelligence-Platform/tree/8a21ce4adbdeb97fd91b6b3199bf2fd44164d592) · [GitHub Actions run](https://github.com/prathamkashyap/AI-Smart-Retail-Customer-Intelligence-Platform/actions/runs/30215619604)

## Reproduction environment and commands

macOS 27.0.1 arm64, Python 3.12.4 in an isolated virtual environment, Node 20.20.2, npm 10.8.2, Docker Engine 29.8.2, and Docker Compose 5.6.0. The default `python3` was 3.15.0. The baseline backend was exercised in an archive of the verified Git commit with a separate SQLite path. Only the repository-owned baseline model artifacts were used. The tracked SQLite file was inspected read-only and contained rows. Only aggregate table counts were inspected.

| Baseline command | Observed result |
| --- | --- |
| `git rev-parse HEAD`, `git ls-remote origin refs/heads/main` | Same full commit locally and on GitHub. |
| `gh run view 30215619604 --repo prathamkashyap/AI-Smart-Retail-Customer-Intelligence-Platform --json conclusion,headSha,url,status` | Completed successfully for that commit. |
| `python3.12 -m venv .venv`, `.venv/bin/python -m pip install --no-cache-dir -r requirements.txt` | Installed successfully in the isolated archive. Pickles record scikit-learn 1.9.0 and the install resolved 1.9.1. |
| `env -u API_KEY ENVIRONMENT=development DATABASE_URL=sqlite:///./baseline-runtime.db PYTHONPATH=. .venv/bin/python -m pytest -q` | 17 passed, 13 warnings, 9.96 s. |
| `npm ci`, `npm run lint`, `npm run build` in `frontend` | All exited successfully. Lint reported eight unused imports. npm reported five affected packages with high-severity findings. |
| `npm audit --json` in `frontend` | Reported axios, follow-redirects, nanoid, source-map-js, and Vite. Verified the lockfile update using a fresh `npm ci`. |
| `docker info --format '{{.ServerVersion}}'`, `docker compose version` | Daemon reachable. Local image and runtime verification used the M0 revision. |

## Findings

Source paths in this table refer to the baseline. Use `git show 8a21ce4:<path>` to inspect them. Dynamic reproductions used the local archive, fabricated requests or images, and an empty scratch database.

| # | Severity | Finding and reproduction | Baseline source | Disposition |
| --- | --- | --- | --- | --- |
| 1 | High | Confirmed. Product training fits scikit-learn logistic regression on 50 color/spatial patterns per class, 250 total. The artifact contains a logistic regression estimator. | `scripts/train_all_models.py`, `app/models/product_classifier.pkl` | Corrected claims in M0. M2 owns transfer learning and evaluation. |
| 2 | Critical | Confirmed. A blank 224×224 array returned box `(62, 33, 100, 123)`. The fallback always supplied a center box if the cascade returned nothing or was unavailable. | `app/services/cv_service.py` | Removed the synthetic box and tested the actual cascade in M0. |
| 3 | High | Confirmed. Calling product prediction with no artifact returned 0.85 confidence for a label whose reported probability was 0.60. | `app/services/cv_service.py` | Missing or failed classifier now returns 503. |
| 4 | Critical | Confirmed. The frontend sent the same fixed credential found in server defaults, the sample env file and Compose. Anonymous dashboard reads also returned 200 in development. | `frontend/src/services/api.js`, `app/config.py`, `app/main.py`, `.env.example`, `docker-compose.yml` | Removed credentials and default access from M0. Hosted rotation is pending. |
| 5 | Critical | Confirmed by ordering. Face registration mutated the singleton and wrote its pickle before committing the customer row. The original enrollment code was inspected without executing it. | `app/routers/vision.py` | Both biometric routes retired. |
| 6 | High | Confirmed. With the product artifact set to `None`, health returned `Healthy` and `models_loaded: true`. Startup set its flag even when loading failed. | `app/pipeline.py`, `app/main.py` | Per-component availability in M0. Artifact compatibility remains with M6. |
| 7 | High | Confirmed. An empty database returned monthly visits `[14, 18, 22, 26, 30, 0]` and fallback product counts. The frontend included fixed 18.4% growth. The exception handler also lacked its `HTTPException` import. | `app/routers/dashboard.py`, `frontend/src/pages/Dashboard.jsx` | Replaced fabricated values with timestamp-based counts and real empty states. |
| 8 | Medium | Confirmed. Both “not good” and “good” preprocessed to `['good']`. | `app/services/nlp_service.py` | M3 owns preprocessing and retraining together. |
| 9 | Medium | Confirmed by import-time code. The module invoked the NLTK downloader for four resources even with bundled data present. | `app/services/nlp_service.py` | Removed download calls and verified offline container startup in M0. |
| 10 | Medium | Confirmed. The unrelated short message “this” activated greeting because “hi” matched as a substring. | `app/services/chatbot_service.py`, `data/intents.json` | M3 owns grounded retrieval and abstention. |
| 11 | High | Confirmed by source. The upload was read unbounded and images were decoded without an application pixel cap. Text schemas only enforced a minimum length. | `app/routers/vision.py`, `app/services/cv_service.py`, `app/models/schemas.py` | M0 added size limits. M1 owns ingress rate and concurrency limits. |
| 12 | High | Confirmed by source. Async prediction handlers executed synchronous inference and SQL work directly. This was not a load test. | `app/routers/{vision,nlp,chatbot}.py` | Active inference handlers now use worker-thread execution. |
| 13 | High | Confirmed by `git ls-files`. Both `smart_retail.db` and `app/models/face_db.pkl` were tracked. The database contained two customer rows, four visit rows, two review rows, two chat rows, and nine prediction rows. Their provenance was not established. | Runtime paths and `.gitignore` | Both files untracked, ignored, Docker-excluded and preserved byte-for-byte in the workspace. Historical objects still exist. |
| 14 | High | Confirmed with qualification. The suite asserted semantic examples for sentiment and FAQ. It lacked tests for model availability, private reads, upload bounds, seeding, and held-out quality. | `tests/test_*.py` | M0 extends regression coverage. M2/M3 own representative quality evaluation. |
| 15 | High | Confirmed by source. Seeding deleted and committed all rows before inserting synthetic data. The original seeder was not run. | `scripts/seed_database.py` | M0 requires an explicit demo flag and an empty development store. |
| 16 | High | Confirmed. Docker and CI fetched the cascade from an unpinned branch despite a vendored copy. Python dependencies were minimum-only. A frontend lockfile existed but CI installed with `npm install`. | `Dockerfile`, `.github/workflows/deploy.yml`, `requirements.txt`, `frontend/package-lock.json` | Removed downloads, switched CI to `npm ci`, refreshed the lock and constrained OpenCV to the verified major version. M6 owns full locking. |
| 17 | High | Confirmed by configuration. In the absence of a Vite override, the API client targeted the hosted URL even though a local proxy existed. No write was attempted against the hosted service. | `frontend/src/services/api.js`, `frontend/vite.config.js` | Dev mode uses `/api` unconditionally. |
| 18 | High | Confirmed. The README's MobileNetV2 and mature deployment/verification claims exceeded the code. Sentiment training used 26 authored examples. The schema supports SQLite locally, and PostgreSQL was not verified. | `README.md`, `scripts/train_all_models.py`, `requirements.txt` | Corrected current claims. M1/M2/M3/M6 own the future evidence. |

### Claims the evidence ruled out or did not establish

The baseline had no implemented MobileNetV2 classifier, no held-out retail benchmark, and no verified PostgreSQL integration. The assertion that the baseline tests only checked response shape was too broad. Several tests assert specific sentiment or FAQ outputs. Successful CI establishes that its checks passed for the baseline commit. It does not establish live deployment state or key use. The tracked files' presence alone does not establish the involvement of real customers. This audit did not read raw SQLite records or attempt remote requests to protected routes.

The baseline installation also selected OpenCV 5.1, whose installed Python wheel lacked `CascadeClassifier`. OpenCV 4.14 in the M0 check exposed the API and loaded the checked-in cascade. NLTK 3.10.4 refused the group-writable working tree corpus. The application now handles that case without downloading or returning 500. An owner-controlled copy supports full baseline preprocessing.

## M0 verification

| Check | Result |
| --- | --- |
| `env -u API_KEY ENVIRONMENT=development DATA_DIR=<owner-controlled baseline data directory> <Python 3.12 venv>/bin/python -m pytest -q --tb=short` | 36 passed in 14.72 s with 10 warnings. The group-writable checkout also passed with offline NLP fallback enabled. |
| `npm ci`, `npm run lint`, `npm run build`, `npm audit --audit-level=high` in `frontend` | All passed. The audit reported zero vulnerabilities after the lockfile refresh. |
| Chromium against Vite at port 18300 and Uvicorn at port 18000 | Verified the restricted dashboard and logs, disabled customer biometrics, and all three inference flows. Inference used the local proxy despite an explicit sentinel `VITE_API_URL`. The browser sent no operator header and all five scratch tables remained empty. The harness blocked the existing third-party font request. |
| `docker compose config --quiet` | Passed. Port 8000 was in use by a separate stack, so Docker runtime checks used a disposable offline container. |
| `BUILDX_CONFIG=<temporary directory> docker build --progress=plain -t smart-retail:m0-local .` | Built the native ARM64 image. Temporary Buildx state avoided a sandbox write error under the host Docker configuration. |
| Offline `docker run --rm --network none` with tests and scripts mounted read-only, followed by `python -m pytest -q --tb=short` inside the image | The suite passed in Python 3.11.18. The image check covered absence of the SQLite file, face pickle, and local env file. |
| `git diff --cached --check`, staged content scan, Git hash comparison, and compiled frontend bundle scan | Both runtime artifacts were preserved byte-for-byte and excluded from the index. The scan checked staged additions and modifications for disallowed file classes, binary data, the published key and common credential patterns. The browser bundle contained neither the old key nor its header. |

The scikit-learn 1.9.0 artifact versus 1.9.1 runtime warnings remain. These checks establish M0 behavior and basic model execution. Data provenance, calibrated confidence, held-out quality, dependency locking, and production capacity remain later milestones.

**M0 verdict** · Local acceptance passed for review. The live rollout gate remains open pending owner-approved key rotation, deployment verification, and review of historical artifacts. M1 is the next development milestone after review. See the [risk register](risk-register.md#deployment-and-key-rotation) and [acceptance criteria](../acceptance-criteria.md).
