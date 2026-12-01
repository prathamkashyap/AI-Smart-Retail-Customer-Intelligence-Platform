# M0 risk register

Status refers to the local remediation branch unless explicitly marked live. Severity reflects impact on the application and the credibility of portfolio claims.

| Risk | Severity | Status | Owner and verification |
| --- | --- | --- | --- |
| Published key and anonymous access to stored records or writes | Critical | Local mitigation. Live exposure and rotation unverified. | M0 rollout owner. Reject missing, obsolete and invalid keys. Inspect a fresh browser bundle. Verify anonymous calls create no records. |
| Biometric processing, false face detections and non-atomic enrollment | Critical | Retired locally. Prior deployments and existing artifacts require owner review. | M0 rollout owner. Both legacy routes return 410 with and without authorization. Verify no browser camera or upload action and no biometric artifact loading. |
| Runtime data and face encodings in Git, old clones and images | High | Untracked locally. Historical copies remain. | Repository and deployment owners. Preserve original files, inspect history and previous release artifacts privately, and decide on any external cleanup with approval. |
| Unvalidated vision models and synthetic training patterns | High | Arbitrary fallback removed. Real-world accuracy and unknown rejection remain open. | M2. Freeze a held-out retail split, report results versus the classical baseline, and require confidence calibration before making accuracy claims. |
| Silent artifact load failures and pickle compatibility | High | Per-component availability added. Legacy serialization remains. | M2/M6. Test missing or corrupt artifacts with trusted fixtures. Pin compatible dependencies and verify artifact hashes and provenance. |
| Fabricated dashboard figures and legacy row provenance | High | Fabricated defaults removed. Existing rows can include synthetic or low-quality legacy predictions. | M1/M4. Compare API counts to fixture rows and use an isolated, labeled dataset for public analytics. |
| Public inference load and upload abuse | High | Request, image and text limits and sync handlers added. Rate, timeout and concurrency policy remain open. | M1/M6. Verify true ingress limits and bounded worker capacity on staging. |
| Destructive demo seeding | High | Development-only, empty-store guard added. | M0. Test a second run on a populated scratch database and compare row values. |
| Frontend dependency advisories and unpinned runtime resolution | High | Advisory-driven lock refresh completed. Docker uses repository data. Full Python and base-image locking remains open. | M6. Reproduce fresh installs and image build across supported targets. |
| Sentiment negation and ungrounded FAQ answers | Medium | Open. Startup network downloads removed. | M3. Measure negation examples, confusing short queries, source fidelity and abstention on a frozen test set. |
| Wrong dev target or unsafe rollback | High | Dev forces the local proxy. Production host and rollback protections remain unverified. | M0 rollout owner and M6. Verify the served revision and environment-specific URLs. |

## Deployment and key rotation

1. Treat the historical key as exposed. If any hosted backend or integration still accepts it, revoke it immediately. Restrict the old demo while awaiting an approved rollout when the service cannot safely revoke the old default by configuration.
2. Configure a newly generated independent key only in the backend secret store and any approved operator client. If operators do not need access, leave the key unset on the new backend. Remove copies from frontend settings, build variables and automation settings. The patched backend disables short keys, including the previously published value.
3. Review the hosted database mount and separate synthetic demo data from private analytics. Keep historical databases, encodings, logs, and images under access control. Check previous deployment and rollback URLs for exposure and agree on any cleanup with the owner. Untracking files does not remove old Git objects, forks, clones, or built images.
4. Deploy the reviewed backend before the matching browser build, following owner approval. Verify missing, retired and invalid keys against a safe staging dataset. Confirm public inference is stateless, both biometric endpoints return 410, protected reads return 401, and the new key works from an operator client only. Scan the served assets and check service and rollback versions.
5. Record which services and URLs were verified, the deployment revision and rotation completion. Do not record key values in the handoff.

Hosted services and credentials were outside the local verification. Live safety remains unverified.
