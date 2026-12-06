# Smart Retail V2 roadmap

M0 is the review checkpoint for this branch. The later milestones describe intended work and require separate scope approval.

| Milestone | Five work items | Evidence to review |
| --- | --- | --- |
| M0 · Baseline and safety | Reproduce the baseline. Audit source and claims. Disable biometric enrollment and matching. Restrict privileged access and document key rotation. Untrack runtime files while preserving originals. | Baseline commands, defect reproductions, regression results, reviewed Git diff, and separate live rollout status. |
| M1 · Backend and database | Implemented and locally verified: Alembic migrations, static operator authorization, opt-in customer-code check-ins, bounded inference, and persisted-event analytics. | SQLite and isolated PostgreSQL migrations, legacy adoption, privacy, rollback, concurrency, frontend checks, and browser smoke passed locally. Production rollout remains a separate approval gate. |
| M2 · Computer vision | Select licensed retail data. Freeze non-overlapping splits. Compare a pretrained model with the classical baseline. Export and benchmark inference. Add visual search and validation-based rejection. | Dataset manifest, held-out report, failure examples, model version and latency. |
| M3 · NLP and support | Select licensed reviews. Preserve negation and align training and inference. Benchmark sentiment and aspect extraction. Version the offline FAQ corpus. Measure retrieval and abstention. | Fixed held-out metrics and sourced answer and abstention cases. |
| M4 · Retail intelligence | Import documented transaction and stock data. Build loyalty segmentation. Backtest forecasting. Evaluate recommendations and market baskets. Surface traceable alerts. | Time-split baselines and reproducible insight calculations. |
| M5 · Frontend | Modernize routes and responsive layout. Add date filters and data states. Surface availability. Provide safe sample flows. Verify end-to-end accessibility and public/operator boundaries. | Browser checks across phone and desktop, plus sample and restricted flows. |
| M6 · Model operations and deployment | Lock runtime dependencies. Track model provenance, changes and compatibility. Add latency, availability and drift signals. Strengthen CI and release checks. Verify Render and Vercel staging. | Reproducible builds, published evaluation evidence and passing deployment smoke tests. |
| M7 · Portfolio release | Reconcile docs with source. Document measured results and limitations. Prepare a public demo walkthrough. Request independent review. Release with owner approval. | Reviewed release diff, public demo audit and reproducible benchmark links. |

Use a representative subset of a licensed dataset with a recorded version, data license, split and redistribution policy. Hold out evaluation data before choosing thresholds. Establish baseline accuracy and runtime before setting final target values.
