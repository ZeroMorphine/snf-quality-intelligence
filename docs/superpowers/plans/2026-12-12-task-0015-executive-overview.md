# TASK-0015 — Executive Overview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a local Streamlit Executive Overview for Bethel Home — Miravida Living using the accepted TASK-0014 DuckDB derivative as its only data source.

**Architecture:** A small `dashboard_data.py` module validates and queries the approved DuckDB file through a read-only connection. Root `app.py` renders the returned summary with native Streamlit metrics, tables, charts, and provenance details; it does not contain SQL or mutate data.

**Tech Stack:** Python 3.12+, existing DuckDB, Streamlit >=1.50, pytest, Ruff, uv. No Plotly or pandas dependency added directly.

**Spec:** `docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md`

## Global Constraints

- Public facility-level CMS data only; target CCN remains `525554`.
- The database path is explicit via `SNF_QUALITY_DATABASE`; do not scan for or guess the latest run.
- The selected TASK-0014 DuckDB derivative is opened with `duckdb.connect(path, read_only=True)`.
- The presentation layer reads analytical outputs and owns no ingestion, transformation, business logic, or schema mutation.
- MDS and Medicare claims remain separate source families.
- Do not create an aggregate facility risk score, deterioration label, threshold, forecast, causal/compliance claim, or ranking.
- Do not quarterize claims periods, calculate claims deltas, or synthesize annual MDS quarters.
- Do not commit raw data, generated databases, credentials, or PHI.
- Reuse Streamlit native components; do not add Plotly, pandas, frontend frameworks, services, caching layers, or a dashboard-specific ETL.

## Review Focus

- Missing or inaccessible database path: render an actionable setup error, not a blank or fake dashboard.
- Partial/wrong schema or failed trend run: fail closed before displaying metrics.
- Null/blank/suppressed/unavailable rating or measure values: preserve state; never display as numeric zero.
- Duplicate/missing facility identity: reject rather than selecting an arbitrary provider row.
- Claims-overlap and annual-footnote states: keep their source semantics visible; never imply independent or synthetic periods.

---

### Task 1: Read-only executive overview data access

**Files:**
- Create: `src/snf_quality_intelligence/dashboard_data.py`
- Test: `tests/unit/test_dashboard_data.py`

**Interface:**
- `load_executive_overview(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]`
- Returns `provider`, `source_counts`, `trend_counts`, `benchmark_counts`, `limitations`, `source_processing_dates`, and `run_metadata`.
- The function owns and closes its connection. No connection or mutation API escapes the module.

- [x] **Step 1: Write synthetic DuckDB fixtures and failing tests.** Cover one matching provider, independent CMS rating fields, distinct MDS/claims counts, the four observation grains, source-version versus observation counts, benchmark dispositions, claims overlap count/references, annual-quarter-unavailable count, run hashes/status, and archive manifest.
- [x] **Step 2: Run the new tests and confirm RED.** Run `uv run pytest tests/unit/test_dashboard_data.py -q`. Expected: import/function failures before the data module exists.
- [x] **Step 3: Implement the minimal read-only loader.** Validate required tables/columns and exactly one provider row for CCN `525554`; require passed trend validation, unchanged source tables, and equal source hashes before returning summary data. Parse only the small provenance/overlap JSON values needed for display.
- [x] **Step 4: Verify focused tests GREEN.** Run `uv run pytest tests/unit/test_dashboard_data.py -q`; all new data-layer cases pass.
- [x] **Step 5: Commit the data layer and tests.** `feat: add read-only executive overview data access`.

### Task 2: Streamlit Executive Overview page

**Files:**
- Create: `app.py`
- Modify: `pyproject.toml` (add `streamlit>=1.50,<2`)
- Modify: `uv.lock` (regenerate with `uv lock`)
- Test: `tests/unit/test_dashboard_app.py`

**Interface:**
- Entrypoint: `uv run streamlit run app.py`.
- Configuration: environment variable `SNF_QUALITY_DATABASE`; missing configuration displays the exact required setup.
- Data: imports `load_executive_overview`; all SQL stays in Task 1.

