# TASK-0017 — Interactive Quality Measures Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a clear, interactive, source-faithful Quality Measures Explorer that lets a reviewer inspect measure history without allowing chart interactions to distort or obscure the data.

**Architecture:** A focused read-only module loads the small set of canonical TASK-0014 observations and their stored provenance for CCN `525554`. The Streamlit page supplies compact filters and one primary ECharts visualization per selected source/grain, with single-point selection driving a detail panel and an always-visible supporting table.

**Tech Stack:** Python 3.12+, uv, Streamlit >=1.67,<2, bundled Apache ECharts 6.1, DuckDB (read-only), pytest/AppTest, Ruff. No separate chart library or frontend dependency.

**Spec:** `docs/superpowers/specs/2026-12-12-task-0017-quality-measures-design.md`

**Current implementation status — 2026-12-12:** Tasks 1–3 are implemented on `phase-0/task-0017-quality-measures-reconciled`, directly above TASK-0016 commit `ef1e031b4489042a565f09964cf27ff8527645f8`. GitHub Actions run [49039898561](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49039898561) passed all 234 tests and Ruff on commit `cc5c0d507a5eba3c8a39674f3468952da9020bc7`. The Streamlit 1.67 minimum and matching `uv.lock` are retained for bundled `st.echarts_chart`; the prior owner-confirmed `uv lock --check` remains applicable. Live Codespaces/browser verification, keyboard/responsive checks, and post-session database hash confirmation remain open. The prior PR #4 is left unchanged; this branch is the clean integration candidate. No owner acceptance or merge is implied.

## Global Constraints

- Use only the explicitly configured accepted TASK-0014 DuckDB derivative and target CCN `525554`.
- Use canonical rows from `measure_trend_observations` as chart/observation records; publication versions are lineage, not independent observations.
- Keep MDS and Medicare claims as separate source families.
- Keep `mds_quarter`, `mds_four_quarter_window`, `mds_annual_period`, and `claims_reporting_period` distinct.
- Open DuckDB with `read_only=True`, close every connection, and do not mutate database artifacts.
- Preserve missing, blank, footnoted, ambiguous, and conflicting observation states; never convert them to zero.
- Only plot finite numeric values from records that are both `resolution_status = 'resolved'` and `value_state = 'present'`.
- MDS quarterly lines are separated by specification segment and must not bridge gaps or boundaries.
- Four-quarter MDS windows, annual MDS observations, and claims reporting windows use point-based charts, not connected lines or period deltas.
- No smoothing, interpolation, extrapolation, regression/trendline, benchmark lines, rankings, deterioration/improvement labels, thresholds, forecasts, probabilities, or aggregate risk score.
- The page remains human-directed and accessible; chart interaction is optional enhancement, not the only way to inspect values.
- Do not add Plotly, pyecharts, standalone ECharts, React, custom components, cache, service, ETL, or schema changes.
- Set chart `alt` text and retain a readable synchronized table with exact period, value, footnote, status, and lineage.

## Review Focus

- Unknown observation grain or source family: fail closed with a clear error, do not silently omit future records.
- Numeric parsing failure, NaN, infinity, null, or unresolved value: exclude from plotted points but retain in the table/status counts. A resolved, present numeric value with a footnote remains eligible and visibly annotated.
- MDS specification segment transition or missing quarter: create a visible gap and never connect across the discontinuity.
- Claims period overlap: keep exact reporting-period range and explicitly state the periods are overlapping/non-independent; no delta.
- Stale chart selection after filters change: validate selected index against the current filtered plotted-row collection before showing detail.

---

### Task 1: Read-only canonical observation access

**Files:**
- Create: `src/snf_quality_intelligence/measure_explorer_data.py`
- Create: `tests/unit/test_measure_explorer_data.py`

**Interfaces:**
- Produces: `load_measure_explorer(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]`.
- Return contract: `{"observations": list[dict[str, Any]], "run_metadata": dict[str, Any]}`. Observation fields include family, measure identity, resident type, grain, exact period, specification segment/status, reconciliation/value status, MDS/claims canonical values, footnote, overlaps, and parsed source-vintage/file/hash/row-number lineage.

- [x] **Step 1: Build a synthetic DuckDB fixture and write failing tests.** Cover one row for each grain, multiple measures/families, multiple resident types, resolved/missing/conflicting states, footnotes, specification segments, claims overlaps, JSON lineage, and run metadata.
- [x] **Step 2: Run focused tests and confirm RED** because the new loader does not exist.
- [x] **Step 3: Implement the smallest read-only loader.** Validate the canonical observation/run-metadata table columns and exactly one passed TASK-0014 run for the target CCN; require source-table invariance and equal source hashes. Select only required canonical columns; parse the JSON lineage arrays. Reject unknown families/grains and malformed lineage JSON.
- [x] **Step 4: Test missing database/schema/provider metadata and read-only immutability.** Hash the synthetic DB before and after the loader; they must match.
- [x] **Step 5: Run the focused module tests and Ruff.** Expected: all test cases pass.
- [x] **Step 6: Commit only the loader and its tests.**

### Task 2: Filter, status, and chart-data preparation

**Files:**
- Modify: `src/snf_quality_intelligence/measure_explorer_data.py`
- Create: `tests/unit/test_measure_explorer_charts.py`

**Interfaces:**
- Produces: small pure helpers for numeric eligibility and chart preparation, with stable observation-row identity through filtered/sorted chart data.
- Numeric eligibility is a finite numeric score + resolved status + present value state. Footnotes are annotations, not filters: a resolved/present numeric value with a non-empty footnote remains plotted and the footnote stays visible in hover/detail/table. Use MDS `canonical_score`; use claims `canonical_adjusted_score` as the primary plotted value.

