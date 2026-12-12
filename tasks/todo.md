# Task Checklist

## Phase 0 — Repository foundation
- [x] TASK-0001: Establish repository charter, rules, and initial structure.
- [x] TASK-0002: Establish Python quality gates and CI.
- [x] Verify local uv lockfile generation and commit `uv.lock`.

## Phase 1 — CMS source discovery and first live-data slice
- [x] TASK-0003: Revalidate CMS catalog and candidate dataset identifiers.
- [x] TASK-0004: Publish machine-readable source registry and reference catalog.
- [x] TASK-0005: Implement bounded discovery and verify live source behavior.
- [x] Owner approved four P0 source contracts for TASK-0008; P1/P2 excluded except the explicit TASK-0013 exception recorded in README.

## Phase 2 — Historical feasibility
- [x] TASK-0006: Bounded CMS archive inventory and target-row verification.
- [x] TASK-0007: Bounded measure comparability assessment.
- [x] Owner reviewed TASK-0007 feasibility findings on 2026-12-12 and authorized TASK-0020 only; baseline forecasts and later predictive tasks remain separately gated.

## Phase 3 — Data foundation
- [x] TASK-0008: Immutable acquisition and manifests for four owner-approved P0 sources.
- [x] TASK-0009: Offline schema and data-quality validation; Codespaces verification, lint, full tests, zero-error snapshot validation, and raw-file hash immutability evidence accepted.
- [x] TASK-0010: Silver implementation, retained-snapshot verification, and owner acceptance complete; 22 focused tests, 65 full-suite tests, Ruff, and diff check passed. See [acceptance record](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: Owner-authorized DuckDB analytical store; committed on its dedicated remote feature branch. Local owner acceptance/evidence integration status must be reconciled before task close. See [implementation plan](../docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md).

## Phase 4 — Descriptive analytics
- [x] TASK-0012: Facility-profile verification owner-accepted 2026-12-12; evidence commit `8b53339` is local and must be pushed/integrated before remote checklist closure.
- [x] TASK-0013: Owner-accepted 2026-12-12. Live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, benchmark-enriched DuckDB copy, and evidence verification complete (20 context-only, one suppressed, zero comparable). [Evidence](../docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0013-state-us-benchmarks.md).
- [x] TASK-0014: Owner-accepted 2026-12-12 on `phase-0/task-0014-trend-engine-design`; live three-vintage CMS validation and corrected external DuckDB derivative verified. 243 source versions, 151 resolved observations, 6 footnote-28 annual versions, 24 preserved quarter-footnote cells, and all 8 base tables unchanged. Focused tests 62 passed, full suite 200 passed, Ruff and diff check passed. Acceptance closes TASK-0014 only; downstream tasks and merging remain separately gated. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0014-measure-trend-engine.md).

## Phase 5 — Dashboard
- [x] TASK-0015: Executive Overview — technically complete on `phase-0/task-0015-executive-overview`; accepted TASK-0014 database loaded in Codespaces, Streamlit server started and web preview opened, database hash unchanged, lockfile committed, 211 local and CI tests passed, Ruff and diff checks passed. **Owner acceptance remains a separate, unrecorded gate.** [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [ ] TASK-0016: Facility Profile.
- [ ] TASK-0017: Quality Measures.
- [ ] TASK-0018: Survey & Deficiency Intelligence — technically implemented on `phase-0/task-0018-survey-deficiency-summary`; read-only P0 Provider Information cycle summary only (not citation-level); 260 tests and Ruff pass. Draft PR review and owner acceptance remain separate.
- [ ] TASK-0019: Staffing & Benchmark Analytics — technically implemented on `phase-0/task-0019-staffing-benchmark-analytics`; 16 context-only mappings, seven U.S.-only P1 fields, eight facility-only fields, and six source footnotes. 287 tests and Ruff pass. Draft PR review, live external database verification, and owner acceptance remain separate.\n- [x] Dashboard MVP data-path verifier — implemented on `phase-0/dashboard-mvp-data-verification`; read-only check across all four dashboard data loaders, accepted TASK-0014 identity/hash, source lineage, and TASK-0020 suppression safeguards. 302 tests and Ruff pass; live external artifact and UI acceptance remain open.

## Phase 6 — Predictive decision support
- [ ] TASK-0020: Measure-specific deterioration definitions and eligibility — authorized 2026-12-12; implementation submitted on `phase-0/task-0020-deterioration-eligibility` for owner review. All 21 current definitions are suppressed and numeric thresholds remain unset.
- [ ] TASK-0021: Baseline forecasts — requires separate owner authorization after TASK-0020 review.
- [ ] TASK-0022: Candidate models and chronological validation.
- [ ] TASK-0023: Calibration and explanations.
- [ ] TASK-0024: Measure-level decision support and suppression.

## Phase 7 — Portfolio release
- [ ] TASK-0025: Reproducibility and regression tests.
- [ ] TASK-0026: Methodology, model cards, evaluation, limitations.
- [ ] TASK-0027: Portfolio presentation and owner-approved release.
