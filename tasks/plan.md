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
  8. Classify per-measure descriptive evidence, including annual-only, retired, series-break, and insufficient-temporal-evidence states. This bounded feasibility report does not approve numeric thresholds, minimum independent-period requirements, or forecast eligibility. TASK-0020 documents proposed source-based directions and fail-closed eligibility; TASK-0007 owner acceptance is recorded for the bounded three-vintage scope; TASK-0020 policy approvals and adequate independent history remain required before TASK-0021.
- **Checkpoint:** historical feasibility evidence is documented. Owner approved the four P0 sources for TASK-0008 on 2026-12-11. TASK-0007 bounded three-vintage review was owner-accepted on 2026-12-13; TASK-0020 policy approval remains separate and pending. The [owner review brief](../docs/superpowers/plans/2026-12-13-task-0007-owner-review-and-task-0020-policy-gates.md) distinguishes bounded historical acceptance from the separate TASK-0020 direction/threshold/history policy decisions. Neither gate authorizes a model by itself.

### Phase 3 — Data foundation
- [x] TASK-0008: Implemented and live-verified immutable acquisition and manifests for the four owner-approved P0 sources only. Preserve exact raw metadata/page responses, hashes, request URLs, release metadata, row counts, schema, CCN filter results, processing dates, and validation warnings. Store snapshots outside Git. Evidence: [CMS_INGESTION.md](../docs/CMS_INGESTION.md).
- [x] TASK-0009: Completed offline validation of the four owner-approved P0 snapshots before normalization. Owner-authorized implementation and Codespaces verification passed; 17 focused tests, 43 full-suite tests, Ruff, zero-error snapshot validation, and before/after SHA-256 immutability comparison are recorded. Additional CMS fields remain visible warnings. See [CMS snapshot validation](../docs/superpowers/plans/2026-12-11-task-0009-cms-snapshot-validation.md) and [CMS ingestion evidence](../docs/CMS_INGESTION.md).
- [x] TASK-0010: Owner-accepted Silver implementation and live verification for the four approved P0 sources; 69 records, verified lineage/integrity, deterministic outputs, immutable Bronze, 22 focused tests, and 65 full-suite tests. [Acceptance record](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: Owner-authorized DuckDB analytical store, Silver ingestion, schema and key constraints, Provider join integrity, interval coverage diagnostics, and atomic publication. Plan: [TASK-0011 implementation plan](../docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md).
- **Checkpoint:** TASK-0010 is owner-accepted. TASK-0011 proceeds on its dedicated feature branch; predictive development and P1/P2 expansion remain gated.

### Phase 4 — Descriptive analytics
- [x] TASK-0012: Facility-profile verification owner-accepted 2026-12-12; evidence commit `8b53339` is local and must be pushed/integrated before remote checklist closure.
- [x] TASK-0013: Owner-accepted 2026-12-12. Live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, benchmark-enriched DuckDB copy, and evidence verification complete (20 context-only, one suppressed, zero comparable). [Evidence](../docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0013-state-us-benchmarks.md).
- [x] TASK-0014: Owner-accepted 2026-12-12 after technical implementation and live validation on its dedicated feature branch. The corrected three-vintage CMS history derivative, 243 source versions, 151 resolved observations, immutable 8-table base, 62 focused/200 full passing tests, Ruff, and diff check are recorded. **This acceptance closes TASK-0014 only.** TASK-0015 dashboard tasks and TASK-0020 were separately authorized; TASK-0021 model fitting and merging to `main` remain separately gated. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0014-measure-trend-engine.md).
- [ ] TASK-0014A: Read-only per-measure coverage audit and descriptive trend readiness. Report all 21 configured measure keys, including zero-observation measures; MDS quarter-native displayable points and contiguous specification- and risk-adjustment-specific segments; separate annual, rolling-window and claims coverage; footnotes/missingness/conflicts; lifecycle and V19 timeline events. No forecasts, threshold/history approvals, source refresh, database writes, or external data transmission. Latest A head `0974ebe02b3d86f734432341de542fa4cef1ceac` passed GitHub Actions [run 49151919958](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49151919958): Python 3.12.16, 317 tests and Ruff. Live audit evidence is recorded in the linked report. PR #21 remains open/draft/unmerged and not mergeable because its TASK-0020 base and head histories have diverged; owner-directed branch integration is still required. [Design](../docs/superpowers/specs/2026-12-13-task-0014a-measure-coverage-audit-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014a-measure-coverage-audit.md) · [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014a-codespaces-coverage-audit.md) · [Draft PR #21](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/21).
- **Checkpoint:** descriptive outputs remain source-linked and separately validated. TASK-0014 is owner-accepted; TASK-0014A/B are descriptive/presentation follow-ups still pending owner checks. TASK-0020 is separately authorized and technically implemented, but its policy approvals remain pending; TASK-0021 remains gated on owner-approved direction/threshold/history policy, sufficient independent comparable history after definition/lifecycle/risk-adjustment boundaries, and measure-specific chronological evaluation design.

### Phase 5 — Dashboard

