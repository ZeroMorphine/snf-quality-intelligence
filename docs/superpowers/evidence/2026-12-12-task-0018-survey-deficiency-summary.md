# TASK-0018 — Survey & Deficiency Summary Evidence

**Date:** 2026-12-12
**Repository:** `ZeroMorphine/snf-quality-intelligence`
**Branch:** `phase-0/task-0018-survey-deficiency-reconciled`
**Code head:** `c3d54adf740a7a8e1b7670528d4d39f94ee7ecfa` (lineage implementation); final test head `912299518371d75d8e514a26ea845ad4da255e02`
**Base:** `phase-0/task-0017-quality-measures-reconciled` at `0a6c367742b6c6d100835beffac28068af5ead56`
**Reconciled base:** `phase-0/task-0017-quality-measures-reconciled` at `0a6c367742b6c6d100835beffac28068af5ead56`

## Result

A new Survey & Deficiency Summary page is available through Streamlit's built-in multipage discovery of the pages/ directory. It exposes the inspection-cycle and health-deficiency summary fields already retained in the accepted P0 Provider Information record for CCN `525554`.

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

- `src/snf_quality_intelligence/survey_deficiency_data.py`: strict read-only provider row loader; required schema and dataset ID validation; JSON object validation; exactly-one-provider guard; source values returned without numeric conversion. Optional existing `lineage` JSON and `source_record_sha256` are returned when present.
- `pages/3_Survey_Deficiencies.py`: cycle 1, cycle 2/3, and three-year summary tables; processing date distinguished from survey date; summary-only disclosure; restrained source-lineage expander for Bronze snapshot, page, record index, and source-record hash.
- `app.py`: unchanged; Streamlit's built-in pages/ discovery exposes the page without custom navigation wiring.
- `tests/unit/test_survey_deficiency_data.py`: schema, source identity, duplicate, malformed/non-object JSON, missing/null/blank/zero state and read-only hash tests.
- `tests/unit/test_survey_deficiencies_app.py`: page configuration, successful rendering, cycle scope caveats, error handling and value-state presentation.

No new dependency, CMS source acquisition, schema, ETL, database, benchmark crosswalk, cache, custom component, CSS, or React frontend was added. UX polish remains deferred by owner direction.

## Automated verification

GitHub Actions [run 49066396803](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49066396803) passed on final head `912299518371d75d8e514a26ea845ad4da255e02`:

- Python 3.12.16
- `uv sync --dev`: succeeded
- `uv run pytest`: **252 passed in 6.67 seconds**
- `uv run ruff check .`: **All checks passed**

No dependency declaration or lockfile change is part of TASK-0018.

A local `git diff --check` was not run because implementation used the GitHub repository connector rather than a local worktree. The synthetic DuckDB test verifies that the loader does not modify its fixture database.

## Data integrity and limitations

- The loader requires exactly one provider row for the target CCN, and source dataset ID `4pq5-n9py`. It reads optional `lineage` and `source_record_sha256` columns only when they exist; absence remains non-fatal.
- It opens DuckDB in read-only mode and closes the connection in `finally`.
- Source field values remain raw. Missing keys, explicit nulls, blank strings and numeric zero are separate states. Zero is never converted to missing.
- The accepted external TASK-0014 database was not mounted in this execution. Its live before/after hash, retained lineage values, and actual Bethel values were not re-measured.
- Live Codespaces rendering, page navigation, keyboard and responsive viewport checks remain unverified.
- The page does not calculate totals, changes, severity, rankings, compliance conclusions, forecasts or recommendations.
- No PHI or resident-level data was accessed.

## Governance

- This reconciled branch is intended to target `phase-0/task-0017-quality-measures-reconciled`. The original PR #6 remains unchanged and draft; owner acceptance remains separate.
- No merge, deployment, main-branch change or change to the existing accepted data artifacts occurred.
- Technical CI completion does not constitute owner acceptance.

## Owner live-verification and acceptance addendum — 2026-12-13

The earlier execution-time statements above that live verification and owner acceptance remained open are historical and are superseded by this addendum.

### Codespaces verification supplied by the repository owner

On the reconciled TASK-0018 branch, the owner ran:

- `uv lock --check` — passed.
- `uv run pytest -q` — **252 passed in 14.47 seconds**.
- `uv run ruff check .` — all checks passed.
- `git diff --check` — passed.
- `uv run streamlit run app.py` — Streamlit server started successfully; owner stopped it normally with Ctrl-C.
- `sha256sum "$SNF_QUALITY_DATABASE"` before and after the application session — both returned `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead` for the accepted TASK-0014 trend database.

The owner confirmed that the live Survey Deficiencies page displayed the reviewed CMS values and that the Source lineage expander displayed. The reviewed states included present values, blank footnote, and missing Cycle 2/3 fields. Missing combined-period values were not interpreted as zero or as evidence of no deficiencies. This remains an aggregate Provider Information summary, not a citation-level deficiency register.

### Owner acceptance

**Owner acceptance: ACCEPTED — 2026-12-13.** The owner explicitly accepted TASK-0018 after confirming the live display and source-lineage expander. This closes TASK-0018 only. It does not authorize merging PR #11, merging to `main`, deployment, new CMS source acquisition, predictive development, or expansion of task scope.

### Final evidence status

| Verification | Result |
|---|---|
| CI on final implementation head | 252 tests and Ruff passed |
| Owner Codespaces test suite | 252 tests passed |
| Lockfile | `uv lock --check` passed |
| Diff whitespace check | Passed |
| Streamlit startup | Successful |
| CMS values and value-state distinctions | Owner confirmed |
| Source-lineage expander | Owner confirmed displayed |
| TASK-0014 database before/after SHA-256 | Identical; hash recorded above |
| Owner acceptance | Accepted |

PR #11 remains open and unmerged. The owner has not authorized a merge or deployment.
