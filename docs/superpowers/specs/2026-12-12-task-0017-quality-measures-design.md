# TASK-0017 — Interactive Quality Measures Explorer

**Status:** Owner-approved for implementation on 2026-12-12.
**Repository:** `ZeroMorphine/snf-quality-intelligence`
**Base:** TASK-0015 Executive Overview branch, `9372bde8ee37e1618ff1f0f72d0e641db1def743`
**Target facility:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)

## 1. Intent

Add an interactive Quality Measures page that lets a human reviewer explore the accepted TASK-0014 measure observations by source family, measure, resident type, and observation grain. Replace the current overview's simple observation-count chart as the project's primary analytical experience with source-faithful measure-level exploration on a dedicated page.

This is descriptive analytics only. The page must help users inspect what CMS published and how the project reconciled it, without inventing continuity, comparability, deterioration, or predictive meaning.

## 2. Goals

- Provide filters for source family, measure, resident type, and supported observation grain.
- Show source-derived values with exact reporting periods, footnotes/value states, resolution status, specification segment, and publication provenance.
- Use interactive zoom, hover tooltips, and point/region selection where supported.
- Keep chart and supporting table synchronized to the active filters and selection.
- Retain MDS/claims separation and distinct chart semantics for quarterly, four-quarter, annual, and claims observations.
- Expose non-plotted observations and their reason for exclusion; never silently drop missing, unresolved, conflicting, or ambiguous records.
- Keep all data loading in a read-only data-access module rather than embedding SQL in the page.

## 3. Current data contract

The only approved data source is the explicitly configured TASK-0014 DuckDB derivative referenced by `SNF_QUALITY_DATABASE`, targeting CCN `525554`.

The canonical table `measure_trend_observations` contains the fields required for exploration, including:

- Identity: `source_family`, `ccn`, `measure_code`, `measure_description`, `resident_type`.
- Period: `observation_grain`, `observation_period_label`, `period_start`, `period_end`.
- Specification: `specification_reference`, `specification_version`, `specification_segment`, `specification_boundary_status`.
- Reconciliation: `resolution_status`, `value_state`, `occurrence_count`, `within_publication_duplicate`, `has_cross_publication_conflict`, `quarter_value_state`.
- Measure values: `canonical_score` for MDS; `canonical_adjusted_score`, `canonical_observed_score`, and `canonical_expected_score` for claims.
- Lineage: `version_ids_json`, `source_vintages_json`, `archive_hashes_json`, `source_files_json`, `source_row_numbers_json`, and `overlapping_period_labels_json`.

The `measure_observation_versions` table may be read for details linked to the selected canonical observation. It is not a second source of independent measure points. Do not use raw publication versions as chart observations.

The initial live artifact contains 151 canonical observations: 90 MDS quarters, 45 MDS four-quarter windows, four MDS annual periods, and 12 claims reporting periods. Those counts are context for the currently accepted artifact, not hardcoded chart values or promises about future snapshots.

## 4. Approaches considered

### A. Streamlit-bundled Apache ECharts — selected

Use Streamlit's `st.echarts_chart` for the interactive visualization, with ECharts JSON-compatible options and existing Streamlit controls for filters. Use `dataZoom`, tooltips, and point/brush selection as appropriate. Keep a native Streamlit data table beside/below the chart for accessible detail and source inspection.

**Why selected:** Streamlit 1.64 introduced `st.echarts_chart`; the project's current lock resolves Streamlit 1.68.0. ECharts is bundled with Streamlit, so this avoids a separate chart dependency and provides the zoom/selection interaction requested.

### B. Altair/Vega-Lite — viable fallback, not selected for the primary chart

Altair is available in the Streamlit stack and supports interactive selections and linked views. It is a good fit for compact 2D charts, but the requested in-chart zoom slider/toolbox and richer chart interaction are more directly supported by ECharts.

### C. Plotly or custom frontend component — rejected

Plotly would introduce a separate package for standard 2D charts that Streamlit now recommends rendering with its built-in ECharts/Vega options. A custom React component would conflict with the MVP's no-React/no-custom-frontend boundary and increase maintenance cost.

