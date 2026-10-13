## 1. What TOPPER should do

I read the report. **TOPPER is a platform for deciding whether a generative model is good enough for a specific task, using reproducible evidence.** Its core workflow is:

1. Register a dataset and baseline/candidate model versions.
2. Freeze prompts, generation settings, seeds, metric settings, and release criteria.
3. Generate outputs—or import previously generated outputs.
4. Evaluate text and images with applicable metrics.
5. Collect blinded human judgments.
6. Analyze differences, uncertainty, failures, and performance across dataset slices.
7. Produce a comparison report and release recommendation.

The report’s numerical examples are **synthetic**, not existing evaluation results. The project folder is empty, so there is no implementation to reuse.

Based on your answers, I recommend building a **production pilot using the report’s stack, with NVIDIA GPU workers**, then extending it toward the advanced platform.

---

## 2. Define the first complete release

The first release should complete the entire evaluation workflow rather than implement many disconnected metrics.

| Area | Production-pilot scope |
|---|---|
| Tasks | Translation, summarization, and text-to-image evaluation |
| Inputs | JSONL/CSV text datasets; image manifests and uploaded image artifacts |
| Model outputs | Imported outputs first; one local Hugging Face text adapter and one compatible image-generation adapter afterward |
| Text metrics | BLEU, ROUGE-1/2/L, BERTScore |
| Image metrics | CLIPScore, Inception Score, FID |
| Human evaluation | Blinded criterion ratings and A/B/Tie comparisons |
| Analysis | Baseline deltas, confidence intervals where appropriate, slices, human agreement |
| Diagnostics | Searchable failure labels and per-case evidence |
| Release decisions | Versioned gates with PASS, CONDITIONAL PASS, or FAIL |
| Reports | Web dashboard and downloadable HTML/PDF report |
| Operations | Authentication, project permissions, retryable jobs, cancellation, logs, backups |

**Defer to later releases:** learned metric routing, a multi-model Judge Council, automatic failure clustering, adaptive annotation budgets, benchmark-freshness scoring, carbon estimates, and continuous production drift monitoring.

These are valuable extensions, but they depend on a reliable evaluation core and enough historical data.

---

## 3. Recommended architecture

Use a **modular backend with background workers**, rather than separate microservices for every capability.

```text
Next.js frontend
       |
       v
FastAPI API -------------------- PostgreSQL
       |                        projects, manifests,
       |                        jobs, results, ratings, decisions
       |
       +----------------------- MinIO / S3
       |                        images, datasets, exports,
       |                        model-output artifacts
       |
       v
Redis + Celery
       |
       +---- CPU workers: validation, BLEU, ROUGE, statistics, reports
       |
       +---- GPU workers: generation, BERTScore, CLIP, IS, FID
```

### Technology choices

- **Frontend:** Next.js with TypeScript and a chart library.
- **API:** FastAPI with Pydantic.
- **Database:** PostgreSQL, SQLAlchemy, and Alembic migrations.
- **Jobs:** Celery with Redis; PostgreSQL holds authoritative job state.
- **Artifacts:** MinIO locally, S3-compatible storage for deployment.
- **Metrics:** SacreBLEU, rouge-score, bert-score, and established image-metric implementations.
- **Deployment:** Docker Compose for the pilot.
- **GPU host:** Prefer Linux with NVIDIA Container Toolkit; Windows development can use WSL2.

Pin model checkpoints, preprocessing, and dependency versions. GPU memory determines which generators and metric models can run concurrently, so begin with **one heavy GPU task at a time**.

MLflow and Kubernetes can be added when external tracking integration or multi-host scheduling becomes necessary.

---

## 4. Data model: the foundation to get right

The report’s canonical case schema is useful for import/export, but it should not become one large mutable database record.

Use these main entities:

| Entity | Purpose |
|---|---|
| Project / Membership | Workspace and access control |
| Dataset / DatasetVersion / Case | Immutable benchmark content and metadata |
| ModelVersion | Provider, checkpoint revision, configuration, and provenance |
| Experiment / ExperimentModel | Frozen comparison configuration and baseline selection |
| Generation | Output for one case, model version, and seed |
| Artifact | Storage key, checksum, type, size, and provenance |
| MetricExecution / MetricResult | Implementation/configuration and measured results |
| Job | Stage, attempts, progress, errors, and cancellation state |
| HumanStudy / Assignment / Rating | Rubric, sampling, blinded presentation, individual ratings |
| FailureEvent | Category, severity, supporting evidence, and reviewer status |
| GatePolicy / GateDecision | Versioned rules and decision evidence |
| ReportSnapshot / AuditEvent | Published report inputs and important changes |

### Important rules

- Separate **per-generation results** from **dataset-level results**.
- Store raw scores, units, direction, sample counts, and metric versions.
- Missing, failed, skipped, and unsupported metrics must have explicit statuses—not a score of zero.
- Preserve individual ratings; calculate summaries separately.
- A changed metric, reference, or configuration creates a new evaluation revision.
- A published report refers to a fixed result snapshot.
- Record seeds and settings, but distinguish deterministic score replay from generation reproducibility: a seed alone cannot guarantee identical outputs across hardware or model-serving changes.

