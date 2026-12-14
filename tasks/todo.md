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
- [x] Owner reviewed and accepted TASK-0007 on 2026-12-13 for the bounded three-vintage feasibility/comparability assessment only; limitations remain in force. See [owner-acceptance evidence](../docs/superpowers/evidence/2026-12-13-task-0007-owner-acceptance.md) and [review brief](../docs/superpowers/plans/2026-12-13-task-0007-owner-review-and-task-0020-policy-gates.md). TASK-0020 policy implementation is technically complete, but separate owner decisions on direction, thresholds, and minimum independent periods remain pending.

## Phase 3 — Data foundation
- [x] TASK-0008: Immutable acquisition and manifests for four owner-approved P0 sources.
- [x] TASK-0009: Offline schema and data-quality validation; Codespaces verification, lint, full tests, zero-error snapshot validation, and raw-file hash immutability evidence accepted.
- [x] TASK-0010: Silver implementation, retained-snapshot verification, and owner acceptance complete; 22 focused tests, 65 full-suite tests, Ruff, and diff check passed. See [acceptance record](../docs/superpowers/plans/2026-12-11-task-0010-silver-layer-contract.md).
- [ ] TASK-0011: Owner-authorized DuckDB analytical store; committed on its dedicated remote feature branch. Local owner acceptance/evidence integration status must be reconciled before task close. See [implementation plan](../docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md).

## Phase 4 — Descriptive analytics
- [x] TASK-0012: Facility-profile verification owner-accepted 2026-12-12; evidence commit `8b53339` is local and must be pushed/integrated before remote checklist closure.
- [x] TASK-0013: Owner-accepted 2026-12-12. Live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, benchmark-enriched DuckDB copy, and evidence verification complete (20 context-only, one suppressed, zero comparable). [Evidence](../docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0013-state-us-benchmarks.md).
- [x] TASK-0014: Owner-accepted 2026-12-12 on `phase-0/task-0014-trend-engine-design`; live three-vintage CMS validation and corrected external DuckDB derivative verified. 243 source versions, 151 resolved observations, 6 footnote-28 annual versions, 24 preserved quarter-footnote cells, and all 8 base tables unchanged. Focused tests 62 passed, full suite 200 passed, Ruff and diff check passed. Acceptance closes TASK-0014 only; downstream tasks and merging remain separately gated. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md) · [Approved design](../docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md) · [Implementation plan](../docs/superpowers/plans/2026-12-12-task-0014-measure-trend-engine.md).
- [x] TASK-0014A: Read-only per-measure coverage audit — owner-directed handoff acceptance complete. The audit reconciles 151 canonical observations and 243 source-occurrence versions across different grains; these are not a per-measure independent sample size. Accepted TASK-0014 DuckDB SHA-256 unchanged. A code head [run 49151919958](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49151919958) passed 317 tests and Ruff; final A handoff head `3e8f73ae801fac676c5118851a3708d546f055f6` passed [run 49156126931](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49156126931). PR #21 was merged into the TASK-0020 feature branch by commit `3dd588efb5bcce44e98a416a19dae879fe387b8d`; post-merge [run 49157499757](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49157499757) passed 318 tests and Ruff. Forecast policy/history/validation gates remain unchanged. [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014a-codespaces-coverage-audit.md) · [Design](../docs/superpowers/specs/2026-12-13-task-0014a-measure-coverage-audit-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014a-measure-coverage-audit.md).

## Phase 5 — Dashboard

