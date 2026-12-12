# Task Checklist

## Phase 0 — Repository foundation
- [x] TASK-0001: Establish repository charter, rules, and initial structure.
- [x] TASK-0002: Establish Python quality gates and CI.
- [x] Verify local uv lockfile generation and commit \`uv.lock\`.

## Phase 1 — CMS source discovery and first live-data slice
- [x] TASK-0003: Revalidate CMS catalog and candidate dataset identifiers.
- [x] TASK-0004: Publish machine-readable source registry and reference catalog.
- [x] TASK-0005: Implement bounded discovery and verify live source behavior.
- [x] Owner approved four P0 source contracts for TASK-0008; P1/P2 excluded.

## Phase 2 — Historical feasibility
- [x] TASK-0006: Bounded CMS archive inventory and target-row verification.
- [x] TASK-0007: Bounded measure comparability assessment.
- [ ] Owner reviews feasibility findings before predictive development.

## Phase 3 — Data foundation
- [x] TASK-0008: Immutable acquisition and manifests for four owner-approved P0 sources.
- [x] TASK-0009: Offline schema and data-quality validation; Codespaces verification, lint, full tests, zero-error snapshot validation, and raw-file hash immutability evidence accepted.
- [ ] TASK-0010: Owner-authorized Silver implementation in progress; run focused/full tests, Ruff, and retained-snapshot verification. See [implementation plan](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: DuckDB analytical tables and join-integrity checks.

## Phase 4 — Descriptive analytics
- [ ] TASK-0012: Verify facility profile.
- [ ] TASK-0013: Wisconsin and U.S. benchmarks.
- [ ] TASK-0014: Measure-specific descriptive trend engine.

## Phase 5 — Dashboard
- [ ] TASK-0015: Executive Overview.
- [ ] TASK-0016: Facility Profile.
- [ ] TASK-0017: Quality Measures.
- [ ] TASK-0018: Survey & Deficiency Intelligence.
- [ ] TASK-0019: Staffing & Benchmark Analytics.

## Phase 6 — Predictive decision support
- [ ] TASK-0020: Measure-specific deterioration definitions and eligibility.
- [ ] TASK-0021: Baseline forecasts.
- [ ] TASK-0022: Candidate models and chronological validation.
- [ ] TASK-0023: Calibration and explanations.
- [ ] TASK-0024: Measure-level decision support and suppression.

## Phase 7 — Portfolio release
- [ ] TASK-0025: Reproducibility and regression tests.
- [ ] TASK-0026: Methodology, model cards, evaluation, limitations.
- [ ] TASK-0027: Portfolio presentation and owner-approved release.
