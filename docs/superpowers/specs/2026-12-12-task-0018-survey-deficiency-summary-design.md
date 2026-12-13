# TASK-0018 — Survey & Deficiency Summary Design

**Status:** Implementation scope derived from the repository roadmap and owner direction to proceed with remaining dashboard tasks; technical implementation may use only already accepted CMS artifacts.
**Date:** 2026-12-12
**Target:** Bethel Home — Miravida Living, CCN `525554`
**Base:** `phase-0/task-0017-quality-measures-reconciled` at `0a6c367742b6c6d100835beffac28068af5ead56`

## 1. Intent

Expose the health-inspection cycle summary fields already retained in the accepted P0 Provider Information record. Provide a transparent review surface for the survey dates, cycle-level health-deficiency counts, revisit fields, and CMS-published health-inspection scores.

This task does **not** acquire the P1 Survey Summary, Health Deficiencies, Fire Safety Deficiencies, Inspection Dates, or citation lookup datasets. It does not create citation-level intelligence. It uses the selected accepted TASK-0014 DuckDB derivative as a read-only store.

## 2. Source boundary

**Sole runtime source:** `provider_information` in the explicitly configured, accepted TASK-0014 DuckDB file referenced by `SNF_QUALITY_DATABASE`.

The P0 Silver transformation preserves source columns not yet promoted into first-class columns inside `provider_information.source_attributes` and `record_json`. This task reads only the exact Provider Information fields below from `source_attributes`; it does not transform or update the database.

