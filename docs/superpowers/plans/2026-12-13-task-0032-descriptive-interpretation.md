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
- Result fields: `status`, `message`, `limitation`, `previous_period`, `current_period`, `previous_score`, `current_score`, `source_change`, `change_unit`, and `direction_basis`. Pair/value fields are null when comparison is withheld.

- [ ] **Step 1: Write focused failing tests** for higher-is-worse, lower-is-worse, no numeric change, exact decimal difference, exact policy-key match, missing/unapproved direction, suppressed policy, and invalid/non-finite/boolean scores.
- [ ] **Step 2: Run the focused tests and confirm RED.**

Run: `PYTHONPATH=src uv run pytest tests/unit/test_measure_interpretation.py -q`  
Expected: FAIL because the new module/function is not implemented.

- [ ] **Step 3: Add the minimal pure function** in `measure_interpretation.py`. Reuse `orient_deterioration_change()`; use `Decimal` for the raw source delta. Do not read files, access DuckDB, or call Streamlit from this module.
- [ ] **Step 4: Add quarter-pair tests** for immediate adjacency, a missing quarter, a non-displayable latest quarter (no backward fallback), duplicate period keys, specification-segment changes, and footnoted/cross-boundary observations.
- [ ] **Step 5: Reuse the audit's risk-adjustment segmentation semantics.** Expose `_risk_adjustment_segment()` as `risk_adjustment_segment()` without changing its behavior, then use it in both the audit and interpretation path. Add/retain tests proving a quarter that straddles an effective date is not comparable.
- [ ] **Step 6: Add annual/context tests.** Compare only consecutive, non-overlapping annual periods within one specification segment. Verify four-quarter windows and claims reporting periods return context-only messages with no delta.
- [ ] **Step 7: Run focused unit tests and confirm GREEN.**

Run: `PYTHONPATH=src uv run pytest tests/unit/test_measure_interpretation.py tests/unit/test_measure_coverage_audit.py -q`  
Expected: PASS; existing audit risk-segmentation results remain unchanged.

### Task 2: Integrate the interpretation into Quality Measures

**Files:**
- Modify: `pages/2_Quality_Measures.py`
- Test: `tests/unit/test_quality_measures_app.py`

**Interfaces:**
- Consumes: `data["observations"]`, current `resident_rows` and selected `grain`, policy records from `load_measure_deterioration_policy()`, and `build_descriptive_interpretation()`.
- Produces: one filter-synchronized **Descriptive interpretation** section before the chart; no new navigation page or data query.

- [ ] **Step 1: Add AppTest assertions** for the valid comparison panel, period/value/unit presentation, direction rationale, context-only grains, suppressed status, and descriptive-only limitation. Confirm no meaningful-deterioration, severity, traffic-light, alert, or forecast language is introduced.
- [ ] **Step 2: Run the focused AppTest and confirm RED.**

Run: `PYTHONPATH=src uv run pytest tests/unit/test_quality_measures_app.py -q`  
Expected: FAIL because the interpretation panel is not yet rendered.

- [ ] **Step 3: Load the validated canonical policy once** and select its exact family/code/resident-type record; fail closed on missing or mismatched policy.
- [ ] **Step 4: Call the pure function for the selected grain** and render its message, previous/current periods and values, raw difference/unit, direction basis, and limitation. Keep the existing chart, filters, lineage, and table behavior unchanged.
- [ ] **Step 5: Run the focused AppTest and confirm GREEN.**

Run: `PYTHONPATH=src uv run pytest tests/unit/test_quality_measures_app.py -q`  
Expected: PASS; existing Quality Measures interactions remain available.

### Task 3: Full verification and owner-facing evidence

**Files:**
- Modify: `docs/superpowers/evidence/2026-12-13-task-0032-descriptive-interpretation.md` (create after implementation and live review).
- Modify: `tasks/plan.md`, `tasks/todo.md`, and `README.md` only when implementation/evidence status changes.

- [ ] **Step 1: Run full verification.**

Run:
```bash
uv lock --check
PYTHONPATH=src uv run pytest -q
uv run ruff check .
git diff --check
```

Expected: all tests pass, Ruff reports no issues, lockfile is consistent, and the diff check is clean.

- [ ] **Step 2: Run the Codespaces preview** against the explicitly accepted TASK-0014 DuckDB path; record the exact path, run ID, and SHA-256 before launch.
- [ ] **Step 3: Inspect the page** at desktop and narrow widths; verify filter synchronization, period/unit labels, no overlap with charts/tables, neutral presentation, and clear explanation for withheld comparisons.
- [ ] **Step 4: Recheck the database SHA-256** after the Streamlit session; it must be identical to the pre-launch hash.
- [ ] **Step 5: Complete a representative DON/QAPI comprehension check** covering what changed, why the direction wording appears, why comparison may be withheld, and what the page cannot conclude.
- [ ] **Step 6: Write evidence and update task status** only with observed command output, actual database hashes, live-review results, and user acceptance. Do not mark end-user acceptance complete based on AppTests or visual rendering alone.

## Integration boundary

This plan is based on the TASK-0014B branch head `c2b1a95e66c8532b544b885d1553253948aff13d`. PR #22 remains open/draft/unmerged and its visual/DON-QAPI usability gate remains open. Keep TASK-0032 on its dedicated branch; do not retarget or expand PR #22. Resolve the TASK-0014B integration dependency before merging TASK-0032. No merge to `main`, release, deployment, new data acquisition, data transmission, or TASK-0021/model-fitting work is authorized by this plan.
