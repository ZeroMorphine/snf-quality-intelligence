# TASK-0014B — Per-Measure Readiness and Specification Timeline

**Design status:** Implementation authorized under the owner's 2026-12-13 instruction to proceed with the descriptive presentation follow-up.  
**Repository:** `ZeroMorphine/snf-quality-intelligence`  
**Implementation branch:** `phase-0/task-0014b-measure-readiness-presentation`  
**Base:** TASK-0014A reviewed head `a5019ad08eef9f34acb1f7ed51664d18d887dd63`  
**Target:** Bethel Home — Miravida Living, CCN `525554`

## 1. Intent

Expose the completed TASK-0014A descriptive coverage audit as a human-readable dashboard page. The purpose is to make measure-specific history coverage, source grain, specification boundaries, lifecycle events, and unchanged forecast gates easy to inspect without implying that descriptive points are forecasts or deterioration signals.

The existing **Quality Measures** page already renders selectable measure-level values and charts. This task adds only the missing readiness matrix and dated timeline.

## 2. Goals

- Add a fifth Streamlit page, **Measure Readiness**, linked through Streamlit's existing page navigation.
- Display the audit summary from the existing read-only `audit_measure_coverage(database_path)` function.
- Include one readiness row for every configured `(source_family, measure_code, resident_type)` key, including zero-observation measures.
- Show native-grain counts in distinct columns: MDS quarters, rolling four-quarter windows, annual MDS periods, and claims reporting periods.
- Show descriptive quarter coverage, connected runs, longest consecutive run, definition-consistent segment count, risk-adjustment segment count, and quarters crossing recalibration dates.
- Display the existing TASK-0020 policy gate states without interpreting or changing them.
- Display the exact specification/lifecycle/risk-adjustment timeline emitted by the audit.
- Surface unmapped observation keys as a visible integrity warning.
- Direct users to the existing Quality Measures page for source values, selectable quarterly charts, annual/rolling points, claims-period points, and source lineage.

## 3. Non-goals

- No new facility-level CMS measure dataset discovery, acquisition, refresh, or transfer; official CMS technical/reference manuals may be inspected as documentary evidence and retained outside Git.
- No new database, table, schema, derivative, write operation, or source mutation.
- No change to TASK-0007 or TASK-0020 owner decisions or policy configuration.
- No deterioration or improvement labels, thresholds, significance claims, model fitting, forecast eligibility changes, confidence scores, or predictive output.
- No aggregate facility risk score or cross-measure aggregation of outcome values.
- No duplicate chart implementation, custom frontend, new dependency, caching layer, or new data abstraction.
- No commit of the accepted DuckDB file or generated audit JSON.

## 4. Approaches considered

### A. Add a dedicated fifth Streamlit page using the existing audit function — selected

Add `pages/5_Measure_Readiness.py`. It calls the existing `audit_measure_coverage()` read-only data function and renders its summary, 21-measure matrix, unmapped-key warnings, and timeline with native Streamlit metrics and tables. The existing Quality Measures page remains responsible for selectable charts and source-level observation detail.

**Why selected:** The existing audit already implements the policy crosswalk, observation-grain summaries, contiguous-quarter rules, and dated event mapping. Reusing it avoids a second calculation engine and leaves the existing explorer untouched.

### B. Refactor the existing Quality Measures page into tabs

This would put readiness and timeline beside the existing charts, but it would change a tested page and couple its chart workflow to the separate audit presentation. It adds regression risk without improving the core user journey because Streamlit already provides page navigation.

### C. Generate a separate report or dashboard artifact

This would create a second presentation surface and would not provide the integrated navigation expected of the existing Streamlit application. It also introduces another artifact lifecycle.

## 5. Data and display contract

The page requires the explicit `SNF_QUALITY_DATABASE` environment variable. It does not scan for a latest database. It calls `audit_measure_coverage()`, which opens the accepted TASK-0014 database read-only, validates table/schema/run metadata, hashes the database before and after reading, and returns the report contract.

### Summary metrics