Owner approval already exists for the four P0 source datasets. The current task does not expand acquisition or the P0 source contract. CMS documents Provider Information as one row per currently active nursing home, and describes the three-cycle survey summary fields within that provider row. See the [Provider Information catalog](https://data.cms.gov/provider-data/dataset/4pq5-n9py) and the October 2026 [CMS Consolidated Data Dictionary](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf).

## 3. Required field contract

All values are read from `source_attributes`, preserving exact source strings and missingness:

### Rating cycle 1 (most recent 12 months)

- `rating_cycle_1_standard_survey_health_date`
- `rating_cycle_1_standard_survey_footnote`
- `rating_cycle_1_total_number_of_health_deficiencies`
- `rating_cycle_1_number_of_standard_health_deficiencies`
- `rating_cycle_1_number_of_complaint_health_deficiencies`
- `rating_cycle_1_health_deficiency_score`
- `rating_cycle_1_number_of_health_revisits`
- `rating_cycle_1_health_revisit_score`
- `rating_cycle_1_total_health_score`

### Rating cycle 2/3 (13–36 months)

- `rating_cycle_2_standard_health_survey_date`
- `rating_cycle_2_standard_survey_footnote`
- `rating_cycle_2_3_total_number_of_health_deficiencies`
- `rating_cycle_2_number_of_standard_health_deficiencies`
- `rating_cycle_2_3_number_of_complaint_health_deficiencies`
- `rating_cycle_2_3_health_deficiency_score`
- `rating_cycle_2_3_number_of_health_revisits`
- `rating_cycle_2_3_health_revisit_score`
- `rating_cycle_2_3_total_health_score`

### Three-year summary context

- `total_weighted_health_survey_score`
- `number_of_citations_from_infection_control_inspections`

The CMS dictionary defines cycle 1's total deficiency count as most recent standard survey plus complaint and infection-control surveys in the most recent 12 months. The cycle 2/3 aggregate total covers the second most recent standard survey plus complaint and infection-control surveys from 13–36 months ago. The separate standard-deficiency field is cycle 2; there is no separate cycle-3 field in this Provider Information contract. The page must not relabel a cycle 2/3 aggregate as cycle 2 alone or invent a separate cycle 3 count.

## 4. Goals

- Load exactly one provider record for CCN `525554` from the configured DuckDB database in read-only mode.
- Verify the record identifies dataset `4pq5-n9py` and exposes a JSON-object `source_attributes` payload.
- Preserve raw values and distinguish absent keys, SQL/JSON null, blank values, and numeric zero.
- Present cycle 1, cycle 2/3, and three-year summary fields as separate sections.
- Display the CMS Provider Information processing date as a source-processing date, separately from the actual inspection survey dates.
- Show a visible data-scope statement: Provider Information summary only; not a complete survey register, citation list, severity analysis, or current compliance determination.
- Retain an accessible table-based view with exact CMS field labels, values, and value states.
- Rely on Streamlit's built-in discovery of pages/ without changing root app.py or the default Executive Overview entry point.

## 5. Non-goals

- No new CMS source acquisition or raw CMS snapshot.
- No change to the four P0 source contracts, P0 Bronze/Silver data, DuckDB schemas, accepted external database, Task13 crosswalk, or Task14 trend outputs.
- No citation-level fields such as tag number, scope/severity, correction status, or inspection-by-inspection records.
- No fire-safety conclusions; the chosen contract is the Provider Information health-inspection summary field set.
- No derived survey severity, weighted score recalculation, trend, ranking, peer comparison, risk label, compliance conclusion, causal claim, or operational recommendation.
- No new dependencies, custom frontend, CSS, cache, ETL, or API.
- No visual redesign milestone; top-tier UX polish remains deferred.

## 6. Data access contract

Create `src/snf_quality_intelligence/survey_deficiency_data.py`:

`load_survey_deficiency_summary(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]`

The loader must:
- Require an existing path and non-empty string CCN.
- Connect with DuckDB `read_only=True`; close in a `finally` block.
- Validate required `provider_information` columns: `ccn`, `provider_name`, `source_dataset_id`, `source_processing_date`, and `source_attributes`.
- Require exactly one row for the target CCN and dataset ID `4pq5-n9py`.
- Decode `source_attributes` as a JSON object; reject malformed JSON, non-object payloads, or wrong source identity.
- For each declared field, return the original value and a state among `present`, `missing_field`, `explicit_null`, and `blank`. Never coerce blank/missing to zero.
- Return provider identity, source-processing date, field payloads, and source run reference where available without querying or modifying other tables.
- Reject duplicate provider rows and unsupported schema. The page contains no SQL.

## 7. Page contract

Create `pages/3_Survey_Deficiencies.py`.

Streamlit shall discover the page automatically from the pages/ directory. The page shall show:
1. Provider identity and CCN.
2. Cycle 1 (most recent 12 months) values and source date/footnote.
3. Cycle 2/3 (13–36 months) values, with the combined aggregate clearly marked.
4. Three-year total weighted health survey score and infection-control citation count.
5. A disclosure that zero is a recorded numeric value, while blank, explicit null, and absent source fields are unavailable states.
6. A scope note that Provider Information summary data is not citation-level and does not replace current inspection or CMS record review.
7. Source processing date and lineage reference in a restrained expander.

The page must preserve exact numeric strings. It may place numeric values in Streamlit metrics/table cells but must not calculate new sums, averages, scores, changes, or ratings.

## 8. Failure modes / review focus

- Missing database configuration or file: actionable setup/error state.
- Zero or multiple provider rows for CCN 525554: fail closed.
- Wrong `source_dataset_id`: fail closed.
- Malformed JSON or list/string instead of an object: fail closed.
- Missing source attribute key, explicit null, or blank: render its exact state as unavailable; numeric zero remains `present`.
- Cycle2/3 field labels: no cycle 3 inference or relabeling.
- Source processing date: do not call it inspection date or current freshness.

## 9. Acceptance criteria

1. Only the accepted TASK-0014 database is used via explicit `SNF_QUALITY_DATABASE`.
2. Read-only loader validates the provider row and raw JSON payload.
3. All 20 fields above are represented in a stable field contract, with raw source values and explicit missingness.
4. Cycle 1 and cycle 2/3 labels reflect CMS definitions, including the combined 13–36 month window.
5. App page visibly states this is a provider-summary view, not citation-level deficiency intelligence.
6. AppTests cover missing config, wrong/missing schema, duplicate row, wrong source dataset ID, malformed JSON, missing/null/blank/zero values, and the cycle2/3 scope wording.
7. Synthetic DuckDB before/after hash is unchanged after loader execution.
8. Full pytest and Ruff pass in CI.
9. No data acquisition, data artifact/schema mutation, new dependency, predictive behavior, merge, or deployment occurs.
10. Live external TASK-0014 database verification remains a separate browser/Codespaces owner check and is not claimed based solely on AppTests.

## 10. References

- [CMS Provider Information dataset](https://data.cms.gov/provider-data/dataset/4pq5-n9py) — one row per active nursing home, 102 fields.
- [CMS Consolidated Data Dictionary, October 2026](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf), Table 1 (Provider Information / Survey Summary / Health Deficiencies grains) and Table 2 (Provider Information cycle field definitions).
- Repository P0 preservation: `src/snf_quality_intelligence/cms_silver.py`, `src/snf_quality_intelligence/cms_duckdb.py`, and `tests/unit/test_cms_silver.py`.
- Accepted runtime database contract: TASK-0015/0017 and `SNF_QUALITY_DATABASE`.
