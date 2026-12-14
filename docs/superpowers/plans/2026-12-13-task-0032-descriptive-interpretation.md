# TASK-0032 — Deterministic Descriptive Interpretation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a deterministic, measure-specific interpretation panel to the existing Quality Measures page without creating a threshold, prediction, or unsupported clinical conclusion.

**Architecture:** A pure Python function consumes the page's existing canonical observations and the exact TASK-0020 measure policy. The Streamlit page renders the returned interpretation for its current filter selection; policy, decimal-direction, and risk-adjustment rules are reused rather than reimplemented.

**Tech Stack:** Python 3.12+, stdlib `Decimal` and `datetime`, existing Streamlit and DuckDB read-only data access, pytest/AppTest, Ruff, uv. No new dependency.

**Spec:** `docs/superpowers/specs/2026-12-13-task-0032-descriptive-interpretation-design.md`

## Global Constraints

- Public facility-level data only; target CCN `525554`.
- Use the explicitly configured accepted TASK-0014 DuckDB via `SNF_QUALITY_DATABASE`, read-only.
- Reuse `load_measure_explorer()`, `load_measure_deterioration_policy()`, and `orient_deterioration_change()`.
- Require an exact policy match and `direction_status = "approved"` before directional wording.
- Quarterly comparisons require adjacent calendar quarters in the same specification and risk-adjustment segments.
- Annual comparisons require consecutive, non-overlapping source date ranges and one specification segment.
- Four-quarter windows and claims periods are context-only; do not calculate their sequential deltas.
- Missing, blank, conflicting, duplicate-ambiguous, footnoted, invalid, non-finite, or boundary-crossing values must not yield a comparison.
- Do not skip a latest invalid period to present an older pair.
- Display differences in the configured difference unit and preserve decimal precision; do not apply a numeric threshold.
- Do not add dependencies, SQL/data abstractions, database writes, external transmission, LLM calls, models, forecasts, alerts, or aggregate scores.
- Keep TASK-0014B's separate end-user acceptance gate open until its stated user checks are completed.

## Review Focus

- A latest period exists but is unresolved, blank, conflicting, footnoted, or invalid: withhold the pair rather than silently showing an older comparison.
- The latest pair is separated by a missing calendar quarter or a source-date gap: report non-comparability; do not bridge it.
- A pair straddles a specification or risk-adjustment effective date: report the boundary and withhold the pair.
- Two rows map to the same latest/prior period: fail closed rather than selecting one arbitrarily.
- Policy is missing, mismatched, suppressed, or has an unapproved/invalid direction: do not produce adverse-direction wording.

---

### Task 1: Pure measure-interpretation function

**Files:**
- Create: `src/snf_quality_intelligence/measure_interpretation.py`
- Create: `tests/unit/test_measure_interpretation.py`
- Modify: `src/snf_quality_intelligence/measure_coverage_audit.py` only to expose the existing risk-adjustment segmentation helper as `risk_adjustment_segment()` if needed for reuse.
- Test: `tests/unit/test_measure_coverage_audit.py`

**Interfaces:**
- Consumes: canonical observation mappings from `load_measure_explorer()`; one policy mapping selected by exact `(source_family, measure_code, resident_type)`; `orient_deterioration_change(previous, current, direction)`.
- Produces: `build_descriptive_interpretation(observations, policy, *, observation_grain) -> dict[str, Any]`.
- Result fields: `status`, `message`, `limitation`, `previous_period`, `current_period`, `previous_score`, `current_score`, `source_change`, `change_unit`, `direction_basis`, and `latest_observation_state`. Pair/value fields are null when comparison is withheld; latest source-observation state is carried separately so the user can understand why the pair is withheld.

- [x] **Step 1: Write all focused failing tests before implementation.** Cover higher-is-worse, lower-is-worse, no numeric change, exact decimal precision, exact policy-key match, missing/unapproved direction, suppressed policy, invalid/non-finite/boolean scores, consecutive quarters, a missing quarter, invalid latest period with no backward fallback, duplicate period keys, missing/blank specification segments, specification and risk-adjustment boundaries, malformed quarterly date ranges even without a scheduled risk update, footnotes, consecutive annual periods, annual gaps/overlaps, and claims/rolling-window context-only behavior.
- [x] **Step 2: Run the focused tests and confirm RED.**

Observed: GitHub Actions [run 49197644656](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49197644656) failed during collection because the test-first commit preceded the implementation module. Later RED runs included [run 49201806040](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49201806040), which failed the five new fail-closed regression cases for missing specification metadata and invalid quarterly dates.

