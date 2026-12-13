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
- [x] Owner reviewed the bounded feasibility findings on 2026-12-12 as the prerequisite for TASK-0020 authorization; this did not authorize forecast implementation.

## Phase 3 — Data foundation
- [x] TASK-0008: Immutable acquisition and manifests for four owner-approved P0 sources.
- [x] TASK-0009: Offline schema and data-quality validation; Codespaces verification, lint, full tests, zero-error snapshot validation, and raw-file hash immutability evidence accepted.
- [x] TASK-0010: Silver implementation, retained-snapshot verification, and owner acceptance complete; 22 focused tests, 65 full-suite tests, Ruff, and diff check passed. See [acceptance record](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: DuckDB analytical-store implementation committed on its remote branch and surfaced for owner review in [draft PR #15](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/15); CI run [48938184446](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48938184446) passed. Live double-build/logical reproducibility, Silver immutability evidence, and explicit owner acceptance remain outstanding. See [implementation plan](../docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md).

## Phase 4 — Descriptive analytics
- [x] TASK-0012: Facility-profile verification owner-accepted 2026-12-12; evidence commit `8b53339` is local and must be pushed/integrated before remote checklist closure.
- [x] TASK-0013: Owner-accepted 2026-12-12. Live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, benchmark-enriched DuckDB copy, and evidence verification complete (20 context-only, one suppressed, zero comparable). [Evidence](../docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0013-state-us-benchmarks.md).
- [x] TASK-0014: Owner-accepted 2026-12-12 on `phase-0/task-0014-trend-engine-design`; live three-vintage CMS validation and corrected external DuckDB derivative verified. 243 source versions, 151 resolved observations, 6 footnote-28 annual versions, 24 preserved quarter-footnote cells, and all 8 base tables unchanged. Focused tests 62 passed, full suite 200 passed, Ruff and diff check passed. Acceptance closes TASK-0014 only; downstream tasks and merging remain separately gated. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0014-measure-trend-engine.md).

## Phase 5 — Dashboard
- [x] TASK-0015: Executive Overview — technically complete on `phase-0/task-0015-executive-overview`; accepted TASK-0014 database loaded in Codespaces, Streamlit server started and web preview opened, database hash unchanged, lockfile committed, 211 local and CI tests passed, Ruff and diff checks passed. **Owner acceptance remains a separate, unrecorded gate.** [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [x] TASK-0016: Facility Profile — technical implementation and CI complete on `phase-0/task-0016-facility-profile` (PR #3 ready for owner review; current head quality check passed in run [49039808833](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49039808833)). Included in owner-reported five-view/four-viewport and manual keyboard smoke checks. Facility Profile field/error-state review and formal owner acceptance remain open.
- [x] TASK-0017: Quality Measures — technical implementation and CI complete on `phase-0/task-0017-quality-measures-reconciled` (PR #10 ready for owner review; 234 tests and Ruff pass, latest head check run [49040189236](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040189236)). Included in shared live browser/keyboard smoke checks. Grain-specific selectors, chart selection, tooltips, and table synchronization still need task-specific owner review and formal acceptance.
- [x] TASK-0018: Survey & Deficiency Intelligence — technical implementation and CI complete on `phase-0/task-0018-survey-deficiency-reconciled` (PR #11 ready for owner review; 251 tests and Ruff pass, latest head check run [49040449391](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040449391)). This remains a read-only P0 Provider Information cycle summary, not a citation-level deficiency register. Shared live browser/keyboard smoke checks are complete; source-state/cycle-semantics review and formal owner acceptance remain open.
- [x] TASK-0019: Staffing & Benchmark Analytics — technical implementation and CI complete on `phase-0/task-0019-staffing-benchmark-reconciled` (PR #12 ready for owner review; 278 tests and Ruff pass, latest head check run [49040828866](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040828866)). Includes 16 context-only mappings, 8 facility-only fields, and 6 source footnotes. Shared live browser/keyboard smoke checks are complete; field/geography display review and formal owner acceptance remain open.

- [x] Dashboard MVP data-path verifier — read-only check across four distinct dashboard data-loader functions, pinned TASK-0014/TASK-0013 lineage and hashes, 151 resolved observations, and all TASK-0020 suppression safeguards; 307 CI tests and Ruff pass. Owner-side live artifact verification, before/after database hash, 20/20 viewport checks, and manual keyboard-navigation acceptance are complete. Formal owner acceptance remains open.

## Phase 6 — Predictive decision support
- [x] TASK-0020: Measure-specific deterioration definitions and eligibility — authorized and technically implemented on `phase-0/task-0020-deterioration-eligibility-reconciled`; reconciled proposal is in PR #13, ready for owner review. All 21 measures remain forecast-suppressed and all numeric thresholds remain unset; 285 CI tests and Ruff pass. Formal owner review remains open; TASK-0021+ requires separate owner approval.
- [ ] TASK-0021: Baseline forecasts.
- [ ] TASK-0022: Candidate models and chronological validation.
- [ ] TASK-0023: Calibration and explanations.
- [ ] TASK-0024: Measure-level decision support and suppression.

## Phase 7 — Portfolio release
- [ ] TASK-0025: Reproducibility and regression tests.
- [ ] TASK-0026: Methodology, model cards, evaluation, limitations.
- [ ] TASK-0027: Portfolio presentation and owner-approved release.
