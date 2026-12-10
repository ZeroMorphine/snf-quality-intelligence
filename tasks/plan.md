# Implementation Plan: SNF Quality Intelligence

## Overview
Build a small, local-first portfolio prototype for facility-level SNF quality analytics using public CMS data, then add measure-specific predictive decision support only where historical evidence and validation justify it.

## Architecture decisions
- Keep this repository separate from `snf-acuity-tools` and MASC-EW.
- Use Python/uv, Streamlit, DuckDB, pandas, Plotly, Pandera, pytest, Ruff, and GitHub Actions.
- Use public facility-level data only; no PHI or resident-level prediction.
- Preserve immutable source snapshots and lineage.
- Treat publication vintage and reporting period as distinct concepts.
- Forecast each measure independently; no aggregate facility risk score.
- Human users retain decision authority; suppress unsupported forecasts.

## Task index
Tasks are maintained in [todo.md](todo.md).

### Phase 0 — Repository foundation
- TASK-0001: Establish repository charter, rules, and initial structure.
- TASK-0002: Establish Python quality gates and CI.
- **Checkpoint:** environment resolves, smoke test passes, Ruff passes, CI workflow is valid.

### Phase 1 — CMS source discovery
- [x] TASK-0003: Revalidate CMS catalog and candidate dataset identifiers; findings: [CMS_SOURCE_DISCOVERY.md](../docs/CMS_SOURCE_DISCOVERY.md).
- TASK-0004: Publish source registry with exact fields, resource URLs, periods, refresh cadence, and provenance requirements.
- **Checkpoint:** owner reviews source registry before ingestion.

### Phase 2 — Historical feasibility
- TASK-0005: Inventory available CMS historical archives and publication vintages.
- TASK-0006: Assess distinct comparable reporting periods per measure and document forecast eligibility.
- **Checkpoint:** owner reviews feasibility before predictive development.

### Phase 3 — Data foundation
- TASK-0007: Implement immutable ingestion and manifests.
- TASK-0008: Add schema validation and data-quality checks.
- TASK-0009: Normalize records and preserve lineage.
- TASK-0010: Build DuckDB analytical tables and join-integrity checks.
- **Checkpoint:** reproducible ingestion, validation, and lineage evidence.

### Phase 4 — Descriptive analytics
- TASK-0011: Verify facility profile.
- TASK-0012: Build Wisconsin and U.S. benchmark calculations.
- TASK-0013: Build measure-specific descriptive trend engine.
- **Checkpoint:** analytical outputs independently tested and source-linked.

### Phase 5 — Dashboard
- TASK-0014: Executive Overview.
- TASK-0015: Facility Profile.
- TASK-0016: Quality Measures.
- TASK-0017: Survey & Deficiency Intelligence.
- TASK-0018: Staffing & Benchmark Analytics.
- **Checkpoint:** dashboard labels source freshness, reporting period, and provenance.

### Phase 6 — Predictive decision support
- TASK-0019: Define measure-level deterioration direction, thresholds, and eligibility.
- TASK-0020: Implement simple baseline forecasts.
- TASK-0021: Test candidate models only where sufficient history exists.
- TASK-0022: Evaluate calibration and feature explanations.
- TASK-0023: Implement measure-specific status and suppression logic.
- **Checkpoint:** per-measure chronological evaluation and model documentation reviewed by owner.

### Phase 7 — Portfolio release
- TASK-0024: Reproducibility and regression tests.
- TASK-0025: Methodology, model cards, evaluation, and limitations documentation.
- TASK-0026: Portfolio presentation and tagged release after owner approval.

## Key risks
See [risk_register.md](../docs/risk_register.md). Highest risks are source/schema drift, temporal comparability, definition changes, insufficient history, temporal leakage, and overstating model maturity.

## Open decisions
- Confirm whether repository visibility should remain public (currently public).
- Approve source registry after live CMS verification.
- Approve forecast eligibility rules only after historical feasibility results are available.
- No prediction threshold or model promotion is pre-approved.
