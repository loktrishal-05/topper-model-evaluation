# Full online deployment: prepared configuration

The current Netlify frontend preview remains live while the backend is prepared. No authenticated backend service or storage has been provisioned yet.

## Hosting layout

1. Netlify: the existing site, using its Next.js adapter and a same-origin `/api` proxy.
2. Render: a free Docker web service running FastAPI and the local CPU evaluator.
3. A dedicated persistent PostgreSQL database: supply its connection string privately; do not use an existing unrelated application's database.
4. Private S3-compatible storage: supply a private bucket and backend-only credentials. A free compatible provider can be used if its current account plan supports the S3 API.

`render.yaml` creates only the free API service. It does not create a paid disk or a time-limited Render database. Free Render services can sleep; local files are ephemeral. Heavy model inference is disabled on this free profile. Text evaluation with imported outputs remains supported; unavailable required ML metrics cannot pass release gates.

## Required account access and configuration

Sign in to https://dashboard.render.com with your GitHub account, then allow Render to read only the private TOPPER repository. The local Render CLI is installed at `.cache/render-cli/bin/render.exe`; it was downloaded from the official v2.29.0 release and checksum-verified. Its executable and future authentication state are not committed.

Use the Blueprint setup for `render.yaml`. Supply these values directly in the hosting dashboard:

| Setting | Meaning |
|---|---|
| `DATABASE_URL` | Dedicated external PostgreSQL connection; the launcher selects psycopg and requires TLS |
| `BOOTSTRAP_EMAIL` | Email for the initial workspace owner |
| `S3_BUCKET` | Pre-created private bucket |
| `S3_ENDPOINT_URL` | HTTPS endpoint of compatible storage; leave empty for canonical AWS S3 |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Storage credentials, scoped to this bucket |

Render generates the owner password and artifact-signing key. Retrieve the initial owner password privately from the dashboard and change it after signing in. Never put these values in Git, screenshots, team notebooks or chat messages.

`python -m backend.deploy` checks production configuration before starting Uvicorn. It refuses demo accounts, insecure origins/cookies, SQLite/local artifact storage, weak signing keys, local demo passwords, unsupported free-profile execution settings and invalid ports. Existing local and Compose startup behavior is unchanged.

## Cutover after backend readiness

1. Verify the service's `/api/ready` returns 200 and confirms database/schema and storage readiness.
2. Set Netlify `API_URL` to the HTTPS backend origin. Keep `FRONTEND_ORIGIN` equal to the exact public Netlify site origin.
3. Use `netlify.full.toml` for the backend-connected build, with the preview flag disabled and Next.js adapter enabled. Keep `netlify.toml` unchanged until the backend is actually ready.
4. Deploy a draft first and test owner sign-in, session cookies through the proxy, workspace loading, dataset import, evaluation, private artifact download and report export.
5. Promote only the working backend-connected build. Confirm `/sign-in` no longer displays the frontend-preview notice.

The free frontend preview is not overwritten merely because deployment configuration exists. No full-online completion claim is made until live authentication and an evaluation workflow pass.

## Verification

`backend/tests/test_deploy.py` checks URL normalization and refusal of insecure, incomplete or ephemeral configurations without contacting a real database or storage provider. These checks do not replace live-service acceptance. Render CLI validation and deployment require Render authentication.

Preparation results: the 16 new deployment tests passed; the complete backend suite passed with 41 tests and two live-service skips. YAML/TOML parsing and assertions verified the free-only service, secret declarations, full-mode adapter settings and unchanged frontend-preview configuration. Render's semantic validation could not run without an authenticated/default workspace. CLI login was started and is waiting for dashboard authorization.

Sources checked 13 October 2026:

- https://render.com/docs/free
- https://render.com/docs/blueprint-spec
- https://render.com/docs/cli
- https://docs.netlify.com/build/frameworks/framework-setup-guides/nextjs/overview/