- [x] TASK-0015: Executive Overview — owner-accepted 2026-12-12. Codespaces live-data load and Streamlit launch verified; selected database hash unchanged; lockfile committed; 211 local/CI tests, Ruff, and diff checks passed. [Live evidence](../docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0015-executive-overview.md).
- [x] TASK-0016: Facility Profile — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0016-facility-profile.md).
- [x] TASK-0017: Quality Measures — owner-accepted 2026-12-12. [Acceptance evidence](../docs/superpowers/evidence/2026-12-12-task-0017-quality-measures.md).
- [x] TASK-0018: Survey & Deficiency Summary — owner-accepted 2026-12-12 after live page and lineage review, 252 passing tests, Ruff, diff checks, and unchanged TASK-0014 database hash. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md).
- [x] TASK-0019: Staffing & Benchmark Analytics — owner-accepted 2026-12-12 after TASK-0018 reconciliation, independent crosswalk review, 281 passing CI tests, Ruff, live Codespaces review, and unchanged TASK-0014 DuckDB hash before/after Streamlit launch. [Evidence](../docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md) · [Design](../docs/superpowers/specs/2026-12-12-task-0019-staffing-benchmark-analytics-design.md) · [Plan](../docs/superpowers/plans/2026-12-12-task-0019-staffing-benchmark-analytics.md). PR #12 remains open and unmerged.
- [x] TASK-0014B: Measure Readiness implementation — technical handoff acceptance complete; ten synthetic AppTests, implementation run 49154263733 passed 327 tests and Ruff, and integration-head run 49156266466 passed test and Ruff steps. The UI reuses the read-only audit, preserves native grains and fail-closed behavior, and makes no policy/data change. **Owner visual review accepted 2026-12-14:** Codespaces review is recorded in [owner review evidence](../docs/superpowers/evidence/2026-12-14-owner-codespaces-visual-review.md). A separate representative DON/QAPI comprehension exercise remains unperformed. [Design](../docs/superpowers/specs/2026-12-13-task-0014b-measure-readiness-presentation-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Evidence](../docs/superpowers/evidence/2026-12-13-task-0014b-measure-readiness-presentation.md) · [PR #22](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/22).
- [ ] TASK-0032: Deterministic Descriptive Interpretation — product implementation is committed on the dedicated branch and technically verified by branch-head GitHub Actions [run 49204670794](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49204670794): **367 tests passed and Ruff passed** on commit `e58a08186b1e24ea5fc6fc2a99f3a48f3ab27c00`. Draft [PR #23](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/23) targets the TASK-0014B branch; do not merge before PR #22's separate integration/usability gate is resolved. **Owner visual review accepted 2026-12-14:** visual inspection was accepted and the post-review accepted-database SHA-256 matched the baseline. `uv lock --check`, `git diff --check`, and representative DON/QAPI comprehension remain open. No forecasting, thresholds, dependencies, data acquisition, or database writes are authorized. [Technical evidence](../docs/superpowers/evidence/2026-12-13-task-0032-descriptive-interpretation.md) · [Design](../docs/superpowers/specs/2026-12-13-task-0032-descriptive-interpretation-design.md) · [Plan](../docs/superpowers/plans/2026-12-13-task-0032-descriptive-interpretation.md).

## Phase 6 — Predictive decision support
- [x] TASK-0020: Measure-specific deterioration definitions and eligibility — technical implementation complete; source-score directions approved on 2026-12-13. 21 policies: 17 descriptive-only, four suppressed, zero forecast-eligible; all 21 directions approved, thresholds/history minima null / owner review required, chronological validation not started. See [owner direction approval evidence](../docs/superpowers/evidence/2026-12-13-task-0020-owner-direction-approval.md) and the [owner policy review matrix](../docs/superpowers/reviews/2026-12-13-task-0020-owner-policy-review-matrix.md). PR #20 merged into the TASK-0019 feature-branch base, not `main`.
- [ ] TASK-0021: Baseline forecasts — no current measure clears all forecast gates. Remains gated on approved evidence-supported numeric thresholds, approved minimum independent-period requirements, sufficient independent comparable history after definition/lifecycle/risk-adjustment boundaries, completed chronological validation, and separate owner authorization.
- [ ] TASK-0022: Candidate models and chronological validation.
- [ ] TASK-0023: Calibration and explanations.
- [ ] TASK-0024: Measure-level decision support and suppression.

## Phase 7 — Portfolio release
- [ ] TASK-0025: Reproducibility and regression tests.
- [ ] TASK-0026: Methodology, model cards, evaluation, limitations.
- [ ] TASK-0027: Portfolio presentation and owner-approved release.


## Phase 8 — Grounded Intelligence and Leadership Synthesis

- [x] TASK-0028: Validated synthesis payload — Codespaces verification on 2026-12-14: 368 tests passed, `uv lock --check` passed, Ruff passed, `git diff --check` completed without a reported error, and accepted DuckDB SHA-256 matched `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. The earlier dashboard AppTest timeout did not reproduce. Representative DON/QAPI comprehension remains explicitly deferred. [Evidence](../docs/superpowers/evidence/2026-12-14-task-0028-validated-synthesis-payload.md).
- [ ] TASK-0029: OpenAI wording-only leadership briefing implementation and CI are green on `phase-0/task-0029-openai-leadership-briefing` (448 passed, Ruff passed; run [49349532941](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49349532941)). Owner approved the minimized validated public facility-level payload transfer. Pending: commit the `uv.lock` update and complete an owner-initiated live API smoke test after adding `OPENAI_API_KEY` as a Codespaces secret. CI uses fake clients; no live request has been made.
- [ ] TASK-0030: Deterministic publication gate implemented on `phase-0/task-0030-briefing-publication-gate`; final branch CI passed 432 tests and Ruff (run [49336139860](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49336139860)). Pending Codespaces `uv lock --check`, `git diff --check`, and clean final-state verification. [Evidence](../docs/superpowers/evidence/2026-12-14-task-0030-briefing-publication-gate.md).
- [ ] TASK-0031: Audit source/payload hashes, provider/model and prompt versions, evaluation results, human approval, and final briefing hash.

Phase 8 is separate from predictive modeling. The owner authorized the limited TASK-0029 OpenAI data-sharing scope; no live API call has been made. No automated distribution or operational action is authorized.
