# Working in Smart Retail

- Keep changes within the approved milestone in [the V2 roadmap](docs/roadmap-v2.md). Review existing work and verify the current branch and remote baseline before changing release branches.
- Do not commit secrets, runtime databases or journals, face encodings, customer data, private datasets, or assessment material. Review staged paths and contents before committing. Keep unexpected data in place and ask the owner before deleting it or rewriting history.
- Keep the public inference routes stateless for anonymous callers. Require server-side authorization for stored records and operator writes. Keep customer biometric enrollment and identification disabled in public builds.
- Use trusted, locally provisioned model artifacts. Never deserialize a model supplied by an API caller or an untrusted source. Keep training separate from inference and document data provenance, splits, and benchmark limits.
- Run `python -m pytest -q`, `npm ci`, `npm run lint`, and `npm run build` in their documented directories. Attempt Docker validation when available. Record commands, actual results, and blockers in the milestone handoff.
- Keep the API modular and prefer the current stack. Obtain authorization before deploying, changing repository visibility, or pushing unreviewed work to main.
