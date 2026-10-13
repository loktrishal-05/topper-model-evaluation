# TOPPER operations and detailed reference

Run commands from the repository root. This document preserves detailed setup and operational guidance. For the latest frontend checks and hosting scope, see README.md and FRONTEND_VERIFICATION.md.

# TOPPER — model evaluation workbench

A working text-and-image evaluation application based on `TOPPER_Application_Build_Plan.md`. Import or generate outputs, measure real metrics, collect blinded judgments, and publish immutable evidence. Local CPU inference and a PostgreSQL/Redis/Celery deployment have been exercised. CUDA and real-world benchmark acceptance still require the target hardware and pilot data.

## Open the application

Prerequisites: Node.js 20.9+ and Python 3.11. From this folder in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-Topper.ps1
```

Open **http://localhost:3000**, choose **Sign in**, then **Explore the synthetic demo**. The public landing is at `/`, sign-in at `/sign-in`, team access guidance at `/sign-up`, and the authenticated app at `/workbench`. Startup opens two server windows. Close those windows to stop the application. Use `localhost` (the configured request origin), not a different hostname.

### Manual startup

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd install
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

In a second terminal:

```powershell
npm.cmd run dev
```

The frontend proxies `/api` to FastAPI. API documentation: http://127.0.0.1:8001/docs. Development data persists in `data/topper.db`; it is not reset when the servers restart.

### Development-only accounts

| Role | Email | Password |
|---|---|---|
| Owner | demo@topper.local | topper-demo-2026 |
| Independent reviewer | reviewer@topper.local | topper-review-2026 |

These accounts are intentionally public **local-demo credentials**. Never expose this installation to the internet. Production mode refuses databases containing these accounts.

## What works

- JSONL, JSON, CSV dataset import with validation, immutable versions, checksums, duplicate-input checks, and sparse-slice warnings.
- Immutable model registration with checkpoint revisions and generation configuration.
- Embedded or separate baseline/candidate output files, with exact case-ID matching.
- Frozen experiment manifests, generation runtimes and release policies; local or Celery workers with durable dispatch, expiring leases, heartbeats, stale-worker fencing, cancellation, retry, and checkpointed recovery.
- SacreBLEU corpus BLEU and ROUGE-1/2/L, preserving per-case precision/recall/F1. No averaged sentence BLEU.
- 250 paired bootstrap resamples, recomputing corpus BLEU within resamples; descriptive slice deltas and protected-slice gates.
- Searchable case evidence and failure labels with severity; unresolved critical labels veto release.
- Explicit frozen stratified human studies, persisted blinded A/B order, anchored ratings, append-only corrections, independent adjudication, and criterion-specific exact/weighted agreement.
- Release policy checks; required unsupported or missing metrics cannot PASS. Human coverage requires the declared number of decisive independent reviews per case.
- Decision sandbox previews without mutating frozen policy.
- Immutable published snapshots with complete metric, generation, study, correction, adjudication and exception provenance; JSON, standalone HTML, and native PDF exports.
- Password hashing, expiring HTTP-only sessions, owner/reviewer permissions, project scoping, origin checks, upload limits, and audit events.
- Alembic migrations, validated adoption of the earlier pilot schema, and normalized case/generation/metric records without changing published JSON snapshots.
- Private local/S3 artifact storage, image/text validation, checksum-verified downloads, and expiring account-bound download tickets.
- Pinned BERTScore, CLIPScore, collection-level FID and Inception Score, with real encoder execution and checksum-validated Inception feature caches.
- Local Hugging Face seq2seq text and diffusion generation, incremental output persistence, runtime provenance, elapsed time and CUDA memory telemetry when available.
- Image benchmark editor in Artifact vault, JSON image manifests, reference-collection suitability declarations, and explicit small-collection release blocks.
- Multiple projects, membership changes/revocation, password changes, account-wide session revocation, shared database login limits, runtime diagnostics, and paginated metric/output records.

## Complete a workflow

1. Import a benchmark in **Datasets**, or upload images and choose **Build image benchmark** in **Artifact vault**.
2. Register two immutable versions in **Model registry**. Choose imported outputs or a local Hugging Face adapter.
3. Create an experiment, select applicable metrics and release requirements, then **Freeze & run evaluation**.
4. Inspect comparison, cases, **Evidence records**, and **Run & provenance**. **Runtime & jobs** shows service health and worker leases.
5. In **Human evidence**, freeze a study before opening the reviewer inbox. Add reviewers in Workspace settings and grant project membership as needed.
6. Reviewers submit blinded ratings or recorded corrections. An independent owner adjudicates consequential disagreements.
7. Inspect release gates and publish a snapshot. Missing evidence, insufficient collections, safety vetoes and review gaps cannot be waived. Narrow quality exceptions retain their approver, reason and exact policy.
8. Download HTML, PDF or byte-preserving JSON from **Release reports**.

## Import format

```json
[
  {
    "id": "case-1",
    "input": "The document or source text.",
    "reference": "The expected output.",
    "baseline": "Baseline model output (optional at import).",
    "candidate": "Candidate model output (optional at import).",
    "tags": ["safety", "health"]
  }
]
```

Provide 2–2,000 unique cases. `input` and `reference` must be nonempty. JSONL uses one case per line. CSV uses these column names and `|`-separated tags. Empty model output is permitted and scored honestly; missing output is rejected before a comparison runs.

Separate output files at experiment setup use:

```json
[{ "id": "case-1", "output": "Model output text" }]
```

All dataset IDs must appear exactly once in each supplied output file. Text uses a single reference and one generation per model/case. Image benchmarks support 2–10,000 cases, with `input` as the prompt, `baseline_artifact` / `candidate_artifact` as vault IDs, and `reference_artifacts` as a list of vault IDs. CSV reference IDs use `|` separators. A JSON object can carry `name`, `task`, `cases`, `synthetic`, and `reference_collection: {"real_images": true, "suitability": "Document the collection source and suitability..."}`. Exporting a dataset preserves these declarations.

## Real model inference

The current machine has CPU inference configured in the private, gitignored `.env`. On a fresh installation:

```powershell
.venv\Scripts\python.exe -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r backend/requirements-ml.txt
```

Set `ENABLE_ML_METRICS=true` and `ML_DEVICE=cpu` (or a working CUDA device). Restart the API and workers. BERTScore and CLIP download pinned Hugging Face checkpoints on first use. FID/IS require `INCEPTION_WEIGHTS_PATH` and its exact `INCEPTION_WEIGHTS_SHA256`; the tested torch-fidelity checkpoint is `weights-inception-2015-12-05-6726825d.pth`, SHA-256 `6726825d0af5f729cebd5821db510b11b1cfad8faad88a03f1befd49fb9129b2`, distributed from the torch-fidelity release at `https://github.com/toshas/torch-fidelity/releases/download/v0.2.0/weights-inception-2015-12-05-6726825d.pth`.

