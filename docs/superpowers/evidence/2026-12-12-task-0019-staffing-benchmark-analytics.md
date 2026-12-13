# TASK-0019 — Staffing & Benchmark Analytics Evidence

**Date:** 2026-12-12  
**Status:** Technical implementation and CI complete; shared live browser smoke verification is owner-confirmed; task-specific field/geography review and formal owner acceptance remain open.
**Repository:** `ZeroMorphine/snf-quality-intelligence`
**Branch:** `phase-0/task-0019-staffing-benchmark-reconciled`
**Base:** `phase-0/task-0018-survey-deficiency-reconciled` at `8213e61eaec1ded8a2f642e9e5c1356ad81bf6b4`
**Reconciled base:** `phase-0/task-0018-survey-deficiency-reconciled` at `8213e61eaec1ded8a2f642e9e5c1356ad81bf6b4`
**Code/test head:** `d067f6946e716783f22839de06808c2c9965c51c`

## Result

Added a staffing and benchmark-context page for Bethel Home — Miravida Living (CCN `525554`). It uses the existing accepted Provider Information and State US Averages tables only.

The page is discovered by Streamlit's built-in `pages/` multipage discovery (`app.py` is unchanged). It shows:
- CMS staffing rating with Facility, Wisconsin, and U.S. values.
- Reported staffing hours, including weekday/weekend measures.
- Total nursing turnover, RN turnover, and administrator-leaver values.
- Case-mix and adjusted provider-only values.
- Retained provider footnotes and source-processing dates.

All values are displayed as separate source context, not as a direct facility-versus-state/national comparison.

## Source and crosswalk

Runtime input is the explicit accepted TASK-0014 DuckDB path supplied through `SNF_QUALITY_DATABASE`.

- P0 source table: `provider_information`, dataset `4pq5-n9py`.
- P1 source table: `state_us_averages`, dataset `xcdc-v8bm`.
- Run metadata: `benchmark_run_metadata`.
- Facility scope: CCN `525554`.
- The new `config/staffing_benchmark_crosswalk.json` is separate from and does not alter the TASK-0013 quality-measure crosswalk.

Crosswalk coverage:
- **16 context-only mappings** join the provider field to a P1 source column. These are displayed only as separate source values.
- **7 U.S.-only fields**: reported RN hours, total nurse hours, weekend total nurse hours, nursing case-mix index, case-mix RN hours, case-mix total nurse hours, and case-mix weekend total nurse hours. For these, the loader does not select the WI P1 cell and returns no Wisconsin value. The page renders a separate two-geography table with no Wisconsin column.
- **9 fields** have both state and national P1 source values and are displayed separately.
- **8 facility-only fields** (case-mix index ratio, case-mix nurse aide/LPN staffing, and five adjusted staffing measures) have no crosswalked P1 counterpart.
- **6 footnote annotations** are shown separately.

CMS's Nursing Home Data Dictionary (Table 3, State and US Averages file variables) explicitly marks the seven fields listed above as U.S. values calculated quarterly and used in adjusted staffing. Other staffing columns in Table 3 have state and national values. The [CMS Provider Information catalog](https://data.cms.gov/provider-data/dataset/4pq5-n9py) documents a single provider row with the underlying staffing/turnover fields; the [State US Averages catalog](https://data.cms.gov/provider-data/dataset/xcdc-v8bm) documents the state/national source.
The [November 2026 CMS Nursing Home Data Dictionary](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf) is the field-geography reference used for this mapping.

The two source processing dates are shown independently. The P1 processing date is not a measure reporting period; the sources do not establish temporal equivalence. No facility-minus-WI or facility-minus-U.S. deltas, peer ranks, traffic lights, composite staffing score, adequacy assessment, or operational action are produced.

## Files changed

- `config/staffing_benchmark_crosswalk.json`: separate staffing-specific field and geography contract.
- `src/snf_quality_intelligence/staffing_benchmark_data.py`: strict read-only P0/P1 loader, unique-row and run-metadata validation, allowed-geography-only selection, source-state preservation, and staffing crosswalk hash.
- `pages/4_Staffing_Benchmarks.py`: staffing rating, reported hours, turnover, case-mix, facility-only values and footnotes; distinct WI/NATION and NATION-only tables.
- `tests/unit/test_staffing_benchmark_crosswalk.py`: 16/8 mapping counts and geography-policy rules.
- `tests/unit/test_staffing_benchmark_data.py`: source identity/schema, exact-one-row, metadata consistency, U.S.-only no-WI selection, facility-only values, missing/blank/null/zero distinctions, and read-only hash invariance.
- `tests/unit/test_staffing_benchmarks_app.py`: displayed context, U.S.-only table shape, source dates, footnotes, and error states.
- `docs/superpowers/specs/2026-12-12-task-0019-staffing-benchmark-analytics-design.md` and `docs/superpowers/plans/2026-12-12-task-0019-staffing-benchmark-analytics.md`.

No new CMS source acquisition, raw file, data transformation, database, table, schema, dependency, cache, or source registry entry was added.

## Automated verification

GitHub Actions [run 49040585459](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040585459) passed on reconciled code head `d067f6946e716783f22839de06808c2c9965c51c`:

- Python 3.12.16
- `uv sync --dev`: passed
- `uv run pytest`: **278 passed in 12.19 seconds**
- `uv run ruff check .`: **All checks passed**

No dependency files changed; `uv lock --check` was not rerun.

A local `git diff --check` was not run because implementation used the GitHub repository connector rather than a local Git worktree. Touched Python files were scanned for lines longer than 100 characters; none remain.

## Data integrity and limitations

- New loader connections use DuckDB `read_only=True` and close in `finally`.
- Synthetic DuckDB tests verify the loader does not modify the fixture database hash.
- The accepted external TASK-0014 database was not mounted in this execution. Actual Bethel staffing values and a live before/after database hash were not re-measured.
- Live Codespaces rendering, external DB values, keyboard navigation, and responsive layout checks remain unverified.
- The page does not calculate staffing adequacy, comparison deltas, scores, rankings, compliance judgments, forecasts, or operational recommendations.
- No PHI or resident-level data was used.

## Shared live browser smoke verification — owner-reported (2026-12-12)

The owner reported that this page rendered as part of the complete five-view dashboard session at all four tested viewport widths (320px, 768px, 1024px, and 1440px). The owner also confirmed manual keyboard navigation and interactive controls worked. The accepted TASK-0014 DuckDB SHA-256 was identical before and after the full session:

`903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`

This is shared live rendering, responsive-viewport, keyboard, and read-only-integrity smoke evidence. It does not by itself establish task-specific value-by-value or interaction-path acceptance. Browser console cleanliness and network-request inspection were not assessed. Formal owner acceptance remains separate.

## Governance

- This reconciled branch targets `phase-0/task-0018-survey-deficiency-reconciled`; a separate draft PR is intended. Original PR #7 remains unchanged and draft.
- TASK-0018 PR #6 and UX PR #5 remain separate and unmerged.
- TASK-0019 is technically implemented with passing CI. Owner acceptance remains a separate step.
- No merge, deployment, `main` branch change, or accepted data artifact change occurred.
