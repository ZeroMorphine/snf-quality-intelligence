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
  8. Classify per-measure descriptive evidence, including annual-only, retired, series-break, and insufficient-temporal-evidence states. This bounded feasibility report does not approve numeric thresholds, minimum independent-period requirements, or forecast eligibility. TASK-0020's source-score directions were separately owner-approved on 2026-12-13; thresholds, minimum-history requirements, adequate independent history, and chronological validation remain unresolved before TASK-0021.
- **Checkpoint:** historical feasibility evidence is documented. Owner approved the four P0 sources for TASK-0008 on 2026-12-11. TASK-0007 bounded three-vintage review was owner-accepted on 2026-12-13. TASK-0020's source-score direction gate was separately approved; thresholds, independent-history requirements, sufficient comparable history, chronological evaluation, and TASK-0021 authorization remain separate gates. See the [owner decision evidence](../docs/superpowers/evidence/2026-12-13-task-0020-owner-direction-approval.md).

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
- [x] TASK-0014A: Read-only per-measure coverage audit — accepted for the owner-directed descriptive handoff. The audit covers all 21 configured measures; reports native-grain history, specification and risk-adjustment segments; preserves missing/conflict/footnote states; and did not modify the accepted TASK-0014 database (SHA-256 unchanged). Original A code head passed [run 49151919958](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49151919958): 317 tests and Ruff. Final A handoff head `3e8f73ae801fac676c5118851a3708d546f055f6` passed integration run [49156126931](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49156126931). PR #21 was merged into the TASK-0020 feature branch by `3dd588efb5bcce44e98a416a19dae879fe387b8d`; post-merge run [49157499757](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49157499757) passed 318 tests and Ruff. Acceptance remains limited to read-only descriptive analysis; no forecast policy approval or TASK-0021 authorization is implied. [Design](../docs/superpowers/specs/2026-12-13-task-0014a-measure-coverage-audit-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014a-measure-coverage-audit.md) · [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014a-codespaces-coverage-audit.md) · [Merged PR #21](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/21).
- **Checkpoint:** TASK-0014 and TASK-0014A's read-only descriptive handoff are accepted. TASK-0014B implementation and owner visual review are accepted; representative DON/QAPI comprehension validation remains open. TASK-0020's direction gate is approved; thresholds/history, sufficient independent comparable history after definition/lifecycle/risk-adjustment boundaries, chronological evaluation, and separate TASK-0021 authorization remain open.

### Phase 5 — Dashboard

