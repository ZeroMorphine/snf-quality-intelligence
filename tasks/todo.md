# Task Checklist

## Phase 0 — Repository foundation
- [x] TASK-0001: Establish repository charter, rules, and initial structure.
- [ ] TASK-0002: Establish Python quality gates and CI.
- [ ] Verify local uv lockfile generation and commit the resulting `uv.lock`.

### Phase 0 checkpoint
- [ ] `uv sync --dev` completes and produces a committed lockfile.
- [ ] `uv run pytest` passes.
- [ ] `uv run ruff check .` passes.
- [ ] GitHub Actions workflow passes on the feature branch.
- [ ] Owner reviews Phase 0 before Phase 1 begins.

## Phase 1 — CMS source discovery
- [ ] TASK-0003: Revalidate CMS catalog and candidate dataset identifiers.
- [ ] TASK-0004: Publish source registry with fields, periods, refresh cadence, and provenance requirements.
- [ ] Owner reviews source registry.

## Phase 2 — Historical feasibility
- [ ] TASK-0005: Inventory CMS historical archives and publication vintages.
- [ ] TASK-0006: Assess distinct comparable reporting periods per measure; document eligibility/suppression.
- [ ] Owner reviews feasibility before predictive work.

## Phase 3 — Data foundation
- [ ] TASK-0007: Immutable ingestion and manifests.
- [ ] TASK-0008: Schema validation and data-quality checks.
- [ ] TASK-0009: Normalization and lineage.
- [ ] TASK-0010: DuckDB analytical tables and join-integrity checks.

## Phase 4 — Descriptive analytics
- [ ] TASK-0011: Verify facility profile.
- [ ] TASK-0012: Wisconsin and U.S. benchmarks.
- [ ] TASK-0013: Measure-specific descriptive trend engine.

## Phase 5 — Dashboard
- [ ] TASK-0014: Executive Overview.
- [ ] TASK-0015: Facility Profile.
- [ ] TASK-0016: Quality Measures.
- [ ] TASK-0017: Survey & Deficiency Intelligence.
- [ ] TASK-0018: Staffing & Benchmark Analytics.

## Phase 6 — Predictive decision support
- [ ] TASK-0019: Measure-specific deterioration definitions and eligibility.
- [ ] TASK-0020: Baseline forecasts.
- [ ] TASK-0021: Candidate models and chronological validation.
- [ ] TASK-0022: Calibration and explanations.
- [ ] TASK-0023: Measure-level decision support and suppression.

## Phase 7 — Portfolio release
- [ ] TASK-0024: Reproducibility and regression tests.
- [ ] TASK-0025: Methodology, model cards, evaluation, limitations.
- [ ] TASK-0026: Portfolio presentation and owner-approved release.
