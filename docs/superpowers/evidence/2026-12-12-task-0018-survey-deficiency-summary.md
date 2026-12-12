# TASK-0018 — Survey & Deficiency Summary Evidence

**Date:** 2026-12-12  
**Repository:** `ZeroMorphine/snf-quality-intelligence`  
**Branch:** `phase-0/task-0018-survey-deficiency-summary`  
**Base:** `phase-0/dashboard-experience-refinement`  
**Implementation/code head verified by CI:** `02857dbf2913c80561d95676febd4eb834082d44`

## Result

A new Survey & Deficiency Summary page is available in the native top navigation. It exposes the inspection-cycle and health-deficiency summary fields already retained in the accepted P0 Provider Information record for CCN `525554`.

This is explicitly a **Provider Information aggregate summary**, not a citation-level deficiency register. The page does not present tag codes, scope/severity, correction status, or individual citation histories.

## Exact source scope

- Runtime input: the explicitly selected TASK-0014 DuckDB file, from `SNF_QUALITY_DATABASE`.
- Table: `provider_information`.
- Required source dataset ID: `4pq5-n9py`.
- Source keys: the declared 20 CMS Provider Information survey-cycle fields preserved in `source_attributes`.
- No other source is acquired or queried by this task.

The page separates:
- Cycle 1: the most recent standard health survey plus complaint/infection-control surveys from the most recent 12 months.
- Cycle 2/3: the second most recent standard health survey and the combined complaint/infection-control period from 13–36 months ago. The source field set does not provide a separate cycle 3 total in Provider Information, so no separate value is inferred.
- Three-year summary context: total weighted health survey score and infection-control inspection citations in the past three years.

CMS describes Provider Information as one row per nursing home and documents the survey-cycle field semantics in Table 2 of the [October 2026 CMS Consolidated Data Dictionary](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf). See also the [Provider Information dataset catalog](https://data.cms.gov/provider-data/dataset/4pq5-n9py).

## Implementation

- `src/snf_quality_intelligence/survey_deficiency_data.py`: strict read-only provider row loader; required schema and dataset ID validation; JSON object validation; exactly-one-provider guard; source values returned without numeric conversion.
- `pages/3_Survey_Deficiencies.py`: cycle 1, cycle 2/3, and three-year summary tables; processing date distinguished from survey date; summary-only disclosure.
- `app.py`: adds one native top-navigation entry, preserving Executive Overview as default.
- `tests/unit/test_survey_deficiency_data.py`: schema, source identity, duplicate, malformed/non-object JSON, missing/null/blank/zero state and read-only hash tests.
- `tests/unit/test_survey_deficiencies_app.py`: page configuration, successful rendering, cycle scope caveats, error handling and value-state presentation.

No new dependency, CMS source acquisition, schema, ETL, database, benchmark crosswalk, cache, custom component, CSS, or React frontend was added. UX polish remains deferred by owner direction.

## Automated verification

GitHub Actions run [49031038434](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49031038434) completed successfully on code head `02857dbf2913c80561d95676febd4eb834082d44`:

- `uv sync --dev`: succeeded.
- `uv run pytest`: **260 passed**.
- `uv run ruff check .`: **All checks passed**.
- Runtime: Python 3.12.16.

No dependency declaration or lockfile changed. `uv lock --check` was not rerun; `pyproject.toml` and `uv.lock` are unchanged.

A local `git diff --check` was not run because implementation used the GitHub repository connector rather than a local worktree. The synthetic DuckDB test verifies that the loader does not modify its fixture database.

## Data integrity and limitations

- The loader requires exactly one provider row for the target CCN, and source dataset ID `4pq5-n9py`.
- It opens DuckDB in read-only mode and closes the connection in `finally`.
- Source field values remain raw. Missing keys, explicit nulls, blank strings and numeric zero are separate states. Zero is never converted to missing.
- The accepted external TASK-0014 database was not mounted in this execution. Its live before/after hash and actual Bethel values were not re-measured.
- Live Codespaces rendering, page navigation, keyboard and responsive viewport checks remain unverified.
- The page does not calculate totals, changes, severity, rankings, compliance conclusions, forecasts or recommendations.
- No PHI or resident-level data was accessed.

## Governance

- A draft PR is intended to target `phase-0/dashboard-experience-refinement` as a stacked task.
- No merge, deployment, main-branch change or change to the existing accepted data artifacts occurred.
- Technical CI completion does not constitute owner acceptance.
