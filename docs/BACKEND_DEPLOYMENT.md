# Backend-connected deployment

The hosted application is live at https://topper-model-evaluation.netlify.app with FastAPI at https://topper-api.onrender.com. Render's free Python blueprint passed semantic validation. Dedicated Netlify PostgreSQL has verified TLS/write access and schema `0007_artifact_objects`. The account has a hard credit limit with auto top-up disabled; no paid plan was enabled.

## Hosting layout

- Netlify: the existing frontend, with the Next.js adapter and same-origin API proxy after cutover.
- Render: a free Python 3.11 service running FastAPI and the local CPU evaluator.
- Netlify PostgreSQL: persistent accounts, experiment evidence, reports and bounded private artifact objects.

The `database` artifact backend stores validated, checksum-protected objects in `artifact_objects` using additive migration `0007_artifact_objects`. It preserves the 8 MB limit, private owner/project authorization, account-bound download tickets, and rejection of overwrites. Application restarts do not depend on files on the temporary Render disk. Existing local and S3 backends remain available.

For this small deployment, database artifacts avoid another storage account. For large image collections or sustained artifact traffic, select private S3 storage and migrate the objects explicitly. PostgreSQL backups now include database-stored objects; the local SQLite artifact bundle continues to support local filesystem objects only. Do not change storage backends without migrating existing artifacts.

## Private configuration

Runtime database credentials, the random initial owner password and artifact-signing key are stored only in ignored `.cache/hosted/` files and supplied privately to the hosting service. No credentials are printed, committed, included in frontend variables or copied into team-video sources. The local CLI token remains in Render's user configuration, outside the repository.

`python -m backend.deploy` validates non-demo mode, secure cookies, exact HTTPS origin, persistent PostgreSQL/TLS, database or private S3 artifacts, private bootstrap/signing values and valid ports. The free profile uses local CPU execution with optional heavyweight ML disabled. Imported-output BLEU/ROUGE evaluation and human evidence remain supported; unavailable required metrics cannot pass release gates.

The declarative `render.yaml` prompts for the database URL and owner email and generates secrets when used as a Blueprint. CLI deployment supplies the equivalent private configuration. It creates only a free web service, with no paid disk or expiring Render Postgres instance.

## Cutover

1. Confirm `/api/ready` returns 200 with the current schema and private storage ready.
2. Set the Netlify build `API_URL` to the HTTPS Render backend origin.
3. Use `netlify.full.toml` with the preview flag disabled and the Next.js adapter enabled.
4. Test a draft: owner sign-in/cookies, workspace, an explicitly labeled synthetic verification benchmark, evaluation, artifact upload/download and report export.
5. Promote only the verified backend-connected build. Keep the current static preview online until then.

The hosted workflow and production browser acceptance passed on 14 October 2026. No existing local database, private artifact collection or demo accounts were uploaded. Verification created an explicitly named synthetic project and reviewer fixture; its scores test infrastructure only and do not establish model quality.

The first draft lacked the Next.js runtime and returned 404. Explicit adapter installation/configuration fixed this. The corrected draft's landing, auth pages, readiness, authenticated API proxy and project listing passed before production promotion. A write carrying the untrusted draft Origin returned 403; the configured production Origin remained required. Production Chrome then verified real same-origin sign-in, secure HTTP-only cookies, authenticated reload and dashboard rendering.

The supported Netlify `getSiteDatabase` role parameter supplied `netlifydb_owner` through the authenticated CLI. The initial provision response had supplied only a read-only connection. A temporary-table transaction verified write permission before updating Render's `DATABASE_URL` and retrying migrations. No access-control checks were bypassed.

## Checks

| Tests actually run | Result / evidence |
|---|---|
| Full backend suite | 44 passed, 2 service-dependent skips; one existing AnyIO deprecation warning |
| Frontend checks | TypeScript and dashboard logic passed; normal Next.js and explicit Netlify runtime builds succeeded |
| PostgreSQL write/readiness | Temporary-table write probe passed; hosted readiness HTTP 200, migration head `0007_artifact_objects` |
| Hosted HTTP workflow | Authentication, project isolation, registered fixtures, corpus evaluation, immutable blinded synthetic review, reviewer restrictions, private artifact checksum download, report integrity, HTML/PDF/JSON export passed |
| Draft routing and security | Landing/sign-in/API readiness HTTP 200, proxy authentication/project listing passed, untrusted-origin write HTTP 403 |
| Production browser | 18 assertions passed at 360/768/1280/1920 px; enabled owner sign-in, secure HTTP-only session, reload, zero successful-flow console errors and no uncaught exceptions; [results](design-review/final/hosted-app-results.json), [dashboard screenshot](design-review/final/hosted-dashboard-1280.png) |
| Logged-out probe | `/api/auth/me` deliberately returns 401 without a session; recorded separately from successful-flow console checks |
| Earlier motion/fault/network QA | Local Chrome reduced motion, missing videos, keyboard interactions and throttled network results are in [frontend verification](FRONTEND_VERIFICATION.md); these were not all repeated remotely |

| Suggested manual checks | Scope not claimed complete |
|---|---|
| Physical devices and assistive technology | Safari/Firefox, physical phones, screen readers and every role/form |
| Field performance and reliability | Cold starts, geographic latency, sustained concurrency and free credit usage over time |
| Independent scientific acceptance | Licensed real benchmarks, target hardware and independent human evidence |

Synthetic report evidence remains in ignored `data/verification/hosted-render-20261014/`; private initial owner login remains in ignored `.cache/hosted/owner-login.txt`. Neither is bundled into public team-video sources. The hosted browser script loads credentials privately and captures the authenticated dashboard only.

The package audit currently reports Next.js's bundled PostCSS advisories (one moderate, one high). No major framework upgrade was forced during publication. This application does not accept user CSS for build processing; a compatible patched dependency upgrade remains maintenance work.

## Free-plan limits

Render can sleep after inactivity. Netlify database compute, bandwidth and hosting share the account's free credit budget; quota exhaustion can pause the site. Continuous use is not an unlimited free hosting commitment. Model weights and GPU inference are not deployed on the free service. Real licensed benchmarks, target hardware and independent review remain separate scientific acceptance work.

Provider references checked 13 October 2026:

- https://render.com/docs/free
- https://render.com/docs/blueprint-spec
- https://render.com/docs/your-first-deploy
- https://docs.netlify.com/build/data-and-storage/netlify-database/api/
- https://docs.netlify.com/build/data-and-storage/netlify-database/billing-and-usage/
- https://docs.netlify.com/build/frameworks/framework-setup-guides/nextjs/overview/
