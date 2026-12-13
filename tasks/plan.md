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
- Curate external GitHub references separately; references are not dependencies by default.

## Task index
Tasks are maintained in [todo.md](todo.md).

### Phase 0 — Repository foundation
- TASK-0001: Establish repository charter, rules, and initial structure.
- TASK-0002: Establish Python quality gates and CI.
- **Checkpoint:** environment resolves, smoke test passes, Ruff passes, CI workflow is valid.

### Phase 1 — CMS source discovery and first live-data slice
- [x] TASK-0003: Revalidate CMS catalog and candidate dataset identifiers; findings: [CMS_SOURCE_DISCOVERY.md](../docs/CMS_SOURCE_DISCOVERY.md).
- [x] TASK-0004: Publish machine-readable CMS source registry and GitHub reference catalog; details: [CMS_SOURCE_REGISTRY.md](../docs/CMS_SOURCE_REGISTRY.md).
- TASK-0005: Implemented bounded CMS discovery client and mocked tests; execute live metadata/query probes and verify target CCN presence. Findings: [CMS_LIVE_DISCOVERY.md](../docs/CMS_LIVE_DISCOVERY.md).
- **Checkpoint:** owner reviews source registry before bulk ingestion. Live metadata probing is allowed only as a small, non-destructive discovery request; no bulk ingestion.

### Phase 2 — Historical feasibility
- [x] TASK-0006: Inventory available CMS historical archives and publication vintages. Completed within the bounded three-vintage scope; see [CMS_HISTORICAL_ARCHIVE_INVENTORY.md](../docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md).
- [x] TASK-0007: Completed bounded measure-level comparability assessment. Keep MDS and claims as separate measure families. Use the archive samples to:
  1. Validate row-key uniqueness and count distinct `(Measure Code, Resident type, Measure Period)` keys per source and measure.
  2. Compare score and footnote fields only for exact matching keys across archive vintages; distinguish score revisions from processing-date changes.
  3. Report per-measure period coverage, code/description continuity, missing values, footnote states, and duplicate keys.
  4. Interpret MDS Q1–Q4 values as quarter-level fields within the four-quarter `Measure Period`; do not count the four-quarter average or repeated archive snapshots as independent observations.
  5. Interpret claims adjusted/observed/expected scores against their source date-range period; do not convert overlapping claims windows into quarterly observations.
  6. Map every observed MDS and claims PDC code to its applicable technical specification, effective date, and material lifecycle/version boundary.
  7. Review CMS Data Collection Interval date ranges while keeping them distinct from published Measure Periods and claims reporting periods.
  8. Classify per-measure descriptive evidence, including annual-only, retired, series-break, and insufficient-temporal-evidence states. Do not decide deterioration direction, thresholds, or forecast eligibility; those belong to TASK-0020 after owner review.
- **Checkpoint:** historical feasibility evidence is documented. Owner approved the four P0 sources for TASK-0008 on 2026-12-11 and reviewed the bounded feasibility findings on 2026-12-12 as the prerequisite for TASK-0020 authorization. That review did not authorize forecasting.

