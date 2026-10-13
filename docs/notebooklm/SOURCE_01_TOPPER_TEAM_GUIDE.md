# TOPPER: team explanation source

Prepared 13 October 2026 from PRODUCT.md, README.md, PILOT_ACCEPTANCE.md, progress.md and docs/FRONTEND_VERIFICATION.md. This is a plain-language synthesis of the application documentation, not a new benchmark or independent production certification.

## What TOPPER does

TOPPER is a model-evaluation workbench. It helps ML engineers and independent reviewers compare a baseline model with a candidate model, inspect automatic measurements and human judgments, and preserve the evidence behind a release decision.

The baseline is the existing model or configuration. The candidate is the proposed replacement. A benchmark is a collection of cases used to evaluate them. A case can contain an input, an expected reference, model outputs and tags. A slice is a tagged subset, such as safety or health, used to inspect behavior that an overall score might hide.

TOPPER's central idea is evidence before recommendation. A candidate can improve an overall quality metric and still fail a safety requirement, lack independent review, or have unsuitable image reference data. Finishing a job does not mean that a model is approved for release.

## Who uses it

An owner sets up projects, datasets, model registrations, experiment policies and human studies. Owners manage workspace membership and publish evidence snapshots. Reviewers perform the human review assigned to them. Blinded A/B presentations conceal which model produced each output during judgment. Consequential disagreements can require independent adjudication.

The app is primarily a desktop work surface, with responsive layouts for smaller screens. Accounts are provisioned through workspace owners. The sign-up route explains team access; it is not public self-registration.

## An illustrative workflow

Suppose a team wants to replace a document-summarization model. This example describes the process, not a measured result or a recommendation to release either model.

1. Import a benchmark in Datasets. Text imports accept JSON, JSONL or CSV and validate case IDs and required content. Dataset versions and checksums preserve what was evaluated.
2. Register the existing baseline and proposed candidate in Model registry. Record immutable checkpoint revisions and generation configuration.
3. Create an experiment. Supply matching output files or select a supported local generation adapter. Select applicable metrics and define release requirements before running.
4. Freeze and run evaluation. Frozen manifests preserve inputs, policy and runtime provenance. Workers execute jobs and report their actual state.
5. Inspect automatic measurements, uncertainty, cases and slices. Search case evidence and record failure labels. Inspect Evidence records and Run & provenance when deeper detail is needed.
6. Freeze a human study. Independent reviewers judge blinded outputs using defined criteria. Preserve individual ratings, recorded corrections and adjudication history.
7. Inspect release gates. Missing required evidence, review gaps and safety vetoes must not become a passing decision. A narrow permitted quality exception retains the approver, reason and exact policy.
8. Publish an immutable evidence snapshot and export JSON, HTML or PDF. The snapshot records the evaluated inputs and decision evidence rather than silently changing when the workspace later changes.

## Navigation and modules

- Projects & account: organize work and project membership.
- Overview: dashboard of the stored experiments and results.
- Compare models: inspect the selected experiment, metrics, case outputs, evidence, human judgments and policy checks.
- Experiments: configure, freeze and run comparisons.
- Datasets: import and inspect versioned benchmarks.
- Model registry: record immutable model revisions and configuration.
- Artifact vault: manage validated text/image artifacts and create image benchmarks.
- Human review: perform assigned blinded evaluation.
- Release reports: inspect and export published evidence snapshots.
- Activity: inspect recorded workspace events.
- Workspace settings: manage workspace access and configuration.

## What the dashboard means

The dashboard reads stored evaluation data. Its KPI tiles show experiment counts, case slots, completed metrics and published reports. A case-slot count across experiments is not necessarily a count of unique samples.

Execution filters, release-verdict filters and dataset filters narrow the records. Execution charts answer whether jobs are complete or in other execution states. Verdict charts answer what the release decision says. These are separate questions.

The measured comparison shows baseline and candidate values for one selected metric and slice. Chart data is also available as a table. Slice comparisons help identify subsets that differ from the aggregate result. The workflow board offers inspection actions; it does not invent permission to drag backend-controlled job states. The timeline displays creation dates, not inferred completion dates. The evidence drawer lets users inspect a record while staying in the dashboard.

All demonstration data must be described as synthetic. Displayed synthetic scores demonstrate software mechanics; they are not evidence that a real candidate is superior or safe.

## Measurements in simple language

BLEU measures text overlap with references using corpus-level evaluation. ROUGE-1, ROUGE-2 and ROUGE-L summarize reference overlap in different ways. BERTScore uses encoder-based text similarity. These measures answer specific questions and are not universal measures of truth, usefulness or safety.

Paired bootstrap analysis estimates uncertainty by repeatedly resampling matched cases. Slices are subsets used to inspect more specific behavior. Human review adds judgments that automatic scores alone cannot establish.

For images, the implementation includes CLIPScore, FID and Inception Score. CLIPScore concerns image/text alignment. FID and Inception Score are collection-level measurements, not per-image grades. FID is lower-is-better; the UI's normalized improvement delta reverses its raw direction. Suitability requirements and missing evidence can block release even when exploratory measurements are available. Do not compare different metric scales as if they were interchangeable.

## Architecture

Next.js, React and TypeScript provide the web frontend. FastAPI/Pydantic provide the backend API. SQLAlchemy handles persistence. SQLite supports local development; PostgreSQL is the documented deployment database. Local workers and the Celery/Redis execution path support evaluation jobs. Private artifact storage can use local files or an S3-compatible service.

Imported outputs and supported pinned Hugging Face text/diffusion adapters feed the evaluation pipeline. Expiring sessions, owner/reviewer permissions, project scoping, artifact checksums, frozen manifests and audit events preserve access boundaries and traceability. Do not claim SSO, MFA, cryptographic report signatures or verified CUDA performance.

## Frontend design

The visual metaphor is a measurement laboratory: scattered specimen panels become aligned evidence. The landing uses scroll-linked video chapters, editorial typography, a light tinted ground and teal accent. The sign-in background is calm and light, with a readable form and video pause control. The product preview on the landing is interactive HTML and shows missing measurements honestly.

The dashboard shares the same tokens and adds restrained chart colors. GSAP/ScrollTrigger and Lenis drive landing motion; Recharts draws dashboard charts. Reduced-motion mode shows static posters and readable story chapters. Missing video keeps the poster and actions usable. Supplied logo and icon assets were prepared for web delivery.

## Current status

The local frontend implementation and its targeted checks are complete. Core pilot features are documented as implemented. This does not mean the application has completed production and scientific acceptance. Use SOURCE_02_CURRENT_STATUS.md for the latest frontend verification and the outstanding acceptance work.

Suggested team review responsibilities are proposals, not actual assignments: engineers can validate deployment and target hardware, QA can test physical devices and accessibility, and domain specialists can supply licensed benchmarks and independent reviewers.
