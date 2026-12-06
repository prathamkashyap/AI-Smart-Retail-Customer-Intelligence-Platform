# Browser smoke tests

M2 commits a Chromium Playwright smoke suite at `frontend/e2e/smoke.spec.js`.
It starts Vite on loopback and intercepts only public API responses, so UI
states and browser credential behavior are deterministic. Backend pytest covers
the actual server authorization and anonymous-persistence boundary separately.

## Install and run

```sh
cd frontend
npm ci
PLAYWRIGHT_BROWSERS_PATH=/private/tmp/smart-retail-playwright npx playwright install chromium
PLAYWRIGHT_BROWSERS_PATH=/private/tmp/smart-retail-playwright npm run test:e2e
```

For requests not intercepted by the spec (e.g. `/api/v1/dashboard/logs`), run an
isolated backend on loopback with a disposable database — never the protected
`smart_retail.db`:

```sh
cd ..
env -u API_KEY ENVIRONMENT=development \
  DATABASE_URL=sqlite:////tmp/smart-retail-e2e-smoke.db \
  .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Coverage

The suite covers anonymous dashboard restriction (401 rendered as an operator
notice, no fabricated stats), sentiment inference rendering, retired biometric
routes returning HTTP 410, structured API error rendering without fabricated
results, browser image-file validation, visual-search rendering, reset behavior,
and absence of `X-API-Key`/`Authorization` headers on public browser requests.

Server-side guarantees verified outside the browser: anonymous sentiment and
other public inference submissions are not persisted (`record_sentiment` runs
only for operator-authorized requests), and no operator token or privileged
credential exists in `frontend/src` (grep-verified; only `VITE_API_URL` is
referenced).

## Verification result (2026-12-06, Apple Silicon arm64, macOS)

- `npx playwright install chromium` — Chromium 143.0.7499.4 + headless shell +
  ffmpeg downloaded to `PLAYWRIGHT_BROWSERS_PATH`.
- Isolated backend: `uvicorn app.main:app` on `127.0.0.1:8000`,
  `DATABASE_URL=sqlite:////tmp/smart-retail-e2e-smoke.db`,
  `ENVIRONMENT=development`, `API_KEY` unset. `/health` → 200 (`Degraded`;
  `product_vision` artifact absent as expected in M2a).
- `npm run test:e2e` — **4 passed, 0 failed** (5.4s). Two initial strict-mode
  locator violations in the spec itself (`getByText('Positive')` and
  `getByText('SOFA')` matched static page copy) were fixed with exact-text and
  role-based locators; no application code was changed.