### Phase 3 — Data foundation
- [x] TASK-0008: Implemented and live-verified immutable acquisition and manifests for the four owner-approved P0 sources only. Preserve exact raw metadata/page responses, hashes, request URLs, release metadata, row counts, schema, CCN filter results, processing dates, and validation warnings. Store snapshots outside Git. Evidence: [CMS_INGESTION.md](../docs/CMS_INGESTION.md).
- [x] TASK-0009: Completed offline validation of the four owner-approved P0 snapshots before normalization. Owner-authorized implementation and Codespaces verification passed; 17 focused tests, 43 full-suite tests, Ruff, zero-error snapshot validation, and before/after SHA-256 immutability comparison are recorded. Additional CMS fields remain visible warnings. See [CMS snapshot validation](../docs/superpowers/plans/2026-12-11-task-0009-cms-snapshot-validation.md) and [CMS ingestion evidence](../docs/CMS_INGESTION.md).
- [x] TASK-0010: Owner-accepted Silver implementation and live verification for the four approved P0 sources; 69 records, verified lineage/integrity, deterministic outputs, immutable Bronze, 22 focused tests, and 65 full-suite tests. [Acceptance record](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: DuckDB analytical-store implementation is committed on `phase-0/task-0011-duckdb-analytical-store` and prepared for owner review in [draft PR #15](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/15); GitHub Actions run [48938184446](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48938184446) passed. The plan-required live double-build/logical reproducibility and Silver immutability evidence, plus explicit owner acceptance, remain outstanding. Plan: [TASK-0011 implementation plan](../docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md).
- **Checkpoint:** TASK-0010 is owner-accepted. TASK-0011 proceeds on its dedicated feature branch; predictive development and P1/P2 expansion remain gated.

### Phase 4 — Descriptive analytics
- [x] TASK-0012: Facility-profile verification owner-accepted 2026-12-12; evidence commit `8b53339` is local and must be pushed/integrated before remote checklist closure.
- [x] TASK-0013: Owner-accepted 2026-12-12. Live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, benchmark-enriched DuckDB copy, and evidence verification complete (20 context-only, one suppressed, zero comparable). [Evidence](../docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0013-state-us-benchmarks.md).
- [x] TASK-0014: Owner-accepted 2026-12-12 after technical implementation and live validation on its dedicated feature branch. The corrected three-vintage CMS history derivative, 243 source versions, 151 resolved observations, immutable 8-table base, 62 focused/200 full passing tests, Ruff, and diff check are recorded. **This acceptance closes TASK-0014 only; TASK-0015 dashboard work, TASK-0020 predictive eligibility work, and merging to `main` require separate authorization.** [Evidence](../docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0014-measure-trend-engine.md).
- **Checkpoint:** descriptive outputs remain source-linked and separately validated. TASK-0014 is owner-accepted; separate owner authorization is required before downstream dashboard or predictive tasks begin.

### Phase 5 — Dashboard
- [x] TASK-0015: Executive Overview — technically complete on `phase-0/task-0015-executive-overview`; live Codespaces database load and Streamlit launch verified, selected database hash unchanged, `uv.lock` committed, 211 local/CI tests passed, Ruff and diff checks passed. Owner acceptance remains separate and unrecorded. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [x] TASK-0016: Facility Profile — page, native theme, and AppTest implementation are on PR #3 (ready for owner review); current branch-head CI quality check passed (run [49039808833](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49039808833)). Shared five-view/four-viewport and manual keyboard smoke checks are owner-confirmed; Facility Profile field/error-state review and formal owner acceptance remain open.
- [x] TASK-0017: Quality Measures Explorer — reconciled implementation and tests on PR #10 (ready for owner review); 234-test/Ruff CI evidence is recorded and current branch-head CI passed (run [49040189236](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040189236)). Shared browser smoke checks are complete; grain-specific selector, chart-selection, tooltip, and table-synchronization review plus formal owner acceptance remain open.
- [x] TASK-0018: Survey & Deficiency Summary — reconciled implementation and tests on PR #11 (ready for owner review); 251-test/Ruff CI evidence is recorded and current branch-head CI passed (run [49040449391](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040449391)). Shared browser smoke checks are complete; task-specific review of displayed source states/cycle semantics and formal owner acceptance remain open.
- [x] TASK-0019: Staffing & Benchmark Analytics — reconciled implementation and tests on PR #12 (ready for owner review); 278-test/Ruff CI evidence is recorded and current branch-head CI passed (run [49040828866](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040828866)). Shared browser smoke checks are complete; task-specific review of field/geography display and formal owner acceptance remain open.
- Dashboard MVP data-path verifier: read-only integration check across four distinct dashboard loader functions, pinned TASK-0014/TASK-0013 artifact lineage, all 151 resolved observations, and TASK-0020 suppression guards. Owner-side live artifact verification, database-hash immutability, 20/20 viewport checks, and manual keyboard-navigation acceptance are complete; formal owner review remains open.
- **Checkpoint:** TASK-0015 through TASK-0019 and the dashboard verifier are technically implemented with passing CI. The owner confirmed all five views render at 320px, 768px, 1024px, and 1440px, manually confirmed keyboard navigation, and verified the accepted DuckDB hash was unchanged across the full browser session. Browser console/network inspection and task-specific interactive/content reviews remain open; formal owner acceptance remains a separate gate. TASK-0020 definitions/eligibility are technically implemented for owner review only; no forecasting, merge to `main`, or deployment is implied.

### Phase 6 — Predictive decision support
- [x] TASK-0020: Measure-level deterioration direction, metric grain, threshold policy, provisional screening floors, and suppression definitions are implemented on `phase-0/task-0020-deterioration-eligibility-reconciled` (PR #13 ready for owner review); CI passed 285 tests and Ruff ([run 49041056803](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49041056803)). All 21 measures remain forecast-suppressed and thresholds unset. Formal owner review remains open; TASK-0021+ still requires separate approval. See [design](../docs/superpowers/specs/2026-12-12-task-0020-deterioration-eligibility-design.md), [plan](../docs/superpowers/plans/2026-12-12-task-0020-deterioration-eligibility.md), and [evidence](../docs/superpowers/evidence/2026-12-12-task-0020-deterioration-eligibility.md).
- TASK-0021: Implement simple baseline forecasts.
- TASK-0022: Test candidate models only where sufficient history exists.
- TASK-0023: Evaluate calibration and feature explanations.
- TASK-0024: Implement measure-specific status and suppression logic.
- **Checkpoint:** TASK-0020 definitions do not authorize forecasting. TASK-0021 baseline forecasts, TASK-0022 candidate models, TASK-0023 calibration, and TASK-0024 decision-support implementation each require separate explicit owner authorization. No measure may be promoted solely by passing a screening floor.

### Phase 7 — Portfolio release
- TASK-0025: Reproducibility and regression tests.
- TASK-0026: Methodology, model cards, evaluation, and limitations documentation.
- TASK-0027: Portfolio presentation and tagged release after owner approval.

## Key risks
See [risk_register.md](../docs/risk_register.md). Highest risks are source/schema drift, temporal comparability, definition changes, insufficient history, temporal leakage, and overstating model maturity.

## Open decisions
- Confirm whether repository visibility should remain public (currently public).
- Owner-approved P0 acquisition only; no P1/P2 source expansion without separate approval.
- Approve forecast eligibility rules only after historical feasibility results are available.
- No prediction threshold or model promotion is pre-approved.
