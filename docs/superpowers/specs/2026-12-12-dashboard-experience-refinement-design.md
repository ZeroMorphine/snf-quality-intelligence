# Dashboard Experience Refinement — Design

**Status:** Owner-directed implementation; proceed independently on 2026-12-12.
**Repository:** `ZeroMorphine/snf-quality-intelligence`
**Base:** `phase-0/task-0017-quality-measures` at `b3dd2afc3c87c51808b7122284b1bbf0315fa2d4`
**Facility:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)

## 1. Intent

Turn the existing functional Streamlit prototype into a coherent, readable healthcare quality-intelligence experience. The current recording shows that navigation consumes too much width, the entry page is titled “app,” measure options are difficult to scan, the quality table is too wide, and the benchmark values retained by TASK-0013 are not exposed in the interface.

The objective is not decorative styling. It is to make the existing source facts easier to find, interpret, and review while keeping every analytical limitation visible.

## 2. Goals

- Replace legacy automatic page discovery with clearly named native Streamlit navigation at the top of the application.
- Improve the Executive Overview's hierarchy: facility identity, independent CMS ratings, source/history coverage, benchmark status, data-quality limitations, and concise provenance.
- Improve Facility Profile readability without inventing provider characteristics or combining star ratings.
- Improve Quality Measures filter labels, chart readability, and table density; keep source and grain semantics unchanged.
- Display the existing facility, Wisconsin, and U.S. values for the selected measure when TASK-0013 marks the row `context_only`. Show the facility reporting period and benchmark processing date separately, with the stored rationale.
- Show a suppressed measure as suppressed with its reason and no numeric values.
- Show a facility-minus-benchmark delta only if the stored row's status is `comparable`; no delta is allowed for `context_only` or `suppressed`.
- Add a neutral evidence-review section that exposes missing, unresolved, duplicate, footnoted, overlapping, or specification-boundary records and gives source-review prompts without assigning risk or performance labels.
- Keep all pages usable across narrow, tablet, laptop, and desktop widths.

## 3. Non-goals and anti-goals

- No new CMS source, source capture, data transformation, database, table, schema, cache, or generated artifact.
- No change to accepted TASK-0014 or TASK-0013 database content or hashes.
- No fabricated, inferred, ranked, normalized, or temporally aligned benchmark.
- No percentage-point or rate delta for a context-only row.
- No forecast, deterioration/improvement label, risk score, threshold, causal/compliance conclusion, or automatic operational recommendation.
- No staffing comparison, survey/deficiency analytics, resident-level analysis, PHI, private facility data, or new facility. TASK-0018/0019 remain separately scoped.
- No React, third-party component library, custom CSS, new dependency, or hosted asset.

## 4. Verified source state and benchmark rule

The accepted TASK-0013 crosswalk contains 21 measure mappings: 20 `context_only`, one `suppressed`, and zero `comparable`. The context-only rows retain numeric values for the facility, Wisconsin, and U.S. geographies. The CMS State US Averages publication has a processing date but does not publish the measure reporting period or specification needed to establish temporal equivalence with the facility record.

Accordingly, the UI may display the three source values side-by-side as **separate context values**, with the P0 published period and P1 processing date explicitly visible. It must not call them a direct comparison, calculate a delta, or color/order values to imply better or worse performance. The suppressed measure must expose no numeric value. These rules come from the accepted TASK-0013 crosswalk and evidence:
- `config/benchmark_crosswalk.json`
- `docs/superpowers/specs/2026-12-12-task-0013-state-us-benchmarks-design.md`
- `docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md`

## 5. Approaches considered

### A. Native Streamlit navigation and native page components — selected

Use `st.Page` and `st.navigation(position="top")` in `app.py`, retaining the current page scripts and theme. Refine the page composition with Streamlit metrics, containers, captions, alerts, ECharts, and dataframes. Extend the existing read-only dashboard query module to expose the accepted benchmark table with strict disposition validation.

**Why selected:** the project already uses Streamlit 1.68.0 (dependency floor 1.67), and Streamlit's native navigation is the current multipage mechanism. It fixes the “app” page label and frees horizontal space without new dependencies or a frontend rewrite.

### B. Add a third-party theme or component package — rejected

This adds another dependency and another interaction contract without resolving the underlying data semantics or needing capabilities not already available in Streamlit.

### C. Keep the current page structure and apply small cosmetic changes — rejected

This would leave the default navigation, clipped filters, dense table, and hidden benchmark values largely unchanged. It would not address the problems visible in the recording.

## 6. Page design

### Application navigation

- Top navigation labels: **Executive Overview**, **Facility Profile**, **Quality Measures**.
- Root `app.py` remains the launch entrypoint and router.
- The current Executive Overview remains the default page.
- Use only native Streamlit navigation and the existing light theme.