For a text model, register provider `huggingface-text`, revision `0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab`, and configuration:

```json
{"checkpoint":"google/flan-t5-small","prompt_prefix":"summarize: ","max_tokens":128,"temperature":0}
```

Register a second version with the intended candidate settings/checkpoint. Image generation uses `huggingface-image` with a compatible DiffusionPipeline checkpoint, immutable 40-character revision, and configuration such as `{"checkpoint":"organization/model","steps":20,"height":512,"width":512,"guidance_scale":7.5}`. Model access, licensing and memory requirements depend on the chosen checkpoint. Remote Python model code is disabled. Checkpoint failures fail the job rather than replacing outputs.

FID is lower-is-better; displayed improvement deltas reverse its raw delta. FID/IS remain collection-level evidence. Decision-grade FID requires at least 2,049 distinct image checksums in each generated and real-reference collection plus a suitability declaration. The IS collection floor is 100 unique outputs. These floors do not establish domain validity or statistical power. Small sets may produce exploratory measurements but fail suitability gates. CLIP uses paired bootstrap intervals; suitable set metrics use paired delete-group jackknife intervals conditional on the frozen reference collection.

## Verification

```powershell
npm.cmd run typecheck
npm.cmd run build
.venv\Scripts\python.exe -m pytest backend/tests -q
```

The tests use a separate temporary database. They cover metrics, gates, imports, immutable evidence, study corrections/adjudication, permissions, leases, migrations, artifact integrity, upload limits, backup restoration, and real local worker-process termination. Optional live-service tests cover PostgreSQL and private S3-compatible storage.

Additional executable acceptance checks:

