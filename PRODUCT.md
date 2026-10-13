# TOPPER
<!-- impeccable:product-schema 1 -->

## Platform
web

## Stack
Delegated by the user's instruction to proceed with recommendations. Follow the supplied plan: Next.js/TypeScript, FastAPI/Pydantic, SQLAlchemy, PostgreSQL deployment, and CPU/GPU metric separation. SQLite is a development convenience, not a production recommendation.

## Users
Assumption from the plan: ML engineers and evaluation reviewers deciding whether a candidate model is ready for a specific task.

## Product Purpose
Turn versioned datasets and model outputs into reproducible comparisons, blinded judgments, and evidence-linked release decisions.

## Operating Context
Import-first workflows on a Windows development machine. GPU hardware, deployment host, licenses, and real pilot data are unknown.

## Capabilities and Constraints
Build a working text vertical slice first. Never fabricate unavailable metrics or allow missing required evidence to pass. Image metrics must retain collection-level semantics. Seeds do not imply hardware-independent generation reproducibility.

## Evidence on Hand
TOPPER_Application_Build_Plan.md is the source brief. No real benchmark results, models, or datasets were supplied. Any included example is synthetic.

## Product Principles
- Evidence before recommendation.
- Immutable experiment inputs and published snapshots.
- Separate execution status from scientific decisions.
- Preserve individual human judgments and provenance.
- Label limitations and missing evidence explicitly.
