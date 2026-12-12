# Dashboard Experience Refinement — Evidence

**Date:** 2026-12-12  
**Repository:** `ZeroMorphine/snf-quality-intelligence`  
**Branch:** `phase-0/dashboard-experience-refinement`  
**Base:** `phase-0/task-0017-quality-measures` at `b3dd2afc3c87c51808b7122284b1bbf0315fa2d4`  
**Implementation head verified by CI:** `1aff0f7c6f5b7194e699642f06377f516b9e6677`

## Result

The prototype now has a coherent three-page navigation and reorganized page hierarchy. The Executive Overview surfaces coverage, benchmark disposition, temporal limitations, and provenance. Facility Profile has a compact identity section and four independent CMS rating fields. Quality Measures has shorter filters, a focused observation table, separate lineage views, an accessible ECharts description, and an evidence-review section.

### State and national context

The accepted TASK-0013 benchmark crosswalk contains 21 mappings:

| Disposition | Count | Dashboard behavior |
|---|---:|---|
| Context only | 20 | Displays facility, Wisconsin, and U.S. source values separately for the exact source family, measure, and resident population. Shows the facility reporting period, P0 processing date, P1 benchmark processing date, and stored rationale. No delta or ranking. |
| Suppressed | 1 | Displays no benchmark numeric values and explains the stored suppression reason. |
| Comparable | 0 | No comparison or delta is currently approved by the accepted crosswalk. The implementation only displays stored deltas if a future accepted row is explicitly marked comparable. |

The benchmark source is CMS State US Averages (`xcdc-v8bm`). Its processing date is not evidence of a matched measure reporting period or specification. Therefore, the context-only values are not presented as aligned comparisons. The facility value in the benchmark crosswalk is labelled separately from the point/line currently selected in the Quality Measures chart; the two may use different observation grains.

The UI does not calculate, infer, rank, color-code, or imply better/worse performance from context-only values.

## Files changed

- `app.py`: native `st.Page` / `st.navigation(position="top")`; named Executive Overview, Facility Profile, and Quality Measures pages; revised overview hierarchy and benchmark availability.
- `pages/1_Facility_Profile.py`: simplified identity, ratings, source-coverage, and processing-date layout.
- `pages/2_Quality_Measures.py`: shorter two-row filters, compact primary table, expandable source lineage, selected-measure Wisconsin/U.S. context, and descriptive evidence review.
- `src/snf_quality_intelligence/dashboard_data.py`: added `load_benchmark_context`, using an explicit read-only connection; schema, run metadata, disposition, duplicate-key, value, and count validation.
- `tests/unit/test_dashboard_data.py`: synthetic read-only benchmark data fixtures, context-only and suppressed invariants, metadata reconciliation, and database hash invariance tests.
- `tests/unit/test_dashboard_app.py`, `tests/unit/test_dashboard_profile.py`, `tests/unit/test_quality_measures_app.py`: revised page tests and coverage for context-only, suppressed, missing mapping, comparable-only stored deltas, and empty/error states.
- `docs/superpowers/specs/2026-12-12-dashboard-experience-refinement-design.md` and `docs/superpowers/plans/2026-12-12-dashboard-experience-refinement.md`: design, scope, constraints, and implementation plan.

No new dependency, frontend framework, database schema, ETL, cache, data source, source file, or benchmark run was added.

## Automated verification

GitHub Actions run [49028932671](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49028932671) on code head `1aff0f7c6f5b7194e699642f06377f516b9e6677` completed successfully:

- `uv sync --dev`: succeeded.
- `uv run pytest`: **243 passed**.
- `uv run ruff check .`: **All checks passed**.

The workflow's test runner used Python 3.12.16. No test or lint threshold was relaxed.

No dependency declarations or lockfile changed. `uv lock --check` was not rerun in this milestone; the previously verified TASK-0017 lock check remains applicable because `pyproject.toml` and `uv.lock` are unchanged.

A local `git diff --check` was not run because implementation used the GitHub repository connector rather than a local Git worktree. Touched Python files were scanned for lines over the repository's 100-character limit; none remain. That scan is not represented as a substitute for `git diff --check`.

## Data integrity and scope

- The new loader opens DuckDB with `read_only=True` and closes the connection in a `finally` block.
- A synthetic DuckDB test verifies that loading benchmark context preserves the database file hash.
- The accepted external TASK-0014 database was not mounted in this execution; its live before/after hash was not re-measured.
- No write, migration, schema update, or source-data mutation is part of this branch.
- Public facility-level CMS data only. No PHI, resident-level information, or private facility data.
- No aggregate facility risk score, ranking, causal/compliance conclusion, deterioration/improvement label, risk threshold, forecast, or automatic operational action.

## Verification still required

Automated AppTests are not a substitute for visual browser inspection. The following have **not** been verified in a live Codespaces browser:

- Actual rendering against the accepted external TASK-0014 database.
- Navigation and page-link behavior in the forwarded browser port.
- Chart point selection and tooltip behavior in the live browser.
- Keyboard-only navigation.
- Responsive appearance at 320px, 768px, 1024px, and 1440px.
- Before/after SHA-256 of the accepted external database during this branch's preview.

Do not mark the dashboard visually accepted until those checks have been completed by an owner or live-browser reviewer.

## Governance

- This branch is a successor to TASK-0017 and is intended for a draft review PR targeting `phase-0/task-0017-quality-measures`.
- TASK-0017 PR #4 remains separate, draft, open, and unmerged.
- No PR was merged, no deployment occurred, and `main` was not modified.
- Product/owner acceptance remains separate from technical CI completion.