- [x] TASK-0015: Executive Overview — owner-accepted. Implementation, live Codespaces database load, Streamlit launch, unchanged database hash, 211 tests, Ruff, and diff checks verified. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [x] TASK-0016: Facility Profile — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0016-facility-profile.md).
- [x] TASK-0017: Quality Measures — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0017-quality-measures.md).
- [x] TASK-0018: Survey & Deficiency Summary — owner-accepted 2026-12-12 after live Codespaces review, 252 passing tests, Ruff, diff checks, and unchanged TASK-0014 database hash. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md).
- [x] TASK-0019: Staffing & Benchmark Analytics — owner-accepted 2026-12-12 after TASK-0018 reconciliation, independent crosswalk review, current CI (281 tests and Ruff), and live Codespaces review. The accepted TASK-0014 DuckDB hash was unchanged before/after Streamlit launch. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0019-staffing-benchmark-analytics-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0019-staffing-benchmark-analytics.md).
- [ ] TASK-0014B: Measure Readiness presentation — fifth read-only dashboard page from the TASK-0014A audit contract, preserving native-grain coverage, per-measure policy gates, and specification/lifecycle/risk-adjustment timeline; existing Quality Measures chart page unchanged. Latest implementation commit `5cb3cae85805bdd021ba99e94b071bfcce7b86f6` passed GitHub Actions [run 49154263733](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49154263733): Python 3.12.16, 327 tests and Ruff. Fresh Codespaces visual review of the enhanced leadership summary, representative DON/QAPI comprehension validation, and owner acceptance remain pending. PR #22 is open/draft/unmerged, stacked on PR #21. [Design](../docs/superpowers/specs/2026-12-13-task-0014b-measure-readiness-presentation-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Draft PR #22](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/22). PR #12 remains open and unmerged.
- **Checkpoint:** TASK-0015 through TASK-0019 are owner-accepted. TASK-0019 acceptance closes this task only; PR #12 remains open and unmerged. TASK-0020 technical implementation is complete but owner policy review is pending; TASK-0021 onward remain forecast-evidence/owner gated. No merge to `main` or deployment is implied.

### Phase 6 — Predictive decision support

- [x] TASK-0020: Measure-specific deterioration direction, threshold status, lifecycle, and forecast eligibility — **technical implementation complete; owner policy review pending** on `phase-0/task-0020-measure-eligibility`. 21 policies: 17 descriptive-only, four suppressed, zero forecast-eligible; thresholds and minimum independent-history counts remain unresolved. CI runs 49073243507 (code/policy head) and 49073741398 (consolidated branch head): 308 tests passed and Ruff passed. See [design](../docs/superpowers/specs/2026-12-12-task-0020-measure-eligibility-design.md), [plan](../docs/superpowers/plans/2026-12-12-task-0020-measure-eligibility.md), [policy](../config/measure_deterioration_policy.json), and [evidence](../docs/superpowers/evidence/2026-12-12-task-0020-measure-eligibility.md).
- TASK-0021: Implement simple baseline forecasts only for measures passing approved gates.
- TASK-0022: Test candidate models only where sufficient independent and comparable history exists.
- TASK-0023: Evaluate calibration and feature explanations.
- TASK-0024: Implement measure-specific status and suppression logic.
- **Checkpoint:** TASK-0007's bounded three-vintage assessment was owner-accepted 2026-12-13. TASK-0020 owner approval of per-measure direction/threshold/history policy, sufficient independent comparable history after specification/lifecycle boundaries, and per-measure chronological evaluation must still precede forecasts or model promotion. TASK-0020 technical completion does not authorize TASK-0021. See the [owner review brief](../docs/superpowers/plans/2026-12-13-task-0007-owner-review-and-task-0020-policy-gates.md).

### Phase 7 — Portfolio release

- TASK-0025: Reproducibility and regression tests.
- TASK-0026: Methodology, model cards, evaluation, and limitations documentation.
- TASK-0027: Portfolio presentation and tagged release after owner approval.

### Phase 8 — Grounded Intelligence and Leadership Synthesis

This is a separate optional workstream, not part of the predictive modeling path.

- TASK-0028: Define a validated synthesis payload containing verified, non-suppressed DuckDB summaries, citations, comparability and missingness context.
- TASK-0029: Generate a one-page QAPI/clinical leadership briefing; the LLM drafts wording only and does not invent findings or prescribe actions.
- TASK-0030: Add a deterministic pytest publication gate for suppressed-measure leakage, non-comparable deltas, unsupported values/citations, causal/compliance claims, and missingness errors.
- TASK-0031: Record source and payload hashes, model/provider and prompt versions, evaluation results, human approval, and final briefing hash.
- **Checkpoint:** no external transmission, distribution, or operational action without separate provider/data-sharing approval; deterministic analytics remain authoritative.

## Key risks
See [risk_register.md](../docs/risk_register.md). Highest risks are source/schema drift, temporal comparability, definition changes, insufficient history, temporal leakage, and overstating model maturity.

## Open decisions
- Confirm whether repository visibility should remain public (currently public).
- Owner-approved P0 acquisition only; no P1/P2 source expansion without separate approval.
- TASK-0007 bounded three-vintage historical-feasibility findings were owner-accepted 2026-12-13; see [acceptance evidence](../docs/superpowers/evidence/2026-12-13-task-0007-owner-acceptance.md). TASK-0020 policy approval, sufficient independent comparable history, and chronological evaluation remain prerequisites for TASK-0021. See the [owner review and policy gate brief](../docs/superpowers/plans/2026-12-13-task-0007-owner-review-and-task-0020-policy-gates.md).
- Numeric meaningful-change thresholds and minimum independent-history requirements remain unresolved per measure; no prediction threshold or model promotion is pre-approved.
- Phase 8 is an approved roadmap direction only; external LLM integration/data transmission remains separately gated.
