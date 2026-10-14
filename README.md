# TOPPER

### Evidence before release.

[![Application checks](https://github.com/loktrishal-05/topper-model-evaluation/actions/workflows/ci.yml/badge.svg)](https://github.com/loktrishal-05/topper-model-evaluation/actions/workflows/ci.yml)
![Frontend](https://img.shields.io/badge/Next.js-15-183337?logo=nextdotjs)
![API](https://img.shields.io/badge/FastAPI-Python%203.11-126B62?logo=fastapi&logoColor=white)
![Status](https://img.shields.io/badge/status-hosted%20pilot-126B62)

TOPPER is a model-evaluation workbench for comparing baseline and candidate models, collecting independent human judgments, and preserving the evidence behind release decisions. It brings versioned benchmarks, measured comparisons, blinded review, policy gates and immutable reports into one workspace.

**Live application:** [topper-model-evaluation.netlify.app](https://topper-model-evaluation.netlify.app) · **API readiness:** [topper-api.onrender.com/api/ready](https://topper-api.onrender.com/api/ready). Click **Use demo account** on the sign-in page to fill the public demo credentials, then click **Open workbench**. Private workspace accounts remain separately provisioned.

The public demo is an isolated workspace shared by all visitors, with synthetic sample data. Visitors can try datasets, models, experiments and reports; account and membership settings stay fixed. Use sample data only because other demo visitors can see this workspace. Hosting enables it with `PUBLIC_DEMO_ENABLED=true`; setting this to `false` hides the credentials and disables the shared account.

**A completed evaluation is not a release approval.** Execution status, measured quality, evidence sufficiency and release verdicts remain separately inspectable.

The interface supports English, Tamil, Hindi and Telugu; the language selector remembers your choice across pages. The [guide video](https://topper-model-evaluation.netlify.app/guide) includes captions in all four languages. Ask TOPPER provides multilingual product help, microphone transcription and spoken replies when your device has a voice for the selected language. Review a voice transcript before sending it.

Configure `GROQ_API_KEY` privately on the API server to enable the assistant. Defaults are `GROQ_CHAT_MODEL=openai/gpt-oss-120b` and `GROQ_AUDIO_MODEL=whisper-large-v3-turbo`. Messages and recorded audio are sent to Groq on submission; private workspace evidence is not automatically included. The assistant explains the application and cannot modify projects or approve releases. Chat history stays in the open browser session and can be cleared.

[Architecture](#system-architecture) · [Workflow](#evaluation-workflow) · [Local setup](#run-locally) · [Deployment](#deployment) · [Verification](#verification) · [Operations](docs/OPERATIONS.md)

![TOPPER cinematic landing](docs/design-review/final/landing-1280.png)

## Capabilities

| Area | Delivered behavior |
|---|---|
| Benchmarks | JSON/JSONL/CSV import, validation, immutable versions, checksums, tagged slices and image manifests |
| Model registry | Immutable checkpoint revisions, generation configuration and imported/local model adapters |
| Execution | Frozen manifests and policies; local/Celery dispatch, leases, heartbeats, recovery, retry and cancellation |
| Text evaluation | Corpus BLEU, ROUGE-1/2/L, optional pinned BERTScore, paired bootstrap intervals and slice evidence |
| Image evaluation | Private artifacts, CLIPScore, collection-level FID/Inception Score and reference-suitability gates |
| Human evidence | Frozen studies, blinded A/B assignments, anchored ratings, corrections and independent adjudication |
| Governance | Required-evidence checks, protected slices, critical-failure vetoes and recorded quality exceptions |
| Reports | Immutable snapshots with provenance and JSON, HTML and native PDF exports |
| Access | Expiring HTTP-only sessions, owner/reviewer permissions, project membership and audit events |

The light frontend includes three scroll-linked video chapters, an interactive HTML product preview, calm auth backgrounds, and a dashboard with linked filters, chart/table alternatives, slice comparisons, a workflow board, creation timeline and evidence drawer. Reduced-motion and missing-video modes preserve readable content.

<details>
<summary>View the dashboard and sign-in interface</summary>

![Dashboard with clearly labeled synthetic demonstration results](docs/design-review/final/dashboard-1280.png)

![Sign-in interface](docs/design-review/final/signin-clean-1280.png)

</details>

## Evaluation workflow

```mermaid
flowchart LR
    D[Version benchmark] --> M[Register baseline and candidate]
    M --> P[Select metrics and release policy]
    P --> F[Freeze manifest]
    F --> O[Import or generate paired outputs]
    O --> E[Measure metrics and uncertainty]
    E --> C[Inspect cases and protected slices]
    C --> H[Collect blinded human judgments]
    H --> G{Evidence and release gates}
    G -->|Satisfied| A[PASS verdict]
    G -->|Missing required evidence| B[Release blocked]
    G -->|Policy or safety failure| X[FAIL verdict]
    A --> R[Publish immutable evidence snapshot]
    B --> R
    X --> R
    R --> Z[Export JSON / HTML / PDF]
```

Publishing preserves evidence and its verdict; it does not turn missing evidence or FAIL into approval. Image collection metrics retain collection-level semantics. Synthetic sample data verifies mechanics, not real model quality.

## System architecture

```mermaid
flowchart TB
    U[Engineer / owner / reviewer]
    subgraph Web[Web application]
        UI[Next.js + React + TypeScript]
        PX[Same-origin API proxy]
        UI --> PX
    end
    subgraph Service[FastAPI backend]
        API[API and input validation]
        AUTH[Sessions and project authorization]
        GOV[Frozen contracts and evidence gates]
        JOB[Durable dispatch and leases]
        API --> AUTH
        API --> GOV
        API --> JOB
    end
    subgraph Execution[Evaluation execution]
        LOCAL[Local worker]
        REDIS[Redis broker]
        CPU[Celery CPU queue]
        HEAVY[Celery heavy / GPU queue]
        ADAPTER[Imported outputs / pinned model adapters]
        METRIC[Metrics and uncertainty pipeline]
        LOCAL --> ADAPTER
        REDIS --> CPU
        REDIS --> HEAVY
        CPU --> ADAPTER
        HEAVY --> ADAPTER
        ADAPTER --> METRIC
    end
    DB[(SQLite local / PostgreSQL deployment)]
    STORE[(Private database / local / S3 artifacts)]
    REPORT[Immutable snapshots]
    U --> UI
    PX --> API
    API --> DB
    API --> STORE
    JOB --> LOCAL
    JOB --> REDIS
    JOB --> DB
    METRIC --> DB
    ADAPTER --> STORE
    GOV --> REPORT
    REPORT --> DB
```

**Frontend:** Next.js App Router, React, TypeScript, native CSS, Phosphor icons, GSAP/ScrollTrigger, Lenis and Recharts. English copy is centralized in `lib/i18n.ts` and `lib/ui-strings.ts`, with translated catalogs in `lib/locales/`. User-authored evidence and machine identifiers retain their original values.

**Backend:** FastAPI/Pydantic, SQLAlchemy and Alembic; database-backed sessions, project authorization, private artifacts, evaluation workers and report generation.

**Execution:** local workers need no broker. Compose adds PostgreSQL, Redis/Celery, CPU/heavy queues, a dispatcher and persistent artifact volumes. Leases fence duplicate or stale workers. CUDA acceptance still requires the intended hardware.

### Experiment lifecycle

```mermaid
sequenceDiagram
    actor Owner
    participant UI as Web frontend
    participant API as FastAPI
    participant DB as Database
    participant Worker
    actor Reviewer
    Owner->>UI: Configure benchmark, models and policy
    UI->>API: Freeze and run experiment
    API->>DB: Store immutable manifest and job
    API-->>UI: Execution status
    Worker->>DB: Claim job lease
    Worker->>Worker: Generate/import and measure outputs
    Worker->>DB: Persist evidence and provenance
    UI->>API: Refresh results
    API-->>UI: Metrics, slices and gate status
    Owner->>API: Freeze human study
    Reviewer->>UI: Judge blinded A/B outputs
    UI->>API: Submit independent judgment
    API->>DB: Preserve judgment/correction history
    Owner->>API: Publish evidence snapshot
    API->>DB: Store immutable report and verdict
    API-->>UI: JSON / HTML / PDF export
```

### Evidence relationships

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : has
    PROJECT ||--o{ MEMBERSHIP : authorizes
    PROJECT ||--o{ DATASET : owns
    DATASET ||--o{ DATASET_CASE : contains
    PROJECT ||--o{ MODEL : registers
    PROJECT ||--o{ EXPERIMENT : organizes
    EXPERIMENT ||--o{ JOB : executes
    EXPERIMENT ||--o{ GENERATION : records
    EXPERIMENT ||--o{ METRIC_RECORD : measures
    EXPERIMENT ||--o{ HUMAN_STUDY : freezes
    HUMAN_STUDY ||--o{ RATING : collects
    EXPERIMENT ||--o{ REPORT : publishes
```

This is a conceptual map; exact fields, constraints and JSON evidence are defined in `backend/database.py` and `backend/migrations/`.

## Run locally

Requirements: **Node.js 22**, **Python 3.11**, and Git. GPU dependencies and Docker are optional.

```powershell
git clone https://github.com/loktrishal-05/topper-model-evaluation.git
cd topper-model-evaluation
Copy-Item .env.example .env
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd ci
```

Start the API in one terminal:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --env-file .env
```

Start the frontend in another:

```powershell
npm.cmd run dev
```

Open **http://localhost:3000**, then **Sign in → Explore the synthetic demo**. API docs: **http://127.0.0.1:8001/docs**. Stop each foreground service with `Ctrl+C`.

On macOS/Linux, use `.venv/bin/python` instead of `.venv\Scripts\python.exe`, and `npm` instead of `npm.cmd`.

| Route | Purpose |
|---|---|
| `/` | Public cinematic landing |
| `/sign-in` | Workspace authentication |
| `/sign-up` | Owner-provisioned team-access guidance |
| `/workbench` | Authenticated application |

Local mode seeds labeled synthetic data. Accounts are owner-provisioned; public self-registration is not enabled. Production mode refuses a database containing local demo users. Persisted data lives in `data/`, which is excluded from Git.

## Configuration and trust boundaries

| Setting | Purpose |
|---|---|
| `DATABASE_URL` | Local SQLite or deployment PostgreSQL |
| `DEMO_MODE` | Synthetic local seeding; disable for a deployed workspace |
| `BOOTSTRAP_EMAIL`, `BOOTSTRAP_PASSWORD` | Initial owner of a fresh non-demo database |
| `FRONTEND_ORIGIN`, `COOKIE_SECURE` | Exact origin and secure HTTPS cookies |
| `API_URL` | Next.js API proxy target; set before building |
| `ARTIFACT_BACKEND`, `ARTIFACT_ROOT`, `ARTIFACT_SIGNING_KEY` | Private artifacts and download tickets |
| `WORKER_BACKEND`, `REDIS_URL` | Local or Celery execution |
| `ENABLE_ML_METRICS`, `ML_DEVICE` | Optional model metrics and inference device |
| `NEXT_PUBLIC_FRONTEND_PREVIEW` | Static frontend-only export with sign-in disabled |

Databases, uploads, model caches, backups, populated environment files and hosting state are excluded from version control. `.env.example` contains templates only. Database passwords, signing keys and storage credentials belong exclusively in backend secrets.

Use a new database when leaving demo mode. Migrate before non-demo startup. Checksums support integrity checks, **not cryptographic signatures**. [Operations](docs/OPERATIONS.md) covers backup/restore, private S3, schema adoption, image suitability and pinned model setup.

## Deployment

### Hosted application

The application runs on Netlify's Next.js runtime, a Render Free Python service and a dedicated Netlify PostgreSQL database. Same-origin `/api` requests are proxied to FastAPI. HTTPS session cookies, exact-origin write protection and project permissions remain enabled.

`netlify.toml` selects the normal Next.js build and explicitly enables `@netlify/plugin-nextjs`. Set `API_URL=https://topper-api.onrender.com` in Netlify's builds/functions environment. Database credentials and initial owner credentials belong only to the backend configuration, never the frontend build.

```powershell
netlify.cmd deploy --context production
# Verify the draft before promoting it to production.
```

`netlify.preview.toml` preserves the static preview configuration as a fallback. `npm run build:preview` exports to `out/`; rebuild normally before returning to the backend-connected runtime. No paid plan or automatic credit top-up was enabled.

### Backend-connected deployment

The checked free-service blueprint (`render.yaml`) starts `python -m backend.deploy`. PostgreSQL persists accounts, jobs, reports and checksum-protected private artifacts with the existing 8 MB upload limit. Schema `0007_artifact_objects` and the real hosted evaluation/review/export workflow passed. See [deployment evidence and operations](docs/BACKEND_DEPLOYMENT.md).

The complete app needs a Python service, durable database, private artifacts and evaluation workers. A Netlify frontend alone cannot supply them. Build normally with an HTTPS `API_URL` and use the Netlify Next.js adapter, or run the supplied Compose stack behind an HTTPS reverse proxy.

Compose binds the web service to loopback, performs migrations before startup, and requires private bootstrap/database/broker/signing configuration:

```powershell
docker compose up --build
```

Configure `.env` using [operations](docs/OPERATIONS.md) first. Do not publish the local demo database. The free Python service sleeps after inactivity, so the first API request can time out while it wakes; retry after startup. Netlify hosting/database use a shared capped free credit budget. The hosted profile disables GPU inference and optional heavyweight ML metrics; unavailable evidence cannot pass release gates.

## Verification

```powershell
npm.cmd run typecheck
npm.cmd run test:frontend
npm.cmd run build
.venv\Scripts\python.exe -m pytest backend/tests -q
```

| Evidence | Scope |
|---|---|
| Build, TypeScript and frontend logic | Passed during the frontend phase; checked again for repository preparation |
| 45 Chrome assertions | Responsive widths, auth, filters, keyboard interaction, reduced motion and video failure handling |
| Full backend suite | Backend-deployment preparation: 44 passed, 2 service-dependent skips; one third-party deprecation warning |
| Existing CPU/service evidence | Recorded in pilot acceptance; not new production certification |
| GitHub CI | Linux dependency install, frontend checks/builds and backend tests on pushes/PRs |
| Hosted workflow | Authentication, corpus evaluation, blinded immutable synthetic review, reviewer restrictions, private artifact download and verified JSON/HTML/PDF reports passed |
| Production Chrome | 18 assertions passed: sign-in, secure HTTP-only cookie, session reload, landing/dashboard at 360/768/1280/1920 px, and successful-flow console/runtime checks; [results](docs/design-review/final/hosted-app-results.json) |

[Frontend verification](docs/FRONTEND_VERIFICATION.md) distinguishes executed checks from suggested manual checks. Browser scripts use an optional external Playwright installation and `TOPPER_BASE_URL`; Playwright is not a production dependency. Live PostgreSQL/S3 tests skip when service configuration is absent.

One local production Chrome run observed LCP 492 ms and CLS 0.018. These are lab observations, not device-performance guarantees.

## Repository map

```text
app/                     Routes and shared styling
components/              Landing, auth and evaluation views
lib/                     API client, types, dashboard logic and copy
backend/                 FastAPI, persistence, workers and evaluation
  migrations/            Alembic revisions
  tests/                 API, governance, integrity and execution checks
public/                  Web videos, posters, brand assets and fonts
assets/brand-sources/     Cleaned source icons
scripts/                 Build, verification, migration and backup tools
vendor/                  Reproducible frontend tarballs and provenance
docs/                    Design, operations, verification and team sources
.github/workflows/       Continuous integration
compose*.yaml            PostgreSQL/Redis/worker deployment
netlify.toml             Backend-connected Next.js hosting configuration
netlify.preview.toml     Static-preview fallback configuration
.env.example             Safe configuration template
```

## Remaining acceptance

Production HTTPS/operations, live private storage, target CUDA hardware, real licensed benchmarks, independent human pilots, physical devices and comprehensive assistive-technology review remain separate work. Some supplied 360p/720p videos limit large-screen sharpness.

See [pilot acceptance](PILOT_ACCEPTANCE.md), [progress](progress.md), [design](DESIGN_DIRECTION.md), and the [NotebookLM team guide](docs/notebooklm/SOURCE_01_TOPPER_TEAM_GUIDE.md). Dependency/font licenses are retained; see [vendor provenance](vendor/SOURCES.md).
