# TOPPER build progress

## Current status (2026-10-13)

The production-pilot features are implemented. Final production acceptance remains incomplete. This replaces the outdated roadmap that described already-delivered features as missing.

| Milestone | Implemented scope |
|---|---|
| Foundation | Sessions, owner/reviewer permissions, multiple projects, membership revocation, password changes, shared login limits, Alembic through `0006_legacy_studies`, normalized evidence and private artifacts |
| Text evaluation | Corpus BLEU, ROUGE-1/2/L, pinned BERTScore, paired bootstrap intervals, slices and frozen contracts |
| Reliable execution | Local/Celery workers, durable dispatch, leases, heartbeats, fencing, cancellation, retry, checkpoints and heavy-resource routing |
| Image evaluation | Benchmark editor/imports, validated artifacts, CLIPScore, collection FID/Inception Score, feature caches and suitability gates |
| Human evaluation | Frozen stratified studies, blinded assignments, anchored ratings, append-only corrections, independent adjudication and criterion agreement |
| Reporting | Non-waivable evidence/safety gates, quality exceptions, decision sandbox, immutable snapshots and HTML/PDF/JSON exports |
| Generation/operations | Pinned text/diffusion adapters, incremental provenance, runtime telemetry, Compose, backup bundles, restoration and report verification |

## Earlier environment-restricted verification (superseded for frontend)

- TypeScript passed.
- Backend: 25 passed, 2 skipped in 53.12 seconds. Skips require live PostgreSQL/S3; one third-party AnyIO deprecation warning remains.
- API started successfully on `127.0.0.1:8001` using the local configuration.
- Production build, including diagnostic retry: blocked by Windows `spawn EPERM`.
- Frontend startup: `spawn EPERM`; direct startup also returned `listen EACCES` on `127.0.0.1:3000`. Browser checks could not be repeated.
- Docker API access denied; distributed/container checks could not be repeated.
- Actual offline CPU ML rerun passed using cached pinned checkpoints: BERTScore, text generation, tiny synthetic image generation, CLIP/FID/Inception Score, imported-image replay and HTML/PDF/JSON exports. Fresh evidence: `data/verification/ml-7b0aff6e70/verification.json`. Online checkpoint lookup remains blocked by network restrictions.

## Later GitHub publication and frontend hosting

The private repository and free Netlify frontend preview were created after the earlier restricted checks. Fresh dependency installation, normal/static builds, TypeScript/frontend logic and the full backend rerun passed (25 passed, 2 service-dependent skips). The preview does not have an online Python backend. See docs/PUBLICATION.md.

## Existing executable evidence

These previous local runs are not fresh certifications from this retry:

- `data/verification/ml-68ce485c7c/verification.json`: actual CPU BERTScore, text generation, tiny synthetic diffusion, CLIP/FID/Inception Score, imported-image replay and exports. Small synthetic image collections correctly receive FAIL decisions.
- `data/verification/execution-7d729fb2b4/verification.json`: healthy lease preservation across API restart, duplicate delivery/worker termination recovery, cancellation/retry and durable dispatch through broker outage.
- `data/verification/deployment-85b74f7358/verification.json`: PostgreSQL/Celery HTTP workflow, private artifact download and HTML/PDF/JSON exports.

## Remaining acceptance

The later frontend build and 45 local browser checks passed; the hosted frontend preview passed 14 additional checks. See docs/PUBLICATION.md and docs/FRONTEND_VERIFICATION.md. Repeat live PostgreSQL/Redis deployment checks and verify private S3 with real service configuration. Validate CUDA memory, routing and recovery on the intended NVIDIA host. Supply real licensed benchmarks and independent reviewers for scientific acceptance. Configure HTTPS, secure cookies and private credentials before public deployment.

Repeated generation seeds, formal sample-size planning, SSO/MFA, cryptographic report signatures and advanced research features remain deferred. See README.md for usage and limits.