- `scripts/smoke_ml.py`: actual CPU/CUDA BERTScore, FLAN text generation, synthetic tiny diffusion generation, CLIP/IS/FID, imported-image replay, and all three report exports in an isolated database. Downloads checkpoints when absent; tiny diffusion is an infrastructure fixture, not a usable quality model.
- `scripts/check_execution.py`: real Redis/Celery duplicate delivery, worker termination, healthy lease preservation, cancellation/retry and deliberate broker outage. Requires the isolated `topper-redis-pilot-*` test container and `REDIS_URL`; never point it at a production broker.
- `scripts/check_deployment.py --url http://localhost:3001 --env-file data/verification/compose.env`: HTTP workflow against the test Compose deployment; credentials stay in the private env file. Creates a clearly labeled synthetic verification project.

See `PILOT_ACCEPTANCE.md` and `progress.md` for current evidence and remaining external acceptance.

The optional `test_postgres.py` integration uses `TEST_POSTGRES_URL`, creates a unique test-owned schema, and cleans up that schema only. `test_s3.py` uses `TEST_S3_ENDPOINT_URL`, `TEST_S3_ACCESS_KEY`, and `TEST_S3_SECRET_KEY`, creating and deleting a unique test-owned bucket. Both are skipped when their service configuration is absent; mocks are not substituted for real services.

Development and production builds use separate output directories, so a build can run while the development server is open.

### Local backup

```powershell
.venv\Scripts\python.exe scripts/backup.py
```

This uses SQLite's consistent online backup API and verifies database integrity. Backups are written to `backups/` without overwriting existing files. Store them privately: they contain account hashes and evaluation evidence. To restore, stop the API and copy a verified backup to a **new database path**, then configure `DATABASE_URL` for that path. PostgreSQL deployments should use `pg_dump` and independently test restoration.

**Artifact objects are separate from the database.** Back up `ARTIFACT_ROOT` with the database for local storage, or configure private S3 backups/versioning. A database-only restoration cannot restore missing image/text objects. Signed download tickets expire and are not backup artifacts.

For a verified **local database + referenced artifact bundle**:

```powershell
.venv\Scripts\python.exe scripts/backup_bundle.py
.venv\Scripts\python.exe scripts/backup_bundle.py --verify "backups\bundle-directory"
```

The script snapshots SQLite first, copies only referenced objects, verifies their bytes, and writes a completion manifest last. It refuses traversal keys, overwritten directories, changed files, and S3 objects masquerading as local backups.

```powershell
.venv\Scripts\python.exe scripts/restore_bundle.py "backups\bundle-directory" --destination "data\restored-workspace"
```

Restoration verifies the source before writing and verifies the restored database/object inventory again. It requires a new directory and prints the matching configuration without changing your active workspace. Stop API/workers before switching paths. For PostgreSQL use `pg_dump -Fc` and `pg_restore` into a new database; restore/version private S3 objects separately and validate their recorded checksums before switching.

### Schema upgrades

Local demo startup automatically upgrades versioned schemas. To adopt an older unversioned TOPPER database explicitly:

```powershell
.venv\Scripts\python.exe scripts/backup.py
.venv\Scripts\python.exe scripts/migrate.py --adopt-legacy
```

Adoption validates the known columns, primary keys, uniqueness, and foreign keys and refuses unrelated schemas. Migration head is `0007_artifact_objects`; the added table supports optional private database artifacts. Backfills preserve frozen manifests and published reports; historical review assignments gain an explicitly labeled legacy eligibility study so their evidence remains accessible. Normal upgrades use `scripts/migrate.py` without `--adopt-legacy`. Non-demo startup requires a migrated database unless `AUTO_MIGRATE=true`. Compose runs migrations before services start.

### Offline evidence integrity

Download **JSON evidence** from Release reports, then verify both its snapshot and frozen-manifest hashes without contacting the server:

```powershell
python scripts/verify_report.py "path\to\topper-report.json"
```

This detects accidental or one-sided changes. Hashes are **not signatures**: someone able to rewrite the evidence and every checksum can forge an internally consistent report. Verification does not prove authenticity or release quality.

## Configuration

Copy `.env.example` to `.env` only if changing defaults. The startup script passes it to Uvicorn; manual API startup can use `--env-file .env`. Next.js loads `.env` automatically.