- [x] **Step 1: Write failing tests for chart preparation.** Test no numeric point for blank/null/non-numeric/infinite or unresolved/conflicting rows; prove a resolved numeric row with a non-empty footnote remains plotted and annotated; prove every excluded record remains in the filtered table; test order, identity, and no line-connection across gaps/specification segments.
- [x] **Step 2: Run tests and confirm RED.**
- [x] **Step 3: Implement minimal pure helpers.** Parse numeric values with `Decimal` (reject non-finite); return the same source rows for table/detail use; for quarter lines, build ordered categories with null placeholders for missing periods and separate line series by specification segment. Null placeholders represent missing chart positions only, never synthetic observations.
- [x] **Step 4: Run focused tests and confirm GREEN.** Expected: all eligibility, gap, segment, and row-identity assertions pass.
- [x] **Step 5: Commit the pure helpers and tests.**

### Task 3: Interactive Quality Measures page

**Files:**
- Create: `pages/2_Quality_Measures.py`
- Create: `tests/unit/test_quality_measures_app.py`

**Interfaces:**
- Consumes: `load_measure_explorer()` and the pure chart-preparation helpers from Tasks 1–2.
- Produces: filters, one source/grain-appropriate ECharts view, selected-point details, status summary, and supporting table.

- [x] **Step 1: Write AppTest coverage.** Test missing database configuration, actionable data errors, rendered filters based only on available values, source/grain isolation, appropriate line/scatter selection, footnote/overlap warnings, empty data state, accessible chart description, and detail/table availability without a selection.
- [x] **Step 2: Run the new AppTest and confirm RED** because the page does not exist.
- [x] **Step 3: Implement compact filters.** Keep source family and measure as the primary selectors; place resident type and valid grain in a compact refinement row. Use stable, human-readable labels with code/description visible. Default to MDS with a deterministic, disclosed available selection; never rank or imply importance. Stack controls on narrow screens.
- [x] **Step 4: Implement the chart.** Use `st.echarts_chart` with `theme="streamlit"`, `on_select="rerun"`, and a stable key. Enable single-point selection. Show a zoom slider only when the selected history has more than 12 categories; do not capture the mouse wheel for inside zoom, which can interfere with normal page scrolling. Use readable axes, human-readable tooltip dimensions, and `alt` descriptions. No JavaScript callbacks or custom components.
- [x] **Step 5: Implement grain-specific display.** MDS quarters use a line with one series per specification segment and explicit null gaps. Four-quarter MDS, annual MDS, and claims use unconnected scatter points with exact period labels. Never combine families or grains.
- [x] **Step 6: Implement selected-point details and the always-visible filtered table.** Configure `selectedMode="single"`. Maintain a series-index-to-plotted-row mapping because ECharts selection indices are series-local; validate each selected index against the current filtered series before showing details, and reset/ignore stale selections after filter changes. The table includes exact period, raw reported score, footnote, value/resolution state, specification segment, overlap details, and source lineage.
- [x] **Step 7: Keep the primary experience calm.** Show essential caveats adjacent to the chart; put detailed provenance and technical notes in an expander. Avoid multiple competing charts, excessive controls, or a toolbar full of optional features.
- [x] **Step 8: Run the focused AppTest and Ruff.** Expected: page renders with fixture-backed data, chart options match selected grain, selection details render, and no console/Streamlit exceptions occur.
- [x] **Step 9: Commit only the page and its tests.**

### Task 4: Integrated verification and evidence

**Files:**
- Modify: `docs/superpowers/plans/2026-12-12-task-0017-quality-measures.md`
- Create: `docs/superpowers/evidence/2026-12-12-task-0017-quality-measures.md`
- Update only after verification: `README.md`, `AGENTS.md`, `tasks/plan.md`, `tasks/todo.md`, `docs/architecture.md`

- [x] **Step 1: Raise the Streamlit dependency floor to `streamlit>=1.67,<2` only when the page implementation is ready.** Regenerate `uv.lock`; the owner previously confirmed `uv lock --check` after this update.
- [ ] **Step 2: Run focused tests, the full `uv run pytest -q` suite, `uv run ruff check .`, and `git diff --check`.**
- [ ] **Step 3: Live-test against the accepted TASK-0014 DuckDB derivative in Codespaces.** Inspect MDS quarter, MDS four-quarter, annual MDS, and claims views where available. Verify source and grain filters, hover tooltips, zoom, selected-point details, table synchronization, and no data artifact mutation.
- [ ] **Step 4: Test keyboard usage and widths 320px, 768px, 1024px, and 1440px.** The chart must enhance exploration, not obscure default readability; table access must not depend on chart interaction.
- [x] **Step 5: Record exact automated test and CI results, and explicitly separate them from the still-pending live artifact/browser validation.**
- [ ] **Step 6: Update repository status docs only after technical verification.** TASK-0017 owner acceptance, future task authorization, and merging remain separate gates.

---

## UX acceptance checklist

- The page is useful before the reviewer touches any chart control.
- The selected measure and reporting grain are always visible.
- Controls are compact, labeled, and context-aware; invalid filter combinations cannot be selected.
- The chart is the visual focus, with a short explanation of what it can and cannot show; zoom controls appear only when the history warrants them.
- Hover and point selection reveal detail; the always-visible table remains the authoritative accessible view.
- Zoom controls appear only when there is enough history to justify them.
- No chart animation, color, connected line, or interaction implies improvement, deterioration, risk, or prediction.
