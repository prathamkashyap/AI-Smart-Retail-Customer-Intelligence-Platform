# Smart Retail V2 architecture

## M0 boundary

```mermaid
flowchart LR
    Browser["Public React demo"] --> API["FastAPI"]
    Operator["Operator client"] --> Auth["Server-side authorization"]
    Auth --> API
    API --> Inference["Vision, review sentiment, store FAQ"]
    API --> Analytics["Restricted analytics and persistence"]
    Analytics --> Store[("SQLite")]
    Inference --> Artifacts["Trusted artifacts and bundled FAQ"]
    Training["Offline training"] --> Artifacts
```

The public product, review and FAQ routes return responses without recording submissions. A valid server-only operator key grants access to stored analytics and authorizes persistence for inference requests. Protected responses do not belong in a shared cache. Public inference has request and input limits. FastAPI runs blocking inference and synchronous SQL work on worker threads. Both legacy biometric routes return 410 and the public frontend collects no biometric input.

SQLite remains the local store. The API reads older SQLite records through the existing schema. It no longer reads or writes a biometric pickle. The Compose database lives in a named volume and uses the same schema. Existing local databases remain available to their owners via `DATABASE_URL`.

## Target architecture

| Area | Target |
| --- | --- |
| Backend and persistence | A single FastAPI deployment with bounded inference, structured errors, authenticated operator access, migration-managed SQLAlchemy, PostgreSQL in deployment, and SQLite for local development. |
| Catalog vision | Train a lightweight pretrained model offline and export an inference artifact. Compare with the classical baseline on the same split. Add embeddings for visual search and select an unknown-rejection threshold on validation data. |
| Customer intelligence | Voluntary loyalty check-ins, pseudonymous identifiers and restricted transaction data. Compute RFM features on the historical window and validate clustering before naming segments. |
| Review and support | Evaluate a small sentiment baseline and aspect extraction on documented data. Serve versioned FAQ sources with citations and abstention. |
| Retail analytics | Derive insights from timestamped transactions and inventory. Evaluate demand against a seasonal naive baseline and recommendations against popularity. Avoid leakage using chronological splits. |
| Web experience | Shareable views, global date filters, model status, responsive dashboards and sample inputs. Use a dedicated demo dataset for any public analytics. |
| Model operations | Version artifact provenance, schemas, data splits and metrics. Add smoke tests, latency and readiness instrumentation, and a reviewed release process. |

Artifact permissions, lineage, and compatibility belong to deployment configuration. Training jobs produce artifacts separately from the API. Hosted operator access, raw-data retention, and shared-cache configuration are deployment gates. See [acceptance criteria](acceptance-criteria.md).
