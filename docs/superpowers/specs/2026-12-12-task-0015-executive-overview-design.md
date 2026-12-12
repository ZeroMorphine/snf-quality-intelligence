# TASK-0015 — Executive Overview Dashboard Design

**Status:** Owner-directed execution; Approach A selected on 2026-12-12.
**Repository:** `ZeroMorphine/snf-quality-intelligence`
**Target facility:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)

## 1. Intent

Build the first local Streamlit page: a facility-level executive overview that makes the accepted CMS data foundation understandable at a glance. It should show official CMS facility ratings, the scope and integrity of available source data, descriptive history coverage, benchmark mapping limitations, and source provenance.

The page is a transparent summary of source facts, not a clinical or regulatory assessment. It is intended to orient a human reviewer and direct them to the more detailed pages planned for later tasks.

## 2. Goals

- Display the provider identity and the four separately published CMS star-rating fields from `provider_information`.
- Summarize MDS and Medicare claims source-record coverage separately.
- Summarize TASK-0014 canonical observation coverage by observation grain, alongside publication-version counts; explicitly distinguish versions from observations.
- Show benchmark disposition counts from TASK-0013 without manufacturing facility-versus-benchmark deltas. The accepted crosswalk currently has 20 context-only, one suppressed, and zero comparable mappings.
- Display meaningful temporal/data caveats, including overlapping claims windows and annual MDS records whose quarter fields are unavailable under footnote 28.
- Expose the selected trend-run identifier, validation status, source database hash, configuration hashes, CMS archive vintages, and source processing dates in an expandable provenance section.
- Read the approved TASK-0014 DuckDB derivative directly and open it in DuckDB read-only mode.
- Fail with a useful message when the configured database is missing, invalid, unverified, or incomplete.

## 3. Proposed page

1. **Facility heading:** provider name, city/state, CCN, certified beds.
2. **CMS ratings:** four distinct metrics — Overall, Health Inspection, Quality Measures, and Staffing. Display source values without inventing a combined rating or facility risk score.
3. **Source coverage:** MDS row count, claims row count, trend source-version count, canonical observation count.
4. **History coverage:** small native Streamlit bar chart/table grouped by the four observed grains (MDS quarter, MDS four-quarter window, MDS annual period, claims reporting period). Preserve labels exactly.
5. **Benchmark context:** context-only, suppressed, and comparable mapping counts, with a clear note that no benchmark deltas are available.
6. **Data limitations:** claims overlap count and overlap references; annual-quarter-unavailable count; specification-boundary-crossing count; unresolved/conflict counts when nonzero.
7. **Provenance expander:** trend run id/time/status, source DB hash before/after, boundary/crosswalk hashes, and archive vintages/hashes.

Ratings, coverage, and source freshness are shown as separate concepts. Null, blank, suppressed, and unavailable values are rendered as “Not available” or their documented status; never as zero.

## 4. Approaches considered

### A. Direct, read-only DuckDB access — selected

The Streamlit page reads the accepted TASK-0014 DuckDB derivative through a small Python data-access module. SQL stays in that module; the presentation page formats the returned summary. The database is opened with `read_only=True` and is never mutated.

**Why selected:** this is the smallest implementation, reuses the accepted analytical tables, preserves a single source of truth, and avoids another ETL/cache artifact that would need lineage and validation.

### B. Build a dashboard-specific snapshot or serving database — rejected

This would duplicate data and require another build pipeline, schema, manifest, and freshness gate without a demonstrated query-performance need.

### C. Recompute source/measure logic inside Streamlit — rejected

This would duplicate the ingestion and analytical layers, risk changing temporal semantics, and make the UI responsible for business logic.

## 5. Data and implementation boundaries

- Database path is supplied explicitly through `SNF_QUALITY_DATABASE`; do not scan directories or silently select a “latest” run.
- Default target CCN is `525554`; provider identity and source data remain facility-level and public.
- The selected source is the accepted TASK-0014 trend derivative, which already contains the accepted TASK-0013 benchmark tables and the original analytical tables.
- Reuse the existing column/table contracts. Do not add or modify database tables, re-run source ingestion, or write to the database.
- Data access must validate the required tables/columns and TASK-0014 run metadata before returning dashboard data.
- Use Streamlit's native metrics, tables, and charts. Do not add Plotly, a frontend framework, API service, caching layer, or new data build.
- Keep source-family separation: MDS and Medicare claims must remain separate in labels and counts.
- Display official CMS rating fields independently; do not calculate an aggregate facility score.
- Do not label any measure as deteriorating, improving, high-risk, compliant, noncompliant, eligible for forecasting, or predicted.
- Do not calculate claims period deltas. Overlapping claims reporting periods are explicitly non-independent.
- Do not infer quarterly values for annual MDS footnote-28 records.
- No PHI, resident-level data, confidential records, credentials, or other facility datasets.

## 6. Non-goals

- Facility Profile, Quality Measures, Survey & Deficiency Intelligence, and Staffing & Benchmark Analytics pages (TASK-0016 through TASK-0019).
- Measure deterioration direction, thresholds, forecast eligibility, prediction, model evaluation, or aggregate risk scoring (TASK-0020 onward).
- Additional CMS source acquisition or new facilities.
- Benchmark-delta calculation, ranking, compliance inference, causal inference, or autonomous actions.
- Hosted database, remote deployment, microservices, distributed orchestration, or a separate dashboard-serving dataset.

## 7. Runtime and dependencies

- Python 3.12+, existing DuckDB dependency, uv, Streamlit, pytest, and Ruff.
- Add Streamlit only as the dependency required to render the page. Use its native charts and standard UI primitives.
- Launch locally after exporting the source-layout import path: `export PYTHONPATH="$PWD/src"`, then `SNF_QUALITY_DATABASE=/path/to/snf_quality_trends.duckdb uv run streamlit run app.py`. The repository intentionally keeps `[tool.uv] package = false`; do not change packaging merely to avoid this environment variable.
- The app is local-first; database path must be explicitly configured.

## 8. Acceptance criteria

1. App starts from the repository root when a valid `SNF_QUALITY_DATABASE` is configured.
2. All database access is read-only; the selected DuckDB file hash is unchanged after loading the page.
3. Provider identity and all four rating values are source-derived; missing values are not coerced to zero.
4. Source family counts, trend grain counts, and version/observation counts come from the selected database.
5. Benchmark mappings show their stored dispositions; no deltas are calculated when comparable mappings are zero.
6. Claims overlap and annual-quarter unavailability are clearly surfaced without synthesizing time-series observations.
7. Run and source provenance are visible and tied to `measure_trend_run_metadata`.
8. Missing file, invalid schema, missing provider, or failed run metadata produce an actionable error state rather than fabricated/partial metrics.
9. Unit tests exercise the read-only data layer and edge cases; full pytest and Ruff pass.
10. No schema, raw input, generated DuckDB, ingestion code, TASK-0014 implementation, or predictive behavior is changed.
