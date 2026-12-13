# TASK-0014B — Measure Readiness Presentation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only Streamlit page that presents the TASK-0014A 21-measure coverage matrix and dated specification/lifecycle timeline without changing forecast policy.

**Architecture:** Add one thin page that calls the existing `audit_measure_coverage(database_path)` function and renders its returned report with native Streamlit components. Reuse the audit as the sole source of coverage calculations; leave the existing Quality Measures page and chart preparation untouched.

**Tech Stack:** Python 3.12+, Streamlit 1.68, DuckDB read-only audit module, pytest AppTest, Ruff. No new dependency.

**Spec:** `docs/superpowers/specs/2026-12-13-task-0014b-measure-readiness-presentation-design.md`

## Global Constraints

- Read only the explicitly configured `SNF_QUALITY_DATABASE`; never scan for a latest artifact.
- Reuse `audit_measure_coverage()`; no new SQL or parallel coverage/eligibility calculation.
- Display all 21 policy rows, including zero-observation rows.
- Keep MDS quarter, rolling four-quarter, annual MDS, and claims reporting periods in separate columns.
- Display policy-gate states as returned; do not change TASK-0007 or TASK-0020.
- Do not introduce a dependency, cache, database write, CMS acquisition/refresh, external transmission, or raw-data commit.
- Do not change the existing `pages/2_Quality_Measures.py` chart implementation.

## Review Focus

1. **No-observation policy row:** zero counts remain visible; no missing score is manufactured. Test in Task 1.
2. **Mixed observation grains:** quarterly, rolling, annual, and claims counts remain separate. Test in Task 1.
3. **Same-date specification/lifecycle events:** distinct event rows are all retained, including optional before/after/status fields. Test in Task 1.
4. **Unmapped observation key:** exact key appears in a visible warning. Test in Task 1.
5. **Unavailable or invalid audit input:** page displays the error and does not expose a Streamlit traceback. Test in Task 1.

---

### Task 1: Read-only Measure Readiness page

**Files:**
- Create: `pages/5_Measure_Readiness.py`
- Create: `tests/unit/test_measure_readiness_app.py`

**Interfaces:**
- Consumes: `snf_quality_intelligence.measure_coverage_audit.audit_measure_coverage(database_path: str | Path) -> dict[str, Any]`.
- Produces: Streamlit page with summary metrics, 21-row readiness table, unmapped-key warning, and dated timeline.
- Page-local formatting helpers:
  - `_readiness_rows(report: dict[str, Any]) -> list[dict[str, Any]]`
  - `_timeline_rows(report: dict[str, Any]) -> list[dict[str, str]]`

- [ ] **Step 1: Write failing AppTests first.**

Create a synthetic report fixture with 21 policy entries, including one zero-observation measure; distinct counts for all four grains; policy gate fields; two separate events with the same effective date; and one optional unmapped key. Mock `audit_measure_coverage` through the imported module so no real database is required in tests.

Add tests:
- `test_requires_explicit_database_configuration`: no environment variable produces an actionable error and does not call the audit.
- `test_renders_all_policy_rows_and_summary_metrics`: summary metrics render; readiness dataframe has all 21 rows including the zero-observation row.
- `test_keeps_native_observation_grains_and_policy_gates_separate`: table exposes distinct quarterly, rolling, annual, claims, disposition, direction, threshold, history, and chronological columns/values.
- `test_renders_each_specification_and_lifecycle_event`: both same-date events remain distinct in the timeline.
- `test_warns_for_unmapped_observation_keys`: exact source-family/code/resident-type identity is visible.
- `test_shows_audit_error_without_traceback`: a mocked `ValueError` is rendered as an error message.

- [ ] **Step 2: Run the new tests and verify RED.**

Run: `uv run pytest tests/unit/test_measure_readiness_app.py -q`  
Expected: FAIL because `pages/5_Measure_Readiness.py` does not exist.

- [ ] **Step 3: Implement the minimal page.**

Create `pages/5_Measure_Readiness.py`:
- Set the page title/layout and require `SNF_QUALITY_DATABASE`.
- Call `audit_measure_coverage(database_path)` once per page execution.
- On expected local file/config/database errors, show `st.error` and return.
- Render four summary metrics: configured measures, measures with quarter points, connected descriptive segments, and forecast-eligible measures.
- Build the readiness dataframe from the audit's nested fields without recalculating counts.
- Keep native grain columns distinct and include `quarter_trajectory.display_state`.
- Render an explicit no-forecast-eligible note where the report says zero.
- Build timeline rows with `effective_date`, `measure_code`, `event_type`, before/after specification, status, and description; do not deduplicate same-date events.
- Render unmapped keys with their exact identities when present.
- Add a short caption directing users to the existing Quality Measures page for score charts and source lineage.

Use only Streamlit native metrics, tables, captions, warnings, and errors. Do not add chart or caching code.

- [ ] **Step 4: Run focused AppTests and verify GREEN.**

Run: `uv run pytest tests/unit/test_measure_readiness_app.py -q`  
Expected: all six tests pass.

- [ ] **Step 5: Run focused regression tests.**

Run: `uv run pytest tests/unit/test_measure_coverage_audit.py tests/unit/test_measure_explorer_charts.py tests/unit/test_quality_measures_app.py -q`  
Expected: all existing audit and explorer tests pass unchanged.

- [ ] **Step 6: Apply Ponytail review.**

Check that the page has no duplicate SQL/calculations, unnecessary abstractions, new dependencies, caching, or redundant chart logic. Remove any complexity not required by the spec, then rerun the focused AppTests.

- [ ] **Step 7: Commit the implementation slice.**

```bash
git add -- pages/5_Measure_Readiness.py tests/unit/test_measure_readiness_app.py
git commit -m "feat: add read-only measure readiness page" -- pages/5_Measure_Readiness.py tests/unit/test_measure_readiness_app.py
```

### Task 2: Project records and verification

**Files:**
- Modify: `README.md`
- Modify: `tasks/plan.md`
- Modify: `tasks/todo.md`
- Create: `docs/superpowers/evidence/2026-12-13-task-0014b-measure-readiness-presentation.md`

- [ ] **Step 1: Update project records** to link TASK-0014B as a descriptive dashboard follow-up and state that interactive score charts remain on the existing Quality Measures page.
- [ ] **Step 2: Record only observed CI/local results**, the exact branch/base/head, and remaining live Codespaces verification. Keep the accepted database/report outside Git.
- [ ] **Step 3: Run the final verification suite.**

```bash
uv run --python 3.12 pytest -q
uv run --python 3.12 ruff check .
uv lock --check
git diff --check
```

Expected: full suite passes, Ruff passes, lockfile is unchanged/valid, diff check is clean.

- [ ] **Step 4: Review final branch changes and open a draft PR stacked on PR #21.**

No merge, PR promotion, deployment, TASK-0007 closure, TASK-0020 policy approval, or TASK-0021 start is included.
