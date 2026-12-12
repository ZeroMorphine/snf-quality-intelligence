# TASK-0019 — Staffing & Benchmark Analytics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Display already-retained facility staffing and turnover values with their applicable Wisconsin and U.S. context, respecting CMS's U.S.-only field restrictions.

**Architecture:** Add a small, read-only DuckDB loader to query the P0 Provider Information JSON and accepted P1 State US Averages rows. Declare exact field mappings/geography availability in a separate JSON crosswalk. Add one simple native Streamlit page and top-navigation entry; no external acquisition or data mutation.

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

- [ ] Declare the 16 contextual field mappings and 8 facility-only values from the spec.
- [ ] Test unique keys, exact P0 keys/P1 headers, valid geography policies, source units and CMS U.S.-only policies.
- [ ] Run focused crosswalk tests; establish RED before the config exists, then GREEN after adding it.

### Task 2: Read-only staffing benchmark loader

**Files:**
- Create: `src/snf_quality_intelligence/staffing_benchmark_data.py`
- Create: `tests/unit/test_staffing_benchmark_data.py`

**Interface:**
- `load_staffing_benchmark_context(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]`

- [ ] Write synthetic DuckDB fixtures for P0 provider row, P1 State US Averages rows (WI/NATION), and P1 metadata.
- [ ] Add failing tests for required schema, dataset identity, unique rows, date consistency, state/national values, U.S.-only suppression, facility-only values, and read-only hash invariance.
- [ ] Run focused tests and confirm RED.
- [ ] Implement read-only loader with exact config-driven field selection and source state preservation.
- [ ] Run focused tests and Ruff; confirm GREEN.

### Task 3: Native Staffing & Benchmarks page

**Files:**
- Create: `pages/4_Staffing_Benchmarks.py`
- Modify: `app.py`
- Create: `tests/unit/test_staffing_benchmarks_app.py`

- [ ] Add AppTests for missing config, successful page rendering, U.S.-only values not displaying a WI column, source-date disclosure, missing values, and loader errors.
- [ ] Run AppTests and establish RED.
- [ ] Render staffing rating, reported levels, weekend measures, turnover, case-mix, adjusted facility-only metrics and footnotes.
- [ ] Include source processing dates separately and a no-direct-comparison caveat.
- [ ] Add native top-navigation entry, preserving Executive Overview as default.
- [ ] Run focused AppTests and Ruff; confirm GREEN.

### Task 4: Evidence and roadmap

**Files:**
- Create: `docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md`
- Modify: `tasks/todo.md` and this plan.

- [ ] Run full `uv run pytest` and `uv run ruff check .` via CI.
- [ ] Record exact head and successful test/lint runs.
- [ ] Record the P0/P1 source boundaries and U.S.-only values.
- [ ] Be explicit that the external TASK-0014 DB was not changed and live hash has not been rechecked by this execution.
- [ ] Leave the PR draft/unmerged; no deployment.

---

## Acceptance checklist

- [ ] 16 contextual mappings and 8 facility-only values are crosswalked exactly.
- [ ] U.S.-only fields never display a Wisconsin value.
- [ ] Separate Facility/WI/U.S. context is displayed only for fields CMS publishes by those geographies.
- [ ] Source processing dates remain distinct and visible.
- [ ] No calculated delta, rank, score, or performance conclusion is added.
- [ ] AppTest, full suite and Ruff pass.
- [ ] No new source/data artifact/schema/dependency/merge/deployment.
