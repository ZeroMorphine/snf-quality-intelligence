# TASK-0014B — Measure Readiness Presentation Implementation Plan

**Branch:** `phase-0/task-0014b-measure-readiness-presentation`  
**Base:** `phase-0/task-0014a-measure-coverage-audit` at `a5019ad08eef9f34acb1f7ed51664d18d887dd63`  
**Draft PR:** [#22](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/22), stacked on PR #21  
**Status:** Original page version passed Codespaces startup, visual review, database hash comparison, tests and quality checks. DON-facing summary enhancement and AppTests pass final GitHub CI (#640: 325 tests and Ruff); fresh Codespaces review of the enhanced layout and formal owner acceptance remain pending.

## Goal and implementation decision

Present the existing TASK-0014A per-measure coverage audit in a fifth Streamlit page. Do not reimplement its query, coverage, lifecycle, or policy logic. The existing **Quality Measures** page continues to render the selectable source-value charts and observation lineage.

## Constraints

- Require the explicit `SNF_QUALITY_DATABASE`; do not scan for a “latest” file.
- Call the existing `audit_measure_coverage()` function; no SQL or analytical calculations in the new page.
- Keep all 21 measure rows, including zero-observation rows.
- Keep MDS quarter, rolling four-quarter, annual MDS, and claims reporting-period counts distinct.
- Display TASK-0020 gate states exactly as returned; do not modify owner approvals or forecast logic.
- Preserve all specification/lifecycle/risk-adjustment events, including multiple events on the same effective date.
- Show definition-consistent segments and risk-adjustment segments separately; coefficient recalibration is not a new measure reference.
- If the audit reports `database.unchanged == false`, show an error and suppress the matrix and metrics.
- No new facility-level CMS measure dataset acquisition/refresh, source transfer, accepted database mutation, schema change, dependency, cache, external data transfer, raw-data commit, deployment, or merge. Official CMS technical/reference manuals used as documentary evidence remain outside Git.
- Do not alter `pages/2_Quality_Measures.py`.

## Task 1 — TDD and page implementation

### Test-first evidence

- [x] Added synthetic AppTests before the page implementation.
- [x] Confirmed RED in GitHub Actions run [49142892263](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49142892263): the six initial readiness tests failed because the page did not yet exist; the existing test suite passed.
- [x] Implemented `pages/5_Measure_Readiness.py` and the initial six AppTests.
- [x] Corrected a test assertion to match the page’s accurate no-forecast-eligible message.
- [x] Added an explicit empty-timeline test and checked that the configured database path is passed to the audit function.
- [x] Added a fail-closed database-integrity check and regression test: if the audit reports a changed SHA-256, no metrics or dataframes render.
- [x] Tightened the timeline fixture so specification and lifecycle events share the same effective date, proving both event rows remain distinct.
- [x] Wrapped test lines to satisfy Ruff without changing the assertions.

### Page behavior

- [x] Requires explicit `SNF_QUALITY_DATABASE`; shows an actionable error when it is absent.
- [x] Uses the existing audit function as the sole source of counts, statuses, and dated timeline data.
- [x] Displays four explained summary metrics and a DON-facing at-a-glance table for all 21 measures.
- [x] Explains MDS, overlapping rolling windows, annual-only results, claims date ranges, definition-compatible quarterly runs, missing values, and the difference between descriptive display and forecast approval.
- [x] Keeps detailed audit counts and translated policy-gate fields available in a collapsed detail expander.
- [x] Displays the 21-row readiness matrix with native-grain counts, quarterly display state, descriptive segment metadata, and all policy-gate statuses.
- [x] Displays unmapped observation keys as a visible integrity warning.
- [x] Displays specification, lifecycle, and risk-adjustment timeline events without deduplicating same-date events.
- [x] Displays risk-adjustment segments and quarters crossing recalibration dates separately from definition-consistent segments.
- [x] Displays an explicit empty-timeline message.
- [x] Displays an actionable audit error instead of a Streamlit traceback for expected file/config/database failures.
- [x] Fails closed if the database SHA-256 check does not remain unchanged.
- [x] Leaves the existing Quality Measures charts and source-level observation explorer unchanged.

### AppTests

Nine synthetic AppTests cover:
1. Missing explicit database configuration.
2. All 21 policy rows and summary metrics, including a zero-observation row.
3. Native-grain separation and unchanged policy-gate fields.
4. Separate specification, lifecycle, and risk-adjustment events, including different event types and effective dates.
5. Unmapped observation key warning.
6. Audit error display without a traceback.
7. Empty timeline state.
8. Database hash change fails closed and hides results.
9. Leadership summary distinguishes quarterly, annual, claims, empty history, definition-split runs, and suppressed/forecast policy states.

The final GitHub Actions test run also exercises the prior audit, dashboard, explorer, eligibility, data, and project smoke tests.

## Task 2 — Ponytail, Data, and verification

### Ponytail review

- [x] Reused the existing audit contract rather than introducing a second query or coverage engine.
- [x] Reused Streamlit’s built-in multipage navigation.
- [x] Did not add a chart library, cache, dependency, reusable abstraction layer, or duplicate chart logic.
- [x] Kept data access out of the page; page helpers only flatten existing report fields for display.
- [x] Kept the implementation limited to one page and its AppTests.
- [x] No further obvious over-engineering was identified in the scoped page/test diff.

### Data integrity

- [x] Preserved quarterly, rolling, annual, and claims grains as separate columns.
- [x] Preserved the audit's policy fields and timeline values; no thresholds, history rules, forecast gates, or lifecycle configuration were changed.
- [x] The page uses the report's database hash result and refuses to display results if it is not unchanged.
- [x] No CMS data was fetched, no accepted DuckDB was written, and no data was transmitted to Hex or another external provider.

### Verification

- [x] GitHub Actions run [49143354228](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49143354228), Python 3.12.16: **324 passed in 12.17 seconds**; Ruff: **All checks passed**. This run covered the first eight-test version before the final test-only refinement proving same-date events.
- [x] GitHub Actions run [49143783961](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49143783961) verified the documentation-updated branch head `a40323edbf838478d72f6b2851dc26888e398ffa`: Python 3.12.16, 324 passed in 12.04 seconds, Ruff all checks passed.
- [x] Codespaces full suite on Python 3.12: **324 passed in 13.41 seconds**.
- [x] Streamlit app startup in Codespaces using the accepted external TASK-0014 database; Uvicorn started on port 8501 and was stopped cleanly. The pasted console output does not demonstrate browser navigation or visual verification of the matrix/timeline.
- [x] `uv lock --check` completed successfully (42 packages resolved; 40 checked during sync).
- [x] `git diff --check` completed with no output/errors.
- [x] Owner visually reviewed the initial technical-table version in Codespaces.
- [x] Record and compare the initial version's post-launch DuckDB SHA-256: it exactly matches the pre-launch hash `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`; accepted database unchanged.
- [x] Implement the DON-facing summary and plain-language interpretation guide; final CI run [#640](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49146227974) passed 325 tests and Ruff.
- [ ] Fresh Codespaces visual review of the DON-facing summary and detail expander.
- [ ] Representative DON/QAPI comprehension check for the reporting-grain and forecast-status explanations.
- [ ] Owner review and TASK-0014B acceptance.


Leadership-facing usability update (2026-12-13): the default page view now shows a concise summary of available history and forecast-policy state, with technical details behind an expander. Counts preserve source reporting grains; overlapping windows and claims ranges are called out as non-independent; annual measures remain annual; definition breaks are visible as separate runs. No thresholds, directions, policy fields, forecast logic, or underlying data changed. The updated layout still requires fresh Codespaces review and representative end-user comprehension testing.

Owner verification update (2026-12-13): the visual review and post-launch hash comparison above were confirmed directly by the user. Final original-page branch-head CI run [#632](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49144598267) passed 324 tests and Ruff. The subsequent leadership-summary branch-head CI [#640](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49146227974) passed 325 tests in 12.74 seconds and Ruff. The user also reinforced the leadership-usability standard: present technical details in language useful to DON, Administrator, and QAPI/clinical quality readers, clearly distinguishing data availability, comparability, descriptive chartability, policy status, and forecast eligibility.

Commands for the Codespaces live check:

```bash
git fetch origin
git switch phase-0/task-0014b-measure-readiness-presentation
git pull --ff-only
uv sync --dev --python 3.12
export PYTHONPATH=src
DB="/workspaces/snf-quality-intelligence-data/duckdb/task-0014-trends/20261212T184652.440074Z/snf_quality_trends.duckdb"
test -f "$DB"
sha256sum "$DB"
SNF_QUALITY_DATABASE="$DB" uv run streamlit run app.py
```

Then navigate to **Measure Readiness** in the Streamlit multipage sidebar and verify all 21 rows, the four native observation grains, policy gates, and dated timeline. Capture the database hash again after closing the app.

Full verification:

```bash
uv run --python 3.12 pytest -q
uv run --python 3.12 ruff check .
uv lock --check
git diff --check
```

## Review and owner gates

TASK-0014B remains a descriptive presentation task. TASK-0007 historical feasibility review and TASK-0020 direction/threshold/history approvals remain pending. TASK-0021 forecasting remains gated. PR #22 stays open/draft/unmerged, based on PR #21; no PR merge, `main` promotion, or deployment is authorized.
