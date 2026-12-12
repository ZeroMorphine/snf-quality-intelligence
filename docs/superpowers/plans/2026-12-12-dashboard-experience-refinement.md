# Dashboard Experience Refinement — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the existing local-first Streamlit dashboard readable and coherent, and surface the already accepted Wisconsin/U.S. benchmark context without implying unsupported comparisons.

**Architecture:** Retain Streamlit and the accepted TASK-0014 DuckDB artifact. Use native `st.Page`/`st.navigation` for page names and top navigation. Extend the existing read-only dashboard data layer with a strict TASK-0013 benchmark-context loader; page code renders the result but contains no SQL.

**Tech Stack:** Python 3.12+, uv, Streamlit >=1.67,<2 (lock currently resolves 1.68.0), DuckDB read-only, pytest/AppTest, Ruff. No added dependency.

**Spec:** `docs/superpowers/specs/2026-12-12-dashboard-experience-refinement-design.md`

## Global Constraints

- Only public facility-level CMS data for CCN `525554`; no PHI or resident-level data.
- Use explicit `SNF_QUALITY_DATABASE`; never auto-select a database.
- Every DuckDB connection is read-only and closed after use.
- Do not modify the accepted database, source tables, TASK-0013 crosswalk, TASK-0014 trend artifact, or external artifacts.
- For `context_only`, show facility/WI/U.S. source values separately with dates/periods; never calculate or show deltas.
- For `suppressed`, show no numeric value.
- Only `comparable` may display approved facility-minus-benchmark deltas.
- No ranking, risk score, improvement/deterioration label, forecast, causal/compliance conclusion, or automatic action.
- Native Streamlit components only; no CSS, React, custom component, or new dependency.
- Do not broaden into TASK-0018 survey/deficiency or full TASK-0019 staffing analytics.

## Review Focus

- A context-only row contains a delta or missing source value: fail closed and test it.
- A suppressed row contains a numeric value: fail closed and test it.
- Benchmark run metadata counts do not match table rows: reject the dataset and test it.
- Measure filters do not match the benchmark key (family/code/resident): show no mapping rather than another measure's values and test it.
- A page filter changes while a chart selection remains: never render stale detail; existing selection mapping and tests must continue passing.

---

### Task 1: Validated read-only benchmark context

**Files:**
- Modify: `src/snf_quality_intelligence/dashboard_data.py`
- Modify: `tests/unit/test_dashboard_data.py`

**Interface:**
- Add `load_benchmark_context(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]`.
- Return `comparisons`, `status_counts`, and `run_metadata` with raw source values and existing stored rationale.

- [x] Add a complete synthetic `benchmark_comparisons` and `benchmark_run_metadata` fixture.
- [x] Add failing tests for context-only value preservation, null deltas, suppressed-value null enforcement, run metadata reconciliation, unknown status/family, and read-only hash invariance.
- [x] Run focused tests to establish RED.
- [x] Implement the loader using the existing read-only connection/schema validation patterns.
- [x] Run focused tests to establish GREEN and run Ruff on touched files.

### Task 2: Native app navigation and Executive Overview

**Files:**
- Modify: `app.py`
- Modify: `tests/unit/test_dashboard_app.py`

- [x] Add an AppTest asserting the default root route renders Executive Overview with no Streamlit exceptions.
- [x] Use `st.Page` for Executive Overview, Facility Profile, and Quality Measures with explicit titles/icons; use `st.navigation(..., position="top")`.
- [x] Keep the existing overview renderer and all source-derived values; reorganize into facility identity, ratings, coverage, benchmark availability, concise limitations, and a provenance expander.
- [x] Add a visible link from the benchmark availability summary to Quality Measures.
- [x] Run the focused AppTest and Ruff.

### Task 3: Facility Profile hierarchy

**Files:**
- Modify: `pages/1_Facility_Profile.py`
- Modify: `tests/unit/test_dashboard_profile.py`

- [x] Retain all verified provider fields and four independent ratings.
- [x] Shorten repeated introductory copy and make identity, rating, coverage, and source-date sections easy to scan.
- [x] Add AppTest assertions for the updated section labels and exact rating strings.
- [x] Run the focused AppTest and Ruff.

### Task 4: Quality Measures and benchmark context experience

**Files:**
- Modify: `pages/2_Quality_Measures.py`
- Modify: `tests/unit/test_quality_measures_app.py`

- [x] Add AppTest cases for context-only values and caveat, suppressed rows with no values, no mapping, and any comparable delta being displayed only for `comparable`.
- [x] Shorten filter option labels while retaining full selected measure description.
- [x] Improve chart dimensions/labels and reduce the primary observation table to review-critical columns; preserve detailed source lineage separately.
- [x] Add a selected-measure benchmark context section keyed strictly by source family, measure code, and resident type.
- [x] Add neutral evidence-review prompts for excluded/non-resolved rows, footnotes, claims overlaps, and specification boundaries.
- [x] Run focused AppTests and Ruff.

### Task 5: Integrated verification and evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-12-dashboard-experience-refinement.md`

- [ ] Run `uv lock --check` (not rerun in this milestone: no dependency or lockfile changed; the lock check was verified during TASK-0017).
- [x] Run focused dashboard tests and full `uv run pytest -q` — CI run [49028932671](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49028932671): 243 tests passed.
- [x] Run `uv run ruff check .` (CI passed); `git diff --check` was not run in a local Git worktree.
- [x] Inspect GitHub Actions results for the exact feature-branch head.
- [x] Record the code/test evidence, the explicit benchmark disposition behavior, and the remaining live-browser requirements.
- [x] Do not claim keyboard, responsive, or visual browser checks until they have been performed in a live browser.
- [x] Leave the branch unmerged and do not deploy.

---

## Review checklist

- [x] The top navigation has explicit page labels; no "app" nav entry.
- [x] Overview keeps every source fact, caveat, and provenance field.
- [x] Profile keeps ratings independent and source-backed.
- [x] Quality Measure option labels are shortened and the selected measure remains traceable to its full CMS description.
- [ ] Live-browser confirmation of filter widths, table density, keyboard operation, and responsive layouts.
- [x] Context-only values show only the three source values, exact periods/dates, and rationale; no delta.
- [x] Suppressed records expose no numeric values.
- [x] Evidence review is descriptive and human-directed.
- [x] No data file, schema, source contract, prediction, extra dependency, or unrelated task changed.


## Verification record — 2026-12-12

- Implementation branch: `phase-0/dashboard-experience-refinement`.
- Code head verified by CI: `1aff0f7c6f5b7194e699642f06377f516b9e6677`.
- GitHub Actions run [49028932671](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49028932671): **243 tests passed** and **Ruff: All checks passed**.
- The branch does not change `pyproject.toml` or `uv.lock`; no new dependency was added. `uv lock --check` was not rerun because the lockfile is unchanged. The previous TASK-0017 lock check remains the last direct lock check.
- A local `git diff --check` was not run because this execution used the GitHub repository connector rather than a local Git worktree. Touched Python files were scanned for lines exceeding the repository's 100-character limit; none remain. Do not represent that scan as a `git diff --check`.
- Synthetic DuckDB tests verify that `load_benchmark_context` does not change the file hash. The accepted external TASK-0014 database was not mounted in this execution, so its live before/after hash was not re-measured.
- Streamlit AppTests ran in CI. Live Codespaces browser inspection, keyboard interaction, and 320/768/1024/1440px viewport review remain outstanding.
- No merge, deployment, source acquisition, new data artifact, or update to `main` or the existing TASK-0017 branch occurred.