- [x] TASK-0015: Executive Overview — owner-accepted. Implementation, live Codespaces database load, Streamlit launch, unchanged database hash, 211 tests, Ruff, and diff checks verified. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [x] TASK-0016: Facility Profile — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0016-facility-profile.md).
- [x] TASK-0017: Quality Measures — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0017-quality-measures.md).
- [x] TASK-0018: Survey & Deficiency Summary — owner-accepted 2026-12-12 after live Codespaces review, 252 passing tests, Ruff, diff checks, and unchanged TASK-0014 database hash. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md).
- [x] TASK-0019: Staffing & Benchmark Analytics — owner-accepted 2026-12-12 after TASK-0018 reconciliation, independent crosswalk review, current CI (281 tests and Ruff), and live Codespaces review. The accepted TASK-0014 DuckDB hash was unchanged before/after Streamlit launch. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0019-staffing-benchmark-analytics-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0019-staffing-benchmark-analytics.md).
- [x] TASK-0014B: Measure Readiness presentation — technical implementation accepted for the owner-directed handoff. Ten synthetic AppTests; implementation commit `5cb3cae85805bdd021ba99e94b071bfcce7b86f6` passed 327 tests and Ruff. The A/B integration-head [run 49156266466](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49156266466) also passed its test and Ruff steps. The page reuses the read-only audit contract and leaves data/policy unchanged. **Owner visual review accepted 2026-12-14:** Codespaces review of the current dashboard presentation is recorded in [owner review evidence](../docs/superpowers/evidence/2026-12-14-owner-codespaces-visual-review.md). A separate representative DON/QAPI comprehension exercise remains unperformed. [Design](../docs/superpowers/specs/2026-12-13-task-0014b-measure-readiness-presentation-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014b-measure-readiness-presentation.md) · [PR #22](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/22).
- **Checkpoint:** TASK-0015 through TASK-0019 are owner-accepted. TASK-0014A's read-only descriptive handoff and TASK-0014B's technical implementation are accepted for this handoff; TASK-0014B's visual review is accepted; representative DON/QAPI comprehension remains open. TASK-0020's 21 source-score directions are approved; numeric thresholds, minimum independent-history requirements, chronological validation, and sufficient independent comparable history remain unresolved. TASK-0021 onward remain forecast-evidence/owner gated. No merge to `main` or deployment is implied.
- **TASK-0032 — Deterministic Descriptive Interpretation:** implementation and CI verification passed; latest branch-head run [49204670794](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49204670794) passed 367 tests and Ruff. The owner accepted the Codespaces visual review and supplied a post-review database SHA-256 matching the accepted baseline; see [owner review evidence](../docs/superpowers/evidence/2026-12-14-owner-codespaces-visual-review.md). `uv lock --check`, `git diff --check`, and representative DON/QAPI comprehension remain open. Draft [PR #23](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/23) still targets the TASK-0014B branch; PR #22/#23 remain open and unmerged. [Technical evidence](../docs/superpowers/evidence/2026-12-13-task-0032-descriptive-interpretation.md) · [Design](../docs/superpowers/specs/2026-12-13-task-0032-descriptive-interpretation-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0032-descriptive-interpretation.md) · [Branch](https://github.com/ZeroMorphine/snf-quality-intelligence/tree/phase-0/task-0032-descriptive-interpretation).

### Phase 6 — Predictive decision support

- [x] TASK-0020: Measure-specific deterioration definitions and eligibility — technical implementation and owner source-score direction decision complete. The canonical 21-measure policy remains fail-closed: 17 descriptive-only, four suppressed, zero forecast-eligible; all 21 directions approved, thresholds/history minima null / `owner_review_required`, chronological validation not started. The owner decision is recorded in [direction approval evidence](../docs/superpowers/evidence/2026-12-13-task-0020-owner-direction-approval.md). PR #20 merged into the TASK-0019 feature-branch base (not `main`) by `9e1f8f43f2e5e59f6aae6ebc814320eb36f41d19`.
- TASK-0021: Implement simple baseline forecasts only for measures passing approved gates.
- TASK-0022: Test candidate models only where sufficient independent and comparable history exists.
- TASK-0023: Evaluate calibration and feature explanations.
- TASK-0024: Implement measure-specific status and suppression logic.
- **Checkpoint:** TASK-0007's bounded three-vintage assessment was owner-accepted 2026-12-13, and TASK-0020 source-score directions are approved. TASK-0021 remains gated on approved evidence-supported thresholds, approved minimum independent-history requirements, sufficient comparable history after specification/lifecycle/risk-adjustment boundaries, completed measure-specific chronological evaluation, and separate authorization.

### Phase 7 — Portfolio release

- TASK-0025: Reproducibility and regression tests.
- TASK-0026: Methodology, model cards, evaluation, and limitations documentation.
- TASK-0027: Portfolio presentation and tagged release after owner approval.

### Phase 8 — Grounded Intelligence and Leadership Synthesis

This is a separate optional workstream, not part of the predictive modeling path.

- TASK-0028: Validated synthesis payload containing verified, non-suppressed DuckDB summaries, citations, comparability and missingness context. Codespaces verification on 2026-12-14: 368 tests passed, `uv lock --check` passed, Ruff passed, `git diff --check` completed without a reported error, and the accepted DB hash matched `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. The earlier unrelated dashboard AppTest timeout did not reproduce. Representative DON/QAPI comprehension remains deferred. See [evidence](../docs/superpowers/evidence/2026-12-14-task-0028-validated-synthesis-payload.md).
- TASK-0029: Replaced paid-provider wording generation with a local deterministic Markdown renderer on `phase-0/task-0029-local-deterministic-briefing`. The renderer creates one section per included measure in payload order, records all observation and available-comparison references, binds the draft to the TASK-0028 SHA-256, and runs TASK-0030 publication validation before rendering payload facts and lineage. It preserves each row's filename/vintage/row number and renders shared/root limitations once and retains genuinely measure-specific limitations beneath their respective sections. CI run [49388224135](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49388224135) passed `uv lock --check`, **448 tests**, and Ruff after OpenAI SDK removal, lock pruning, and briefing-renderer review fixes. Historical OpenAI request design, minimized projection, Structured Outputs rationale, retention limitations, and 429 insufficient-quota outcome are preserved in [provider research archive](../docs/superpowers/research/2026-12-14-task-0029-openai-provider-reference-archive.md). See [local implementation evidence](../docs/superpowers/evidence/2026-12-14-task-0029-local-deterministic-briefing.md). Codespaces local smoke test and human review remain pending.
- TASK-0030: Implemented on `phase-0/task-0030-briefing-publication-gate`; final branch CI passed 432 tests and Ruff. Local Codespaces `uv lock --check`, `git diff --check`, and clean-state verification remain. See [evidence](../docs/superpowers/evidence/2026-12-14-task-0030-briefing-publication-gate.md).
- TASK-0031: Record source and payload hashes, model/provider and prompt versions, evaluation results, human approval, and final briefing hash.
- **Execution order:** TASK-0030 is the deterministic publication-safety prerequisite for TASK-0029. The active briefing implementation is local-only; the former provider research is archived and inactive. No external transmission, automatic distribution, or operational action is authorized; deterministic analytics remain authoritative.

## Key risks
See [risk_register.md](../docs/risk_register.md). Highest risks are source/schema drift, temporal comparability, definition changes, insufficient history, temporal leakage, and overstating model maturity.

## Open decisions
- Confirm whether repository visibility should remain public (currently public).
- Owner-approved P0 acquisition only; no P1/P2 source expansion without separate approval.
- TASK-0007 bounded three-vintage historical-feasibility findings were owner-accepted 2026-12-13; see [acceptance evidence](../docs/superpowers/evidence/2026-12-13-task-0007-owner-acceptance.md). TASK-0020 source-score directions are approved; evidence-supported thresholds, minimum independent-history requirements, sufficient comparable history, and completed chronological evaluation remain prerequisites for TASK-0021.
- Numeric meaningful-change thresholds and minimum independent-history requirements remain unresolved per measure; no prediction threshold or model promotion is pre-approved.
- Phase 8 is an approved roadmap direction. TASK-0029 now runs locally without an external provider or paid API. The historical OpenAI provider evaluation is retained for reference only.
