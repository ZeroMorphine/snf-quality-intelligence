# TASK-0020 — Measure-Specific Deterioration and Eligibility Plan

> Implement in small slices. Use test-first development and the repository's existing pytest/Ruff commands. No subagent runtime is assumed; review changes directly.

**Goal:** Establish evidence-linked deterioration direction, unresolved meaningful-change thresholds, and conservative forecasting eligibility for all 21 existing MDS/claims measures.

**Design:** [TASK-0020 design](../specs/2026-12-12-task-0020-measure-eligibility-design.md)

**Branch:** `phase-0/task-0020-measure-eligibility`  
**Base:** TASK-0019 accepted head `b66d8e57da960230bf50c986c151101fe395fdff`  
**Execution status:** Technical implementation and CI verification complete; owner review/acceptance remains separate.

## Constraints

- Use only existing project crosswalks, CMS measure documentation already reviewed, and TASK-0007/TASK-0014 evidence.
- Do not read or modify external CMS archives or DuckDB artifacts in this task.
- Do not add dependencies; use the standard library and existing pytest.
- Do not define an unsupported numeric threshold or minimum distinct-period count.
- Do not train a model, forecast, change accepted data stores, or make operational recommendations.
- Preserve MDS/claims separation and specification/lifecycle boundaries.
- Keep `main`, PR #12, and all other feature branches unchanged.

## Task 1 — Machine-readable policy

**Files**
- Create `config/measure_deterioration_policy.json`
- Create `tests/unit/test_measure_eligibility.py`

- [x] Include exactly the 17 MDS and four claims codes currently present in `config/benchmark_crosswalk.json`.
- [x] Record the adverse direction and evidence rationale independently for every measure.
- [x] Record threshold value as null, threshold status as `owner_review_required`, and the correct unit.
- [x] Record history minimum as unresolved; do not substitute publication-vintage count for distinct reporting-period count.
- [x] Assign `descriptive_only` or `suppressed` with stable reason codes based on current evidence and lifecycle.

## Task 2 — Minimal pure-Python rules

**Files**
- Create `src/snf_quality_intelligence/measure_eligibility.py`
- Modify `tests/unit/test_measure_eligibility.py`

- [x] Validate schema version, target CCN, exact measure identity, unique source-family/code/resident keys, direction vocabulary, units, threshold state, and reason codes.
- [x] Implement Decimal-based adverse-direction change; reject invalid values and unresolved directions.
- [x] Implement fail-closed eligibility evaluation so unresolved threshold/history/chronological-validation gates prevent `eligible`.
- [x] Keep lifecycle suppression explicit and stable.

## Task 3 — Independent review and verification

- [x] Verify all 21 policy entries against the full source crosswalk and official CMS measure descriptions.
- [x] Confirm no vaccine direction is inverted and no claims family is mixed with MDS.
- [x] Confirm 409/472 retirement and 410/481 hybrid lifecycle gates are represented accurately.
- [x] Run full `uv run pytest` (the focused eligibility test module is included in the full suite) and `uv run ruff check .`; GitHub Actions run 49073243507 passed with 308 tests.
- [x] Review the feature-branch compare for the intended file set and scan changed text files for trailing whitespace; local `git diff --check` was unavailable in the connector-only worktree.

## Task 4 — Evidence and governance

**Files**
- Create `docs/superpowers/evidence/2026-12-12-task-0020-measure-eligibility.md`
- Update `README.md`, `AGENTS.md`, `tasks/plan.md`, and `tasks/todo.md` narrowly.

- [x] Record exact policy mapping, unresolved thresholds, eligibility results, and source references in [TASK-0020 evidence](../evidence/2026-12-12-task-0020-measure-eligibility.md).
- [x] Clearly state that the accepted TASK-0014 database was not re-read or modified by this task.
- [x] Synchronize explicit TASK-0007 bounded owner acceptance dated 2026-12-13; do not infer any TASK-0020 policy approval.
- [x] Keep TASK-0021 gated on owner review, policy approval, and sufficient evidence.
- [x] Record exact test, lint, and CI outcomes; no claims without logs.

## Acceptance gate

TASK-0020 is technically complete only when the 21-policy contract is validated, no unresolved gate can produce `eligible`, evidence and roadmap records are aligned, and CI passes. Owner acceptance remains separate from technical completion.


## Final verification record

- Final code/policy verification head: `dd08aad36e768a713aeb6d772d986b230442ce22`.
- GitHub Actions run [49073243507](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49073243507): `uv sync --dev` passed; `uv run pytest`: **308 passed**; `uv run ruff check .`: **All checks passed**.
- Consolidated branch-head verification after the two-commit history cleanup and README review-PR link: [run 49073741398](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49073741398), head `ed277eeb4ab4844c1fa8fca1ac17de65d056411e`, **308 passed** and Ruff passed.
- The current branch has subsequent documentation-only commits for the statistical-method guidance and TASK-0020 evidence report. No Python, test, config, dependency, or data files changed after the verified code/policy head.
- No dedicated focused-only test invocation was performed; the full CI suite collected and executed `tests/unit/test_measure_eligibility.py`.
- Local `git diff --check` was not available in this connector-only execution. Changed file contents were inspected; this limitation is recorded rather than implying that command ran.
- The owner approved the exact source-score adverse-direction mapping for all 21 measures on 2026-12-13. Numeric meaningful-change thresholds and minimum independent-period requirements remain null / `owner_review_required`, and chronological validation remains `not_started`; no measure is forecast-eligible. TASK-0007's bounded historical-feasibility review was separately owner-accepted within its stated scope and did not itself approve TASK-0020 policy. This remaining policy work does not authorize TASK-0021 model fitting or merge to `main`. See the [owner policy review matrix](../reviews/2026-12-13-task-0020-owner-policy-review-matrix.md) and [owner direction approval evidence](../evidence/2026-12-13-task-0020-owner-direction-approval.md).