| Variable | Purpose |
|---|---|
| DATABASE_URL | SQLAlchemy URL; defaults to development SQLite |
| DEMO_MODE | Defaults to true locally; false disables demo seeding |
| BOOTSTRAP_EMAIL / BOOTSTRAP_PASSWORD | Required for a fresh non-demo database; unique password of 12+ characters |
| FRONTEND_ORIGIN | Exact allowed origin; defaults to http://localhost:3000 |
| COOKIE_SECURE | Set true with HTTPS deployments |
| API_URL | Frontend API proxy target; defaults to http://127.0.0.1:8001 |
| AUTO_MIGRATE | Explicit non-demo startup upgrades; default false. Demo mode upgrades automatically |
| ARTIFACT_BACKEND / ARTIFACT_ROOT | `local` (default) private directory, or `s3` adapter |
| ARTIFACT_SIGNING_KEY | Unique 32+ byte secret required outside demo mode; local demo creates a private key in data/ |
| S3_BUCKET / S3_ENDPOINT_URL | Pre-created private bucket; optional MinIO/compatible endpoint |
| AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY | Backend-only S3 credentials; never upload them or expose them in frontend variables |

`DEMO_MODE=false` must use a separate database without demo users. Projects & account supports password changes, session revocation and project-access revocation. Email password recovery, SSO and MFA are not implemented.

## Optional Docker/PostgreSQL setup

The Compose file starts PostgreSQL, Redis, FastAPI, Next.js, CPU/heavy workers and a dispatcher. Set unique `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `BOOTSTRAP_EMAIL`, `BOOTSTRAP_PASSWORD`, and a 32+ byte `ARTIFACT_SIGNING_KEY` in `.env`, then:

```powershell
docker compose up --build
```

Docker Desktop must be running. Migration completion gates startup; private artifacts and model caches use a persistent volume. CPU and heavy queues use Celery; database leases enforce one heavy task per configured resource. The UI binds to loopback. Set `INSTALL_ML=true` and `ENABLE_ML_METRICS=true` to build optional inference dependencies. `compose.cuda.yaml` supplies NVIDIA routing; CUDA still requires validation on compatible hardware. The normal Compose application stack has been built and exercised locally.

### S3 / MinIO artifact configuration

Set `ARTIFACT_BACKEND=s3`, `S3_BUCKET`, backend-only AWS credentials, and `S3_ENDPOINT_URL` for a compatible service. Leave the endpoint unset for AWS S3. The bucket must already exist, be private, and permit only the required object operations. The adapter uses Signature V4 and path-style access. Uploads/downloads remain mediated by TOPPER's owner authorization and content-checksum verification; no public bucket URL is returned.

Do not switch storage backends or directories without migrating existing objects. Stored metadata records its backend; a mismatched backend blocks downloads rather than silently looking in the wrong store.

## Scientific and operational limitations

- The included 12-case benchmark is synthetic. Atlas names identify authored example outputs, not real model releases. The default sample gate deliberately fails it.
- Optional engines require their dependencies and checkpoints. The local CPU ML workflow passed on synthetic fixtures; CUDA throughput, VRAM limits and GPU recovery are not certified.
- Intervals are descriptive. Decision-grade sample sizing, multiplicity and domain suitability require real pilot data. Repeated generation seeds per case are not yet supported.
- Pooled quadratic-weighted kappa and exact agreement are descriptive; constant marginals have undefined kappa. Formal study-design reliability certification requires actual independent reviewers.
- Freeze is enforced through the API; database operators can modify rows. Published snapshot checksums permit integrity checking but are not cryptographic signatures or tamper-proof storage.
- ROUGE and generated outputs are checkpointed with integrity checks; image encoder features are cached by project/content/contract. Corpus and uncertainty stages replay. Database leases fence duplicate/stale workers; general cross-experiment text-result caching is not implemented.
- Deployment still requires HTTPS, secure cookies, private credentials, workload sizing and an operational review. Login limits are shared in the database; public identity-provider integration is outside this pilot.
- Streamed requests are limited to 12 MB and files to 8 MB. Text datasets support up to 2,000 cases; image manifests up to 10,000. Large image metrics can be expensive on CPU.

See `progress.md` for current status and the remaining roadmap.