## 5. User experience

The page inherits TASK-0016's shared theme and navigation. The user explores one source family and one measure at a time to avoid mixing incompatible values or scales.

Owner-directed readability refinements:

- Display measure labels without the `long-stay` or `short-stay` qualifier. The resident-type selector remains the explicit qualifier, and the unmodified CMS description stays in the source record and chart tooltip for traceability.
- Across the Executive Overview and Facility Profile, render each independent CMS rating as `Star: {value}`; missing values use `Star: Not available`. Do not combine ratings into a composite.
- Continue using TASK-0016's shared light theme and native Streamlit components. A Figma-specific implementation is not a dependency or a gate for this screen.

Proposed control sequence:

1. **Source family:** MDS or Medicare claims.
2. **Measure:** a measure code and its source description, restricted to the selected family.
3. **Resident type:** only the available values for the selected measure.
4. **Observation grain:** only grains valid for that family/measure.
5. **Chart interactions:** hover for exact values and provenance; zoom/pan to inspect periods; select points or brush a region; display the selected observation details and the corresponding rows in the support table.

MDS grain options remain distinct:
- `mds_quarter`
- `mds_four_quarter_window`
- `mds_annual_period`

Claims grain remains distinct:
- `claims_reporting_period`

Do not offer a combined MDS/claims series or combine observation grains in one chart. Do not assume every measure exists in every grain.

## 6. Chart semantics

Chart type and connection behavior depend on the selected observation grain:

| Source / grain | Display | Rules |
|---|---|---|
| MDS quarterly | Time-series line with points | Plot only resolved, present numeric canonical scores. Split into separate series by `specification_segment`; never connect points across segments or gaps. Footnotes remain visible in tooltips/table. |
| MDS four-quarter window | Individual points | Do not connect points or calculate sequential deltas; windows overlap and are not independent quarterly samples. Show exact four-quarter period labels. |
| MDS annual period | Individual points and/or compact table | Preserve annual grain and the footnote-28 unavailable-quarter state. Never manufacture Q1–Q4 values or interpolate missing years. |
| Claims reporting period | Individual points (not a connected line) | Show exact start/end period labels and overlap warnings. The accepted artifact's 12 claims observations all overlap; do not calculate period deltas or imply independence. |

Rules for all charts:

- Use `canonical_score` for MDS and `canonical_adjusted_score` as the primary claims value. Show claims observed/expected fields in details only unless a later measure-specific design justifies a separate visualization.
- Only records with `resolution_status = 'resolved'`, `value_state = 'present'`, and a valid finite numeric display value may contribute a plotted point.
- Unresolved conflicts, ambiguous duplicates, blank/missing scores, and other non-plotted rows must remain visible in a status/count summary and supporting table. Never convert them to zero.
- Footnotes are annotations, not hidden filtering criteria. Preserve and display the raw footnote code and the relevant value-state information.
- Do not calculate or display deterioration/improvement labels, risk thresholds, forecasts, confidence bands, aggregate facility scores, rankings, causal conclusions, or compliance claims.
- Do not draw benchmark lines or compare the facility to Wisconsin/U.S. where the accepted crosswalk has zero comparable mappings.
- Do not interpolate, smooth, extrapolate, or use regression/trendline overlays.
- A chart's title and axes must name the measure, score field, observation grain, and unit/scale when that unit is established by the source. Do not guess units.

## 7. Interaction and accessibility requirements

- Show an ECharts zoom slider only when the selected history contains more than 12 categories. Do not capture the mouse wheel for inside zoom, which can interfere with normal page scrolling.
- Hover tooltip containing measure, source family, resident type, exact period label/range, value, footnote, resolution state, and specification segment where applicable.
- Single-point selection using Streamlit's `on_select` interface; selection opens a concise detail section. Brush selection is intentionally omitted to keep the default interaction simple.
- A visible, filter-synchronized data table remains available even when no chart point is selected; chart interaction is optional and never the only way to access values.
- Provide a meaningful `alt` description for each chart. Do not rely on color or hover alone to convey a result.
- Use ECharts' JSON-compatible configuration only; custom JavaScript formatter callbacks and `renderItem` are unsupported by `st.echarts_chart` and are out of scope.
- Preserve keyboard navigation for Streamlit filters and selection controls. Provide table-based access to exact values and footnotes.
- Test responsive layouts at 320px, 768px, 1024px, and 1440px.