- [x] **Step 3: Implement the minimum pure logic.** Expose the existing `_risk_adjustment_segment()` as `risk_adjustment_segment()` without changing its behavior, then add `build_descriptive_interpretation()` in `measure_interpretation.py`. Reuse `orient_deterioration_change()`, the existing risk-adjustment schedule, and `Decimal`. Do not read files, access DuckDB, or call Streamlit from this module.
- [x] **Step 4: Run focused unit tests and confirm GREEN.**

Run: `PYTHONPATH=src uv run pytest tests/unit/test_measure_interpretation.py tests/unit/test_measure_coverage_audit.py -q`  
Observed: the final implementation passed the full GitHub Actions suite on [run 49201900447](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49201900447): 367 tests, including the new missing-segment and quarterly-date regressions; Ruff also passed.

### Task 2: Integrate the interpretation into Quality Measures

**Files:**
- Modify: `pages/2_Quality_Measures.py`
- Test: `tests/unit/test_quality_measures_app.py`

**Interfaces:**
- Consumes: `data["observations"]`, current `resident_rows` and selected `grain`, policy records from `load_measure_deterioration_policy()`, and `build_descriptive_interpretation()`.
- Produces: one filter-synchronized **Descriptive interpretation** section before the chart; no new navigation page or data query.

- [x] **Step 1: Add AppTest assertions** for the valid comparison panel, period/value/unit presentation, direction rationale, context-only grains, suppressed status, and descriptive-only limitation. Confirm no meaningful-deterioration, severity, traffic-light, alert, or forecast language is introduced.
- [x] **Step 2: Run the focused AppTest and confirm RED.**

Observed: GitHub Actions [run 49198200783](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49198200783) reported the newly added AppTest cases failing before the page integration was committed.

- [x] **Step 3: Load the validated canonical policy once** and select its exact family/code/resident-type record; fail closed on missing or mismatched policy.
- [x] **Step 4: Call the pure function for the selected grain** and render its message, previous/current periods and values, raw difference/unit, direction basis, and limitation. Keep the existing chart, filters, lineage, and table behavior unchanged.
- [x] **Step 5: Run the focused AppTest and confirm GREEN.**

Run: `PYTHONPATH=src uv run pytest tests/unit/test_quality_measures_app.py -q`  
Observed: the integrated page and AppTests passed in the final full-suite [run 49201900447](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49201900447): 367 tests and Ruff.

### Task 3: Full verification and owner-facing evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-13-task-0032-descriptive-interpretation.md` (technical implementation and CI evidence; amend only after live/user validation).
- Modify: `tasks/plan.md`, `tasks/todo.md`, and `README.md` only when implementation/evidence status changes.

- [x] **Step 1a: Run the full test suite and Ruff in GitHub Actions.**

Observed: [run 49201900447](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49201900447) ran on Python 3.12.16; **367 tests passed in 12.24 seconds** and Ruff reported **All checks passed**.

- [ ] **Step 1b: Complete the remaining repository checks.**

`uv lock --check` and `git diff --check` were not run in this session because no repository terminal was available. Do not mark these checks complete.

- [x] **Step 2: Run the Codespaces preview** against the explicitly accepted TASK-0014 DuckDB path; the owner launch and visual acceptance are recorded in [review evidence](../evidence/2026-12-14-owner-codespaces-visual-review.md).
- [x] **Step 3: Inspect the page**; the owner reported that visual inspection showed good results and explicitly accepted the visual review. This records visual acceptance only, not an independent representative DON/QAPI comprehension exercise.
- [x] **Step 4: Recheck the database SHA-256** after the Streamlit session. The supplied post-review hash matched the established accepted baseline and the shell equality assertion returned PASS. See [review evidence](../evidence/2026-12-14-owner-codespaces-visual-review.md).
- [ ] **Step 5: Complete a representative DON/QAPI comprehension check** covering what changed, why the direction wording appears, why comparison may be withheld, and what the page cannot conclude.
- [x] **Step 6a: Record technical implementation and CI evidence.** This record is limited to observed commits, Actions output, and explicit exclusions; it does not claim live data or user acceptance.

- [x] **Step 6b: Record the owner visual review and accepted-database hash result** in [owner review evidence](../evidence/2026-12-14-owner-codespaces-visual-review.md). This does not close the separate representative DON/QAPI comprehension item.

## Integration boundary

This plan is based on the TASK-0014B branch head `c2b1a95e66c8532b544b885d1553253948aff13d`. PR #22 remains open/draft/unmerged and its visual/DON-QAPI usability gate remains open. Draft [PR #23](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/23) proposes TASK-0032 against the TASK-0014B branch; do not merge it until the PR #22 integration dependency and owner-facing usability gates are resolved. Keep TASK-0032 on its dedicated branch; do not retarget or expand PR #22. No merge to `main`, release, deployment, new data acquisition, data transmission, or TASK-0021/model-fitting work is authorized by this plan.