---

## 5. Evaluation execution

### Pipeline

```text
Validate inputs
    → Freeze manifest
    → Import or generate outputs
    → Validate artifacts
    → Run applicable metrics
    → Collect human review
    → Compute analysis
    → Evaluate release gates
    → Publish report snapshot
```

Track execution status separately from scientific decisions. For example, an experiment can be fully executed and still fail its release gates.

### Reliability requirements

- Divide work into resumable batches.
- Persist completed results before acknowledging job completion.
- Use uniqueness constraints and idempotency keys so retries cannot duplicate results.
- Retry transient failures; expose permanent validation failures clearly.
- Cancellation stops new work and preserves completed evidence.
- Cache results using input hashes, metric/checkpoint versions, preprocessing, and configuration.
- Do not mark an evaluation complete while required results are missing.

Start the **Metric Router as explicit task rules**, not a learned system. Each metric declares its prerequisites, aggregation level, direction, supported inputs, and resource requirements.

---

## 6. Scientific correctness

These details determine whether TOPPER’s conclusions are trustworthy.

### Text metrics

- Compute **corpus BLEU**, rather than averaging sentence BLEU.
- Record SacreBLEU’s signature and reporting scale.
- Report ROUGE precision, recall, and F1 with declared aggregation rules.
- Pin BERTScore’s encoder, tokenizer, language settings, and baseline-rescaling choice.
- Define multi-reference handling explicitly.
- Do not use semantic similarity as evidence of factual correctness.

### Image metrics

- **CLIPScore:** prompt–image alignment at the individual-example level.
- **Inception Score:** generated-set statistic; it does not compare against real images.
- **FID:** generated-set versus real-reference-set statistic; lower is better.
- Store encoder, resize/normalization settings, sample counts, and reference-feature hashes.
- Never display “FID for this image.”
- Small or unsuitable reference sets should produce an explicit limitation or block a decision-grade gate.

### Comparisons and uncertainty

- Compare models on matching cases and declare how missing outputs are handled.
- Bootstrap over paired cases; preserve repeated seeds within their corresponding cases.
- Recompute corpus metrics inside resamples rather than bootstrapping an incorrect average.
- Use metric-specific uncertainty procedures for set-level image metrics.
- Predeclare practical improvement thresholds and protected slices.
- Apply safety gates separately from quality averages.

**Missing required evidence cannot produce PASS.** CONDITIONAL PASS should only arise from an explicit policy exception or documented approval.

---

## 7. Human evaluation and application screens

### Human evaluation

Build a small, carefully controlled annotation portal:

- Hidden model identities and automatic scores.
- Persisted randomized A/B presentation.
- Visible criterion definitions and anchored rating scales.
- A/B/Tie and “cannot determine” options.
- At least two independent reviewers for the initial anchor study.
- Agreement measured per criterion.
- Adjudication for consequential disagreements.
- Versioned rubrics and immutable submitted ratings, with recorded corrections.

Begin with stratified random sampling. Add disagreement-driven sampling later, and keep it identifiable so targeted reviews are not mistaken for an unbiased population estimate.

### Main screens

1. **Projects:** members, permissions, and recent experiments.
2. **Datasets:** import preview, validation errors, versions, and slices.
3. **Models:** checkpoint/provider metadata and generation configuration.
4. **Experiment setup:** baseline, candidates, dataset, metrics, rubric, and gates.
5. **Run progress:** stages, failures, retries, and GPU queue status.
6. **Comparison:** raw scores, deltas, uncertainty, sample coverage, and slices.
7. **Case explorer:** prompt, reference, outputs, evidence, and failure labels.
8. **Human review:** blinded annotation.
9. **Release report:** decision, evidence, limitations, and export.

Every aggregate should link to its underlying evidence. Dataset-level image statistics should link to the evaluated collections and preprocessing manifest.

---

## 8. Build sequence and acceptance criteria

| Milestone | Deliverable | Completion check |
|---|---|---|
| **1. Foundation** | Containers, authentication, project permissions, database migrations, artifact storage | A user can access only authorized projects and artifacts |
| **2. Text vertical slice** | Dataset/output import, experiments, BLEU/ROUGE/BERTScore, comparison API and basic UI | Two output files produce persisted, traceable results on identical cases |
| **3. Reliable execution** | Queues, GPU routing, retries, cancellation, progress, caching | Killing a worker and retrying preserves results without duplicates |
| **4. Image evaluation** | Image validation, CLIPScore, IS, FID, reference-feature cache | Results match the selected library configuration and preserve set-level semantics |
| **5. Human evaluation** | Blinded tasks, ratings, pairwise choices, agreement | Multiple reviewers complete a study without seeing model identities |
| **6. Analysis and reporting** | Paired statistics, slices, gates, evidence-linked exports | The report explains each decision and identifies missing evidence |
| **7. Live generation and pilot** | Local model adapters, cost/resource telemetry, backups, deployment checks | A complete baseline/candidate evaluation runs from dataset to report |