## 8. Data access and dependency boundaries

- Add a focused read-only query module for measure exploration, or extend the existing dashboard data layer only where that remains simpler and preserves clear responsibility. The presentation page must not contain SQL.
- Validate the required table and columns before rendering. Use parameterized values for CCN, measure, family, resident type, and grain filters.
- Query only the selected target CCN and the required observation/version fields. Keep the small initial dataset in memory; no cache, ETL, serving database, materialized view, or new table is justified.
- Continue using explicit `SNF_QUALITY_DATABASE`; do not scan for a latest artifact.
- Every connection uses `read_only=True`, closes after query completion, and does not expose a mutation API.
- Because `st.echarts_chart` was introduced in Streamlit 1.64 and its `on_select` selection event is documented from 1.67, update the supported dependency floor to `streamlit>=1.67,<2` when implementation is approved; current lock resolution is Streamlit 1.68.0. Regenerate and commit `uv.lock`. No standalone ECharts, Plotly, pyecharts, React, or other chart dependency is proposed.

## 9. Acceptance criteria

1. Filters are populated from the accepted database and never contain hardcoded measure values.
2. The selected family/measure/resident/grain combination returns only matching target-CCN observations.
3. MDS quarter lines are split at specification-segment boundaries and do not bridge missing periods.
4. Four-quarter windows, annual MDS, and claims reporting periods use point-based views and preserve exact reporting-period semantics.
5. Unresolved, conflicting, duplicate, and blank observations remain visible in summaries/tables but do not become numeric chart points.
6. Footnotes, claims overlaps, annual-quarter unavailability, and specification boundaries are displayed without loss of meaning.
7. Chart zoom, hover details, and selection-to-detail behavior work in the live browser preview.
8. A supporting table gives access to exact values and source lineage without requiring chart interaction.
9. The data layer passes synthetic DuckDB tests for filtering, schema validation, missingness, family/grain isolation, boundary handling, and read-only immutability.
10. Streamlit AppTests cover page rendering, filter choices, empty/error states, and chart options; browser verification checks console, selection, keyboard navigation, and responsive layout.
11. `uv lock --check`, full pytest, Ruff, and `git diff --check` pass.
12. No source ingestion, new CMS dataset, external database/schema change, prediction, benchmark comparison, deployment, or merge is included.

## 10. Implementation boundary

This document defines the proposed design only. No product code, dependency files, database, task registers, or runtime behavior are changed by this specification. After owner approval, a separate Superpowers implementation plan will define the file-level TDD sequence and verification commands. TASK-0016's visual foundation is a prerequisite for the intended shared page presentation, but its approval does not authorize TASK-0017 implementation by itself.

## 11. References

- Project product direction and guardrails: `README.md`.
- Engineering authority and local-first constraints: `AGENTS.md`.
- TASK-0014 canonical observation contract: `src/snf_quality_intelligence/measure_trends.py` and `src/snf_quality_intelligence/measure_trend_database.py`.
- TASK-0015 read-only access and live evidence: `src/snf_quality_intelligence/dashboard_data.py` and `docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md`.
- Streamlit ECharts API: https://docs.streamlit.io/develop/api-reference/charts/st.echarts_chart
- Streamlit chart selection and design guidance: https://docs.streamlit.io/develop/concepts/design/charts
- Streamlit 1.64 release notes (introduces `st.echarts_chart`): https://docs.streamlit.io/develop/quick-reference/release-notes/2026
- Streamlit 1.67 release notes (adds ECharts point/brush selection via `on_select`): https://docs.streamlit.io/develop/quick-reference/release-notes/2026
