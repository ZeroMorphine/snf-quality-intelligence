# TASK-0019 — Staffing & Benchmark Analytics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Display already-retained facility staffing and turnover values with their applicable Wisconsin and U.S. context, respecting CMS's U.S.-only field restrictions.

**Architecture:** Add a small, read-only DuckDB loader to query the P0 Provider Information JSON and accepted P1 State US Averages rows. Declare exact field mappings/geography availability in a separate JSON crosswalk. Add one simple Streamlit page under pages/ and rely on built-in multipage discovery; do not modify app.py, acquire data, or mutate data.

**Tech Stack:** Python 3.12+, uv, Streamlit >=1.67,<2, DuckDB read-only, pytest/AppTest, Ruff. No dependency changes.

**Spec:** `docs/superpowers/specs/2026-12-12-task-0019-staffing-benchmark-analytics-design.md`

## Global Constraints

- Facility CCN `525554` only.
- Explicit `SNF_QUALITY_DATABASE`; use only its accepted P0/P1 tables.
- All DuckDB access must be `read_only=True` and closed in `finally`.
- No new CMS source acquisition, source refresh, raw artifact, ETL, new database, or schema.
- No edits to `config/benchmark_crosswalk.json`; new staffing mapping is separate.
- U.S.-only CMS staffing values may show national context, never Wisconsin.
- All geographies are context-only. No deltas, ranking, better/worse labeling, or thresholds.
- Preserve source strings, footnotes, source dates, missing/null/blank/zero states.
- No forecast, staffing adequacy conclusion, causal/compliance claim, operational recommendation or automation.
- No added dependency, custom frontend, CSS, React, cache, or Figma dependency. UX polish deferred.

## Review Focus

- CMS U.S.-only value is never returned as a Wisconsin state value.
- Duplicate or missing WI/NATION/provider rows fail closed.
- P0 source attributes invalid/missing: reject or mark declared field states accurately.
- P1 processing date differs from P0 date: retain and display both; no inferred period alignment.
- P1 field blank/null on only one geography: show unavailable for that geography, not zero.

---

### Task 1: Staffing crosswalk

**Files:**
- Create: `config/staffing_benchmark_crosswalk.json`
- Create: `tests/unit/test_staffing_benchmark_crosswalk.py`

- [x] Declare the 16 contextual field mappings and 8 facility-only values from the spec.
- [x] Test unique keys, exact P0 keys/P1 headers, valid geography policies, source units and CMS U.S.-only policies.
- [x] Run focused crosswalk tests; establish RED before the config exists, then GREEN after adding it.

### Task 2: Read-only staffing benchmark loader

**Files:**
- Create: `src/snf_quality_intelligence/staffing_benchmark_data.py`
- Create: `tests/unit/test_staffing_benchmark_data.py`

**Interface:**
- `load_staffing_benchmark_context(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]`

- [x] Write synthetic DuckDB fixtures for P0 provider row, P1 State US Averages rows (WI/NATION), and P1 metadata.
- [x] Add failing tests for required schema, dataset identity, unique rows, date consistency, state/national values, U.S.-only suppression, facility-only values, and read-only hash invariance.
- [x] Run focused tests and confirm RED.
- [x] Implement read-only loader with exact config-driven field selection and source state preservation.
- [x] Run focused tests and Ruff; confirm GREEN.

### Task 3: Native Staffing & Benchmarks page

**Files:**
- Create: `pages/4_Staffing_Benchmarks.py`
- Do not modify: `app.py`
- Create: `tests/unit/test_staffing_benchmarks_app.py`

- [x] Add AppTests for missing config, successful page rendering, U.S.-only values not displaying a WI column, source-date disclosure, missing values, and loader errors.
- [x] Run AppTests and establish RED.
- [x] Render staffing rating, reported levels, weekend measures, turnover, case-mix, adjusted facility-only metrics and footnotes.
- [x] Include source processing dates separately and a no-direct-comparison caveat.
- [x] Rely on Streamlit's built-in pages/ discovery; keep app.py and the default Executive Overview entry point unchanged.
- [x] Run focused AppTests and Ruff; confirm GREEN.

### Task 4: Evidence and roadmap

**Files:**
- Create: `docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md`
- Modify: `tasks/todo.md` and this plan.

- [x] Run full `uv run pytest` and `uv run ruff check .` via CI.
- [x] Record exact head and successful test/lint runs.
- [x] Record the P0/P1 source boundaries and U.S.-only values.
- [x] Be explicit that the external TASK-0014 DB was not changed and live hash has not been rechecked by this execution.
- [x] Leave the PR draft/unmerged; no deployment.

---

## Acceptance checklist

- [x] 16 contextual mappings and 8 facility-only values are crosswalked exactly.
- [x] U.S.-only fields never display a Wisconsin value.
- [x] Separate Facility/WI/U.S. context is displayed only for fields CMS publishes by those geographies.
- [x] Source processing dates remain distinct and visible.
- [x] No calculated delta, rank, score, or performance conclusion is added.
- [x] AppTest, full suite and Ruff pass.
- [x] No new source/data artifact/schema/dependency/merge/deployment.


## Verification record — 2026-12-12

- Implementation branch: `phase-0/task-0019-staffing-benchmark-reconciled`.
- Reconciled base: `phase-0/task-0018-survey-deficiency-reconciled` at `8213e61eaec1ded8a2f642e9e5c1356ad81bf6b4`.
- Reconciled code/test head: `d067f6946e716783f22839de06808c2c9965c51c`.
- GitHub Actions run [49040585459](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040585459) completed successfully on the reconciled code head:
  - `uv sync --dev`: passed.
  - `uv run pytest`: **278 passed in 12.19 seconds**.
  - `uv run ruff check .`: **All checks passed**.
- CI used Python 3.12.16. No test, lint, or CI threshold was relaxed.
- No dependency, lockfile, schema, database, raw source, source registry, or acquisition contract changed. `pyproject.toml` and `uv.lock` are unchanged; `uv lock --check` was not rerun.
- The new loader uses `duckdb.connect(..., read_only=True)` and closes in `finally`. Synthetic DuckDB tests verify the data file hash is unchanged after loading.
- The accepted external TASK-0014 database was not mounted in this execution. No actual Bethel staffing values or live database before/after hash were re-measured. Codespaces verification remains an owner-side check.
- A local `git diff --check` was not run because this implementation used the GitHub repository connector rather than a local worktree. All touched Python files were scanned for lines over 100 characters; none remain. The GitHub compare patch will also be checked for added trailing whitespace before PR creation.
- Live browser/responsive/keyboard acceptance remains deferred along with the broader UX polish. Streamlit AppTests do not constitute a live visual review.
- The crosswalk uses 16 context-only facility/P1 mappings, including seven P1 U.S.-only fields, eight facility-only fields and six separate footnote annotations. It does not add any calculated difference, ranking, benchmark score or staffing adequacy claim.
- No merge or deployment occurred. PR review remains draft; owner acceptance is not implied by CI.