- Configured policy measures.
- Measures with displayable quarterly points.
- Connected descriptive quarter segments.
- Forecast-eligible measures.

The fourth metric must be labeled as a policy-gate count, not inferred from chart coverage. If zero, show the explicit message that no measure is currently forecast-eligible.

### Readiness matrix

The matrix contains:
- Identity: source family, measure code, measure label, resident type.
- Native-grain coverage: observation total, MDS quarter observations, rolling four-quarter windows, annual MDS periods, claims reporting periods.
- Quarterly display: displayable points, connected descriptive runs, longest consecutive run, definition-consistent segments, risk-adjustment segments, quarters crossing recalibration dates, first and latest displayable quarter.
- Unchanged policy gates: forecast disposition, direction status, meaningful-change threshold status, history requirement status, chronological-validation status.

All 21 policy rows must be visible, including rows with zero observations or zero quarterly points. Do not collapse annual or claims measures into quarterly coverage. Keep measure-definition segments and risk-adjustment segments distinct: recalibration can change model coefficients without changing the measure reference. A line-segment count is a display condition only and must never be described as forecast readiness.

### Specification and lifecycle timeline

Show the report's `specification_timeline` in chronological order. Display effective date, measure code, event type, before/after references and versions where present, lifecycle status where present, and the source description. Retain multiple events for the same measure/date when the event types differ.

### Integrity warnings

If `summary.unmapped_observation_keys` is non-empty, show the exact keys and a warning that the report contains observation keys outside the configured crosswalk/policy set. Do not discard them from the warning or silently imply complete mapping.

## 6. Implementation calls

- Use the current Streamlit runtime and native `st.metric`, `st.dataframe`, `st.info`, `st.warning`, and `st.error` components.
- Put data access in the existing `measure_coverage_audit` module; do not add SQL to the page.
- Keep the page thin: small formatting helpers may convert nested report rows to flat table rows, but must not recompute coverage or eligibility.
- Do not cache the report in this slice. The accepted input is immutable by governance, but each page execution should still execute the report's before/after SHA-256 check rather than serving potentially stale cached results.
- Catch expected local data/config/database errors and show an actionable Streamlit error instead of a traceback.
- Use synthetic AppTests for all 21 rows, zero-observation measures, native-grain separation, policy-gate visibility, specification/lifecycle timeline rows, and error/empty states.

## 7. Acceptance criteria

1. The page loads only from the explicitly configured `SNF_QUALITY_DATABASE`.
2. The page uses `audit_measure_coverage()`; it introduces no new coverage calculations or SQL.
3. All 21 configured measures render, including zero-observation rows.
4. Quarterly, rolling-window, annual, and claims observation counts remain in distinct columns.
5. A single quarterly point remains distinguishable from a connected descriptive segment; no line or forecast is inferred by the page.
6. All five known 2026-01-01 definition boundaries and 2027 lifecycle/risk-adjustment events appear as separate timeline rows when present in the audit contract; risk-adjustment segments are displayed separately from definition-consistent segments.
7. All existing TASK-0020 gate states are displayed as returned; zero forecast eligibility is explicit.
8. Unmapped observation keys are visible and not silently discarded.
9. Missing environment configuration, invalid database/config, and empty timeline states display actionable/explicit messages.
10. AppTests cover the summary, full matrix, grain separation, gate states, multiple timeline events sharing the same effective date, unmapped keys, empty timeline, audit errors, and fail-closed behavior when the database hash changes.
11. Python 3.12 test suite, Ruff, `uv lock --check`, and `git diff --check` pass in CI/Codespaces.
12. The accepted database hash remains unchanged; no CMS refresh/acquisition, schema mutation, dependency, raw data commit, Hex transfer, deployment, or merge is included.

## 8. Owner and phase gates

This task is descriptive presentation only. TASK-0007 owner review and TASK-0020 direction/threshold/history approval remain pending. TASK-0021 forecasting remains gated. PR #21 remains open/draft/unmerged; this task is stacked on PR #21's branch and does not authorize merging either PR or promoting the stack to `main`.
