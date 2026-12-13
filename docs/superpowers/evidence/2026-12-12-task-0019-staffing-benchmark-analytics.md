# TASK-0019 — Staffing & Benchmark Analytics Evidence

**Date:** 2026-12-12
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

CMS's Nursing Home Data Dictionary, Table 3 (State and US Averages file variables), identifies the seven fields listed above as U.S. values calculated quarterly and used in adjusted staffing. Other staffing columns in Table 3 have state and national values. The [CMS Provider Information catalog](https://data.cms.gov/provider-data/dataset/4pq5-n9py) documents a single provider row with the underlying staffing/turnover fields; the [State US Averages catalog](https://data.cms.gov/provider-data/dataset/xcdc-v8bm) documents the state/national source.

The CMS-hosted PDF's revision metadata is inconsistent: its extracted text labels the dictionary "updated October 2026", while the visible footers on sampled pages show May and June 2026. To avoid assigning an unsupported revision month, this evidence identifies the source by title and table. The Table 3 field descriptions used for the seven U.S.-only mappings appear on PDF pages 13–14.

The two source processing dates are shown independently. The P1 processing date is not a measure reporting period; the sources do not establish temporal equivalence. No facility-minus-WI or facility-minus-U.S. deltas, peer ranks, traffic lights, composite staffing score, adequacy assessment, or operational action are produced.

## Files changed

- `config/staffing_benchmark_crosswalk.json`: separate staffing-specific field and geography contract.
- `src/snf_quality_intelligence/staffing_benchmark_data.py`: strict read-only P0/P1 loader, unique-row and run-metadata validation, allowed-geography-only selection, source-state preservation, and staffing crosswalk hash.
- `pages/4_Staffing_Benchmarks.py`: staffing rating, reported hours, turnover, case-mix, facility-only values and footnotes; distinct WI/NATION and NATION-only tables.
- `tests/unit/test_staffing_benchmark_crosswalk.py`: exact P0/P1 field, geography, and storage assertions for all 16 context mappings, plus the exact eight facility-only fields.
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

## Review follow-up verification — 2026-12-13

The TASK-0019 review follow-up pinned the full source mapping contract in tests and removed the unsupported November 2026 label from the CMS dictionary citation. The evidence now cites Table 3 without assigning a revision month because the CMS-hosted PDF's extracted text and sampled rendered footers disagree on the document date.

GitHub Actions [run 49070913931](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49070913931) passed on branch head `36d8dae05b92b817ba4e9cfdd19c5784cdde00ac`:

- Python 3.12.16
- `uv run pytest`: **281 passed in 9.51 seconds**
- `uv run ruff check .`: **All checks passed**

This automated verification does not replace the owner-side live Codespaces review of actual staffing values, geography-specific displays, footnotes, and external database hash invariance.

## Governance

- This reconciled branch targets `phase-0/task-0018-survey-deficiency-reconciled`; a separate draft PR is intended. Original PR #7 remains unchanged and draft.
- TASK-0018 PR #6 and UX PR #5 remain separate and unmerged.
- TASK-0019 is technically implemented with passing CI; the owner live-verification and acceptance addendum below records the subsequent acceptance.
- No merge, deployment, `main` branch change, or accepted data artifact change occurred.


## Owner live-verification and acceptance addendum — 2026-12-12

The earlier statements above that live Codespaces review and owner acceptance remained open are historical and are superseded by this addendum.

### Codespaces verification supplied by the repository owner

The owner launched the Streamlit application in Codespaces against the accepted TASK-0014 database and reviewed the Staffing & Benchmark Context page. The owner reported that it looked good.

The supplied terminal output confirms:

- Streamlit started successfully and served the application at `http://localhost:8501`.
- The owner stopped the server normally with Ctrl-C.
- The accepted external database SHA-256 before launch was `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`.
- The SHA-256 after shutdown was identical: `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`.

This confirms successful live startup and unchanged external database bytes for the session. The owner's visual approval is recorded as an owner review; no screenshot, field-by-field export, or separate browser console/network inspection was retained.

### Latest automated verification

GitHub Actions [run 49070977645](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49070977645) passed on final pre-acceptance branch head `f86fe9542deacc6667d60bdb5739c2df8a3336b5`:

- Python 3.12.16
- `uv run pytest`: **281 passed in 8.76 seconds**
- `uv run ruff check .`: **All checks passed**

### Owner acceptance

**Owner acceptance: ACCEPTED — 2026-12-12 (America/Chicago).**

The owner explicitly accepted TASK-0019 following live application review. This closes TASK-0019 only. It does not authorize merging PR #12, merging to `main`, deployment, changes to accepted source data or schemas, or starting separately gated predictive-development tasks.

### Final evidence status

| Verification | Result |
|---|---|
| Latest CI | 281 tests passed; Ruff passed |
| Exact staffing crosswalk contract | Independently pinned by tests |
| Codespaces Streamlit startup | Successful; stopped normally |
| Live page review | Owner confirmed the page looked good |
| TASK-0014 database before/after SHA-256 | Identical; hash recorded above |
| Owner acceptance | Accepted |

PR #12 remains open and unmerged. The `main` branch and accepted TASK-0014 database were not changed.