**Indicative estimate:** roughly **10–14 weeks for one experienced full-time developer**, or **6–8 weeks for a coordinated two-person team**, assuming usable datasets, accessible reviewers, and compatible GPU hardware. Treat this as a planning range, not a delivery commitment.

---

## 9. Verification and pilot readiness

Use a compact set of meaningful checks:

- **Metric fixtures:** expected library outputs for fixed text and image inputs.
- **Statistical checks:** identical candidates yield zero paired delta; lower-is-better direction is handled correctly.
- **Recovery checks:** duplicate delivery, worker crash, partial completion, and cancellation.
- **Security checks:** cross-project access, signed artifact access, upload limits, path traversal, and secret exclusion.
- **End-to-end checks:** upload → evaluate → annotate → analyze → export.
- **Operational checks:** backup restoration and a representative workload on the actual GPU.

For the pilot, use a small smoke benchmark and a larger frozen evaluation benchmark. Select decision-grade sample sizes after a pilot estimates variance; do not treat a tiny demonstration dataset as statistically sufficient.

---

## 10. Recommended first implementation target

**Build one working text comparison from upload to evidence-linked report first.**

It should accept a versioned dataset and two model-output files, compute BLEU/ROUGE/BERTScore asynchronously, preserve all provenance, show baseline deltas, and export a report. This validates the shared foundation before image evaluation and human review add complexity.

GPU model/VRAM, pilot datasets/licenses, reviewers, and deployment host remain unknown. Per the user's instruction, proceed with safe local defaults without blocking on these details. GPU capabilities must remain explicitly unavailable until configured.

---

## 11. Implementation expansion (October 2026)

The first build prioritizes a usable end-to-end workbench, not a claim of production readiness.

### Additional recommended features
- **Benchmark health:** duplicate inputs, empty references, slice balance, content hashes, and small-sample warnings before evaluation.
- **Evidence passport:** downloadable frozen manifest with dataset checksum, model revisions, metric signatures, gate policy, seeds, and environment versions.
- **Regression radar:** protected-slice deltas and per-case regressions; aggregate gains cannot conceal a failed safety gate.
- **Review inbox:** persisted randomized A/B order, anchored criteria, immutable submissions, and reviewer coverage.
- **Failure ledger:** severity/category/evidence labels tied to cases; critical unresolved failures block release.
- **Decision sandbox:** preview alternate thresholds without changing the original policy or published decision.
- **Audit trail:** attributable import, run, review, failure, and publication events.
- **Honest capability registry:** CPU metrics available immediately; BERTScore and image metrics show prerequisites rather than invented scores.
- **Portable reports:** immutable HTML and JSON snapshots with limitations, metric direction, sample counts, and links to evidence.
- **Resumable local execution:** durable job records, idempotent result replacement, cancellation, and explicit retry; Redis/Celery remains a deployment milestone.

### Development assumptions
Use SQLite for zero-service local development and SQLAlchemy-compatible PostgreSQL configuration for deployment. Bind local servers to loopback. A documented synthetic demo account is development-only. Authentication uses hashed passwords and expiring HTTP-only session cookies; deployments require secure cookies and unique bootstrap credentials.

### Delivery tracking
See `progress.md` for implemented scope, verification results, and remaining production milestones. Do not interpret a UI screen or container scaffold as completion of GPU metrics, distributed-worker recovery, production artifact storage, or security certification.

### First implementation checkpoint
The local text pilot now includes dataset/model import, frozen comparisons, actual corpus BLEU and ROUGE, paired text uncertainty, slice analysis, blinded ratings, conservative release gates, failure evidence, reports, audit activity, local replay/retry/cancellation, and verified SQLite backup. The updated milestone table and test results are maintained in `progress.md`. GPU metrics, live generation, distributed workers, object storage, and production certification are intentionally not claimed as delivered.

### Foundation expansion checkpoint
Alembic revisions now validate/adopt the earlier schema and backfill normalized cases, generations, and metric records while preserving frozen snapshots. A real PostgreSQL test verifies migration and score persistence. A private artifact vault supports local/S3 storage, validated text/images, owner-bound signed downloads, and checksum verification. ROUGE case checkpoints survive a real worker-process termination and are reused only after input/contract/result verification. Full distributed delivery, GPU metrics, image collection evaluation, and production certification remain separate unfinished milestones; live S3 verification and object restoration must be tracked explicitly.

Local backup bundles now include a consistent SQLite snapshot and its referenced artifact objects; byte hashes and database inventory are verified before marking a bundle complete. Restore targets must be new locations, never automatic overwrites. The updated suite passes 22 tests with real PostgreSQL enabled; live MinIO is explicitly skipped due to registry access failures.