- [x] **Step 1: Write Streamlit AppTest cases.** Verify a clear configuration error when the environment variable is absent, and verify that a valid synthetic database renders the facility header, four rating labels, coverage, benchmark caveat, temporal limitations, and provenance.
- [x] **Step 2: Run the new AppTest cases and confirm RED.** Run `uv run pytest tests/unit/test_dashboard_app.py -q`. Expected: missing app/dependency before implementation.
- [x] **Step 3: Add Streamlit and refresh the lock.** Add the single required runtime dependency and run `uv lock`; do not add a separate plotting library.
- [x] **Step 4: Implement the page.** Use Streamlit's native metrics, dataframe/table, and bar chart; show official CMS ratings separately; label counts precisely; provide a provenance expander; and render an actionable error on missing/invalid data.
- [x] **Step 5: Verify the AppTest cases GREEN.** Run `uv run pytest tests/unit/test_dashboard_app.py -q`.
- [x] **Step 6: Commit the page, dependency, lock, and tests.** `feat: add executive overview dashboard`.

### Task 3: Live Codespaces verification and task evidence

**Files:**
- Modify: `README.md`
- Modify: `docs/architecture.md`
- Modify: `tasks/plan.md`
- Modify: `tasks/todo.md`
- Create: `docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md`
- Modify: this plan's execution record/checklist.

- [x] **Step 1: Run focused, full, and lint checks.** Run both dashboard test modules, `uv run pytest -q`, `uv run ruff check .`, and `git diff --check`.
- [x] **Step 2: Run the app against the accepted external TASK-0014 DB.** Set `SNF_QUALITY_DATABASE` to the explicit accepted artifact; confirm ratings, source counts, trend grains, benchmark dispositions, limitations, and provenance render from the live database.
- [x] **Step 3: Verify read-only behavior.** Record the selected database SHA-256 before and after the app session; hashes must match.
- [x] **Step 4: Record evidence and update task status.** Document commands, actual outcomes, data artifact path/hash, and any limitations. Mark TASK-0015 technically complete only after all checks; owner acceptance remains a separate gate.
- [x] **Step 5: Commit evidence and synchronized project status.** `docs: record TASK-0015 dashboard verification`.

## Completion Gate

TASK-0015 is technically complete only when the page renders from the selected accepted TASK-0014 database; read-only invariance is demonstrated; ratings, source lineage, coverage, benchmark dispositions, and temporal limitations are correct; AppTest, full pytest, Ruff, and diff checks pass; and evidence is committed. This task does not authorize TASK-0016 through TASK-0020 or a merge to `main`.

## Explicit Owner Boundary

The owner authorized an independent TASK-0015 Executive Overview build and selected Approach A (direct read-only DuckDB access). This does not authorize other dashboard pages, additional sources, database/schema changes, predictive logic, deployment, or merge to `main`.


## Execution record — 2026-12-12

**Branch:** `phase-0/task-0015-executive-overview`

**Completed and committed:**
- Task 1 read-only loader and synthetic DuckDB tests: required table/column checks, exactly-one-provider validation, passed TASK-0014 run/invariance validation, four-grain coverage, benchmark dispositions, overlap/footnote/specification caveats, source processing dates, and provenance.
- Task 2 Streamlit page and AppTest: explicit `SNF_QUALITY_DATABASE`, no auto-discovery, native Streamlit metrics/table/chart, separate source families, source provenance, clear missing-configuration and invalid-data errors.
- Streamlit lower bound is `>=1.50` to use the current dataframe `width="stretch"` API without deprecation warnings. CI resolved Streamlit `1.68.0` from the declared range.

**Verification:** GitHub Actions run [49014457404](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49014457404) completed successfully: **211 tests passed in 7.65s**; Ruff **All checks passed**.

**Live verification and lockfile: complete.** Codespaces `uv lock --check` passed; the full suite passed (**211 tests in 6.85s**); Ruff passed; `git diff --check` passed. Focused dashboard AppTest passed (**1 test in 1.41s**). The accepted external TASK-0014 derivative was loaded successfully and the Streamlit server started on port 8501; the owner reported that the Codespaces web preview opened, and the process stopped normally with Ctrl+C and no application traceback. The exact dashboard database SHA-256 was unchanged before/after (`903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`). Evidence is recorded in `docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md`.

The lockfile was committed and pushed in `a5f2b48cede29766220959ac9f7efee3e9036fc2`. GitHub Actions run [49015516618](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49015516618) passed on that commit: **211 tests in 7.10s**, Ruff passed. `uv.lock` is now part of the reproducible dependency state. TASK-0015 is technically complete; owner acceptance remains a separate decision and has not been recorded.
