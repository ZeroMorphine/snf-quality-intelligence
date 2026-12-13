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
- [ ] Owner reviews TASK-0007 bounded three-vintage feasibility findings before TASK-0021; [owner review brief](../docs/superpowers/plans/2026-12-13-task-0007-owner-review-and-task-0020-policy-gates.md). TASK-0020 policy implementation is technically complete but separate owner decisions on direction, thresholds, and minimum independent periods remain pending.

## Phase 3 — Data foundation
- [x] TASK-0008: Immutable acquisition and manifests for four owner-approved P0 sources.
- [x] TASK-0009: Offline schema and data-quality validation; Codespaces verification, lint, full tests, zero-error snapshot validation, and raw-file hash immutability evidence accepted.
- [x] TASK-0010: Silver implementation, retained-snapshot verification, and owner acceptance complete; 22 focused tests, 65 full-suite tests, Ruff, and diff check passed. See [acceptance record](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: Owner-authorized DuckDB analytical store; committed on its dedicated remote feature branch. Local owner acceptance/evidence integration status must be reconciled before task close. See [implementation plan](../docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md).

## Phase 4 — Descriptive analytics
- [x] TASK-0012: Facility-profile verification owner-accepted 2026-12-12; evidence commit `8b53339` is local and must be pushed/integrated before remote checklist closure.
- [x] TASK-0013: Owner-accepted 2026-12-12. Live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, benchmark-enriched DuckDB copy, and evidence verification complete (20 context-only, one suppressed, zero comparable). [Evidence](../docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0013-state-us-benchmarks.md).
- [x] TASK-0014: Owner-accepted 2026-12-12 on `phase-0/task-0014-trend-engine-design`; live three-vintage CMS validation and corrected external DuckDB derivative verified. 243 source versions, 151 resolved observations, 6 footnote-28 annual versions, 24 preserved quarter-footnote cells, and all 8 base tables unchanged. Focused tests 62 passed, full suite 200 passed, Ruff and diff check passed. Acceptance closes TASK-0014 only; downstream tasks and merging remain separately gated. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0014-measure-trend-engine.md).
- [ ] TASK-0014A: Read-only per-measure coverage audit — implementation, read-only live audit, per-measure review, and Python 3.12.16 full-suite verification completed on `phase-0/task-0014a-measure-coverage-audit`; awaiting owner review. The 21 policy measures reconcile to 151 resolved/present canonical observations (243 source-occurrence versions): 90 MDS quarter points, 45 rolling windows, four annual observations, and 12 overlapping claims periods. Fifteen measures have quarterly points; ten have one six-quarter segment and five (401, 451, 479, 480, 481) have two specification-consistent segments. Four policies remain suppressed; all 21 retain existing TASK-0020 gates; zero are forecast-eligible. Accepted database SHA-256 remained unchanged. Python 3.12.16 full suite: 316 passed; one standalone dashboard AppTest timed out, but passed in the full suite. CI run [49141294948](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49141294948) passed 316 tests and Ruff. No timeout relaxation or code workaround was made. [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014a-codespaces-coverage-audit.md) · [Design](../docs/superpowers/specs/2026-12-13-task-0014a-measure-coverage-audit-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014a-measure-coverage-audit.md).

## Phase 5 — Dashboard

- [x] TASK-0015: Executive Overview — owner-accepted 2026-12-12. Codespaces live-data load and Streamlit launch verified; selected database hash unchanged; lockfile committed; 211 local/CI tests, Ruff, and diff checks passed. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [x] TASK-0016: Facility Profile — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0016-facility-profile.md).
- [x] TASK-0017: Quality Measures — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0017-quality-measures.md).
- [x] TASK-0018: Survey & Deficiency Summary — owner-accepted 2026-12-12 after live page and lineage review, 252 passing tests, Ruff, diff checks, and unchanged TASK-0014 database hash. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md).
- [x] TASK-0019: Staffing & Benchmark Analytics — owner-accepted 2026-12-12 after TASK-0018 reconciliation, independent crosswalk review, 281 passing CI tests, Ruff, live Codespaces review, and unchanged TASK-0014 DuckDB hash before/after Streamlit launch. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0019-staffing-benchmark-analytics-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0019-staffing-benchmark-analytics.md). PR #12 remains open and unmerged.
- [ ] TASK-0014B: Measure Readiness presentation — implementation, GitHub CI, Codespaces startup, automated checks, owner-confirmed visual review, and post-launch database integrity check complete on `phase-0/task-0014b-measure-readiness-presentation`; owner acceptance remains pending. Adds a fifth Streamlit page using the existing read-only TASK-0014A audit; displays all 21 measures, distinct reporting grains, unchanged TASK-0020 gates, unmapped keys, and specification/lifecycle timeline. The accepted TASK-0014 DuckDB pre/post UI-review SHA-256 matched exactly: `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. Codespaces Python 3.12 suite: 324 passed in 13.41 seconds; Ruff, `uv lock --check`, and `git diff --check` passed. Final branch-head CI run [#632](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49144598267): 324 passed in 9.14 seconds; Ruff passed. User emphasized a product-wide usability standard for DON, Administrator, and QAPI/clinical quality users: explain technical terms, counts, reporting grains, comparability, status meaning, limitations, and practical interpretation in plain language without implying clinical, causal, compliance, or unsupported forecast conclusions. No CMS acquisition, source/database change, external data transfer, forecast, or policy change. [Design](../docs/superpowers/specs/2026-12-13-task-0014b-measure-readiness-presentation-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Draft PR #22](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/22), stacked on PR #21.

## Phase 6 — Predictive decision support
- [x] TASK-0020: Measure-specific deterioration definitions and eligibility — **technical implementation complete; owner policy review pending** on `phase-0/task-0020-measure-eligibility`. 21 policies (17 descriptive-only, four suppressed), zero forecast-eligible; thresholds and minimum independent-period counts remain unresolved. CI runs 49073243507 (code/policy head) and 49073741398 (consolidated branch head): 308 tests passed, Ruff passed. [Design](../docs/superpowers/specs/2026-12-12-task-0020-measure-eligibility-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0020-measure-eligibility.md) · [Policy](../config/measure_deterioration_policy.json) · [Evidence](../docs/superpowers/evidence/2026-12-12-task-0020-measure-eligibility.md).
- [ ] TASK-0021: Baseline forecasts — gated on TASK-0007 owner review, approved direction/threshold/history policy, comparable independent history, and chronological validation design.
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