### Executive Overview

1. Facility identity and location, with CCN and certified beds.
2. Four distinct CMS rating metrics, retaining the owner-requested `Star: {value}` display.
3. Compact source coverage and observation-grain history.
4. Benchmark disposition summary: context-only, suppressed, comparable, plus a clear link to selected-measure context on Quality Measures.
5. Data integrity and temporal caveats in a compact section; detailed hashes, run metadata, and archive lineage remain in an expander.

### Facility Profile

1. One facility identity section with verified address, CCN, and certified beds.
2. Four independently displayed CMS rating fields.
3. Source coverage and processing dates.
4. A short explanation of what the profile does and does not represent.

### Quality Measures

1. A compact, two-row filter layout: source/measure, then resident type/grain.
2. Shortened measure option labels; full source description remains visible after selection.
3. A clear measure/grain heading and compact observation summary.
4. Existing grain-specific chart semantics, with readable axes and zoom only where history warrants it.
5. A reduced-width observation table containing the columns needed for first review; detailed lineage remains available separately.
6. A **Wisconsin & U.S. context** section for the selected measure:
   - Context-only: facility, WI, and U.S. values shown separately with their respective dates/periods; no deltas or ranking.
   - Suppressed: no numeric values; show the suppression reason.
   - Comparable: only then show the approved signed deltas and units.
   - No mapping: state that the selected measure has no approved benchmark mapping.
7. A neutral **Evidence review** section that surfaces the selected rows' missing/unresolved/duplicate/footnote/overlap/specification states and prompts review of source definition, reporting window, and provenance. It does not assess clinical quality or infer deterioration.

## 7. Data-access contract

Add `load_benchmark_context(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]` to `src/snf_quality_intelligence/dashboard_data.py`.

The loader must:
- Open the explicitly supplied TASK-0014 DuckDB database in `read_only=True` mode and close the connection in all cases.
- Validate the `benchmark_comparisons` and `benchmark_run_metadata` columns required by the display contract.
- Require one valid TASK-0013 run for CCN `525554`, dataset `xcdc-v8bm`, and `p0_table_invariance_verified = true`.
- Reconcile metadata disposition counts against actual table rows.
- Reject unknown family/status values, duplicate family/measure/resident keys, context-only deltas, missing context-only source values, and numeric values on suppressed rows.
- Return raw stored strings, stored rationale, source dates/periods, status counts, and run provenance. Formatting is presentation-only.

No SQL is added to Streamlit page scripts.

## 8. Accessibility and responsive requirements

- Use native controls with visible labels and meaningful tooltips/help text.
- Keep keyboard-operable filters and native page navigation.
- Never communicate status through color alone.
- Keep headings in logical order and use concise labels.
- Reflow metric/filter sections for narrow widths; tables may scroll within their own container.
- Verify 320px, 768px, 1024px, and 1440px viewports when a live browser is available.
- Preserve informative error and empty states.

## 9. Acceptance criteria

1. Sidebar no longer consumes the primary content width; navigation displays the three explicit page names.
2. Executive Overview, Facility Profile, and Quality Measures have a consistent hierarchy and labels.
3. CMS ratings remain separate and continue to render as `Star: {value}` / `Star: Not available`.
4. Quality Measure options are scannable and the full measure description remains available in the selected view.
5. The selected measure's context-only values display facility, WI, and U.S. values plus the distinct periods/dates and stored rationale.
6. A context-only or suppressed row never displays a delta; suppressed rows display no numeric values.
7. The observation table no longer requires the user to scan the full provenance payload as its first view.
8. The evidence-review section describes source/data limitations without risk, deterioration, compliance, or causal claims.
9. Read-only loader tests cover correct values, disposition enforcement, metadata mismatch, missing schema, and database hash invariance.
10. AppTests cover navigation/default page, selected-measure context states, concise measure labels, and evidence-review rendering.
11. `uv lock --check`, focused tests, full `uv run pytest -q`, `uv run ruff check .`, and `git diff --check` pass in CI or a local environment.
12. Accepted database files and existing task branches are not modified; no merge, deployment, dependency addition, source acquisition, or unrelated task is included.

## 10. References

- `README.md` and `AGENTS.md`.
- TASK-0013 benchmark design/evidence cited above.
- TASK-0015 Executive Overview design.
- TASK-0016 Facility Profile and visual foundation design.
- TASK-0017 Quality Measures design.
- Streamlit navigation API: https://docs.streamlit.io/develop/api-reference/navigation/st.navigation
- Streamlit page API: https://docs.streamlit.io/develop/api-reference/navigation/st.page
- Streamlit multipage app guidance: https://docs.streamlit.io/develop/concepts/multipage-apps/overview
