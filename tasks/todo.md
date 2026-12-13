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
- [x] Owner accepted TASK-0007's bounded three-vintage feasibility/comparability assessment on 2026-12-13; approval is limited to that assessment and its stated limitations. TASK-0020 policy approvals and forecasting gates remain open. See [owner-acceptance evidence](../docs/superpowers/evidence/2026-12-13-task-0007-owner-acceptance.md).

## Phase 3 — Data foundation
- [x] TASK-0008: Immutable acquisition and manifests for four owner-approved P0 sources.
- [x] TASK-0009: Offline schema and data-quality validation; Codespaces verification, lint, full tests, zero-error snapshot validation, and raw-file hash immutability evidence accepted.
- [x] TASK-0010: Silver implementation, retained-snapshot verification, and owner acceptance complete; 22 focused tests, 65 full-suite tests, Ruff, and diff check passed. See [acceptance record](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: Owner-authorized DuckDB analytical store; committed on its dedicated remote feature branch. Local owner acceptance/evidence integration status must be reconciled before task close. See [implementation plan](../docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md).

## Phase 4 — Descriptive analytics
- [x] TASK-0012: Facility-profile verification owner-accepted 2026-12-12; evidence commit `8b53339` is local and must be pushed/integrated before remote checklist closure.
- [x] TASK-0013: Owner-accepted 2026-12-12. Live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, benchmark-enriched DuckDB copy, and evidence verification complete (20 context-only, one suppressed, zero comparable). [Evidence](../docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0013-state-us-benchmarks.md).
- [x] TASK-0014: Owner-accepted 2026-12-12 on `phase-0/task-0014-trend-engine-design`; live three-vintage CMS validation and corrected external DuckDB derivative verified. 243 source versions, 151 resolved observations, 6 footnote-28 annual versions, 24 preserved quarter-footnote cells, and all 8 base tables unchanged. Focused tests 62 passed, full suite 200 passed, Ruff and diff check passed. Acceptance closes TASK-0014 only; downstream tasks and merging remain separately gated. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0014-measure-trend-engine.md).
- [ ] TASK-0014A: Read-only per-measure coverage audit — implementation, read-only live audit, per-measure review, and Python 3.12.16 full-suite verification completed on `phase-0/task-0014a-measure-coverage-audit`; awaiting handoff acceptance. The audit reconciles 151 canonical observations and 243 publication/source-occurrence versions across all 21 measures; these counts span multiple grains and are not a per-measure independent sample size. Fifteen MDS measures have six quarterly score points; ten have one six-quarter continuous descriptive segment, while five have specification/lifecycle segmentation. Four policies remain suppressed; all 21 retain existing TASK-0020 gates; zero are forecast-eligible. The accepted database SHA-256 remained unchanged. Latest A head 0974ebe02b3d86f734432341de542fa4cef1ceac passed [run 49151919958](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49151919958): 317 tests and Ruff on Python 3.12.16. [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014a-codespaces-coverage-audit.md) · [Design](../docs/superpowers/specs/2026-12-13-task-0014a-measure-coverage-audit-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014a-measure-coverage-audit.md).

## Phase 5 — Dashboard

- [x] TASK-0015: Executive Overview — owner-accepted 2026-12-12. Codespaces live-data load and Streamlit launch verified; selected database hash unchanged; lockfile committed; 211 local/CI tests, Ruff, and diff checks passed. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [x] TASK-0016: Facility Profile — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0016-facility-profile.md).
- [x] TASK-0017: Quality Measures — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0017-quality-measures.md).
- [x] TASK-0018: Survey & Deficiency Summary — owner-accepted 2026-12-12 after live page and lineage review, 252 passing tests, Ruff, diff checks, and unchanged TASK-0014 database hash. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md).
- [x] TASK-0019: Staffing & Benchmark Analytics — owner-accepted 2026-12-12 after TASK-0018 reconciliation, independent crosswalk review, 281 passing CI tests, Ruff, live Codespaces review, and unchanged TASK-0014 DuckDB hash before/after Streamlit launch. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0019-staffing-benchmark-analytics-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0019-staffing-benchmark-analytics.md). PR #12 remains open and unmerged.

## Phase 6 — Predictive decision support
- [x] TASK-0020: Measure-specific deterioration definitions and eligibility — **technical implementation complete; owner policy review pending** on `phase-0/task-0020-measure-eligibility`. 21 policies (17 descriptive-only, four suppressed), zero forecast-eligible; all directions remain proposed, thresholds and minimum independent-period counts remain unresolved, chronological validation has not started. CI runs 49073243507 and 49073741398 passed 308 tests and Ruff. [Design](../docs/superpowers/specs/2026-12-12-task-0020-measure-eligibility-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0020-measure-eligibility.md) · [Policy](../config/measure_deterioration_policy.json) · [Evidence](../docs/superpowers/evidence/2026-12-12-task-0020-measure-eligibility.md) · [Owner review matrix](../docs/superpowers/reviews/2026-12-13-task-0020-owner-policy-review-matrix.md).
- [ ] TASK-0021: Baseline forecasts — TASK-0007's bounded review is accepted; implementation remains gated on explicit TASK-0020 direction/threshold/history approvals, sufficient independent comparable history after all definition/lifecycle/risk-adjustment boundaries, and approved measure-specific chronological validation design. Requires separate authorization.
- [ ] TASK-0022: Candidate models and chronological validation.
- [ ] TASK-0023: Calibration and explanations.
- [ ] TASK-0024: Measure-level decision support and suppression.

## Phase 7 — Portfolio release
- [ ] TASK-0025: Reproducibility and regression tests.
- [ ] TASK-0026: Methodology, model cards, evaluation, limitations.
- [ ] TASK-0027: Portfolio presentation and owner-approved release.


## Phase 8 — Grounded Intelligence and Leadership Synthesis

- [ ] TASK-0028: Define validated synthesis payload from verified, non-suppressed DuckDB summaries, source lineage, comparability, missingness, and limitations.
- [ ] TASK-0029: Generate one-page QAPI / clinical leadership briefing; LLM drafts language only, with no invented findings, clinical prescriptions, or compliance determinations.
- [ ] TASK-0030: Add deterministic pytest publication gate for suppressed-measure leakage, non-comparable deltas, unsupported values/citations, causal/compliance claims, and missingness errors.
- [ ] TASK-0031: Audit source/payload hashes, provider/model and prompt versions, evaluation results, human approval, and final briefing hash.

Phase 8 is an approved roadmap direction separate from predictive modeling. It does not authorize external LLM integration, data transmission, automated distribution, or operational actions.
