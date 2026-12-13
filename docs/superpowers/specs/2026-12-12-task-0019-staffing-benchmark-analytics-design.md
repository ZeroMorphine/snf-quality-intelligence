# TASK-0019 — Staffing & Benchmark Analytics Design

**Status:** Implementation scope from the roadmap and owner direction to continue the remaining dashboard tasks.
**Date:** 2026-12-12
**Target:** Bethel Home — Miravida Living, Oshkosh, WI, CCN `525554`
**Branch:** `phase-0/task-0019-staffing-benchmark-reconciled`
**Base:** `phase-0/task-0018-survey-deficiency-reconciled` at `8213e61eaec1ded8a2f642e9e5c1356ad81bf6b4`

## 1. Intent

Surface the facility staffing and turnover values already retained in the P0 Provider Information record, alongside the corresponding values from the already accepted CMS State US Averages source (P1 dataset `xcdc-v8bm`).

This is descriptive source context only. It must expose the geographies that CMS actually provides, preserve the distinction between U.S.-only aggregates and state/national averages, and prevent unsupported differences or rankings.

## 2. Source boundary

Runtime data is read from the configured accepted TASK-0014 DuckDB artifact via `SNF_QUALITY_DATABASE`, using two existing tables only:

- P0 `provider_information` (dataset `4pq5-n9py`), exactly one row for CCN `525554`.
- Existing P1 `state_us_averages` and `benchmark_run_metadata` from accepted TASK-0013 (dataset `xcdc-v8bm`).

No CMS source is acquired, refreshed, copied, or added. No external artifact or accepted DuckDB schema is modified. No change is made to TASK-0013's existing quality-measure crosswalk.

## 3. CMS source facts

The Provider Information file is one row per currently active nursing home and contains provider-specific staffing levels, turnover, rating, and case-mix fields. The State US Averages source contains one row per state/territory plus a national row and contains averages for staffing and other nursing-home fields. The exact accepted P1 snapshot is already recorded in the TASK-0013 evidence.

CMS's consolidated dictionary identifies some State US Averages fields as U.S.-only values, calculated quarterly and used in adjusted staffing:
- Reported RN Staffing Hours per Resident per Day.
- Reported Total Nurse Staffing Hours per Resident per Day.
- Total number of nurse staff hours per resident per day on the weekend.
- Nursing Case-Mix Index.
- Case-Mix RN Staffing Hours per Resident per Day.
- Case-Mix Total Nurse Staffing Hours per Resident per Day.
- Case-Mix Weekend Total Nurse Staffing Hours per Resident per Day.

For these fields, there is no Wisconsin value. The page must not display a blank WI cell, interpolate one, or repurpose a U.S. aggregate as Wisconsin. It will show the facility's provider value and the P1 national value only, explicitly marked **U.S.-only benchmark field**.

The other listed staffing fields have state and national values in the State US Averages file and may display separate Facility / Wisconsin / U.S. columns.

Sources:
- CMS Provider Information catalog: https://data.cms.gov/provider-data/dataset/4pq5-n9py
- CMS State US Averages catalog: https://data.cms.gov/provider-data/dataset/xcdc-v8bm
- CMS Nursing Home Consolidated Data Dictionary, Table 3 (State and US Averages file variables): https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf
- Existing accepted P1 capture and hash record: `docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md`.

## 4. Required crosswalk contract

Create `config/staffing_benchmark_crosswalk.json`. This is separate from `config/benchmark_crosswalk.json`, which remains the TASK-0013 quality-measure crosswalk.

Each entry contains:
- Stable key and display label.
- P0 source field (provider column or JSON key).
- P1 source column, or null for facility-only data.
- Unit/description.
- Geography policy: `WI_AND_NATION`, `NATION_ONLY`, or `FACILITY_ONLY`.
- Status: `context_only` or `facility_only`.
- Rationale and, for U.S.-only fields, the CMS dictionary basis.

### Provider-level / State-US crosswalk

| Key | P0 provider field | P1 column | Geography policy |
|---|---|---|---|
| staffing_rating | `staffing_rating` | `Staffing Rating` | WI_AND_NATION |
| nurse_aide_hours | `reported_nurse_aide_staffing_hours_per_resident_per_day` | `Reported Nurse Aide Staffing Hours per Resident per Day` | WI_AND_NATION |
| lpn_hours | `reported_lpn_staffing_hours_per_resident_per_day` | `Reported LPN Staffing Hours per Resident per Day` | WI_AND_NATION |
| rn_hours | `reported_rn_staffing_hours_per_resident_per_day` | `Reported RN Staffing Hours per Resident per Day` | NATION_ONLY |
| licensed_hours | `reported_licensed_staffing_hours_per_resident_per_day` | `Reported Licensed Staffing Hours per Resident per Day` | WI_AND_NATION |
| total_nurse_hours | `reported_total_nurse_staffing_hours_per_resident_per_day` | `Reported Total Nurse Staffing Hours per Resident per Day` | NATION_ONLY |
| weekend_total_nurse_hours | `total_number_of_nurse_staff_hours_per_resident_per_day_on_the_weekend` | `Total number of nurse staff hours per resident per day on the weekend` | NATION_ONLY |
| weekend_rn_hours | `registered_nurse_hours_per_resident_per_day_on_the_weekend` | `Registered Nurse hours per resident per day on the weekend` | WI_AND_NATION |
| physical_therapist_hours | `reported_physical_therapist_staffing_hours_per_resident_per_day` | `Reported Physical Therapist Staffing Hours per Resident Per Day` | WI_AND_NATION |
| total_nurse_turnover | `total_nursing_staff_turnover` | `Total nursing staff turnover` | WI_AND_NATION |
| rn_turnover | `registered_nurse_turnover` | `Registered Nurse turnover` | WI_AND_NATION |
| administrator_leavers | `number_of_administrators_who_have_left_the_nursing_home` | `Number of administrators who have left the nursing home` | WI_AND_NATION |
| nursing_case_mix_index | `nursing_case_mix_index` | `Nursing Case-Mix Index` | NATION_ONLY |
| case_mix_rn_hours | `case_mix_rn_staffing_hours_per_resident_per_day` | `Case-Mix RN Staffing Hours per Resident per Day` | NATION_ONLY |
| case_mix_total_nurse_hours | `case_mix_total_nurse_staffing_hours_per_resident_per_day` | `Case-Mix Total Nurse Staffing Hours per Resident per Day` | NATION_ONLY |
| case_mix_weekend_total_nurse_hours | `case_mix_weekend_total_nurse_staffing_hours_per_resident_per_day` | `Case-Mix Weekend Total Nurse Staffing Hours per Resident per Day` | NATION_ONLY |

### Facility-only retained values

Include separately, without a WI or U.S. counterpart:
- `nursing_case_mix_index_ratio`
- `case_mix_nurse_aide_staffing_hours_per_resident_per_day`
- `case_mix_lpn_staffing_hours_per_resident_per_day`
- `adjusted_nurse_aide_staffing_hours_per_resident_per_day`
- `adjusted_lpn_staffing_hours_per_resident_per_day`
- `adjusted_rn_staffing_hours_per_resident_per_day`
- `adjusted_total_nurse_staffing_hours_per_resident_per_day`
- `adjusted_weekend_total_nurse_staffing_hours_per_resident_per_day`

Retain and display applicable source footnotes as separate annotations:
- `staffing_rating_footnote`
- `reported_staffing_footnote`
- `physical_therapist_staffing_footnote`
- `total_nursing_staff_turnover_footnote`
- `registered_nurse_turnover_footnote`
- `administrator_turnover_footnote`

## 5. Interpretation and display rules

- Every displayed value is a source value, not a derived metric.
- Context-only values appear as separate columns (Facility, Wisconsin, U.S.); do not compute a delta, rank, color-code, or imply better/worse performance.
- U.S.-only fields show Facility and U.S. values only, with an explicit U.S.-only notice. No Wisconsin value is displayed.
- Facility-only fields show only the P0 provider value.
- Provider Information processing date and State US Averages processing date are displayed separately. P1 has a processing date, not a benchmark measure period. They are not a matched reporting window.
- Preserve source strings and distinguish present, missing field, explicit null, blank, and database null. Do not coerce blank/missing to zero.
- Show staffing hours per resident per day with that unit. Turnover fields and administrator counts retain CMS source units; do not infer a denominator or recalculate.
- Keep four CMS rating concepts independent. No composite staffing score or peer rank.

## 6. Data access contract

Create `src/snf_quality_intelligence/staffing_benchmark_data.py`:

`load_staffing_benchmark_context(database_path: str | Path, *, ccn: str = TARGET_CCN) -> dict[str, Any]`

The loader must:
- Require an existing database path and a non-empty CCN.
- Use `duckdb.connect(..., read_only=True)` and close in `finally`.
- Verify required columns in `provider_information`, `state_us_averages`, and `benchmark_run_metadata`.
- Require exactly one provider row for CCN `525554` and source dataset ID `4pq5-n9py`.
- Decode provider `source_attributes` as a JSON object; preserve the raw fields and explicit value states.
- Require exactly one P1 run for dataset `xcdc-v8bm` and target CCN `525554`, with `p0_table_invariance_verified = true`.
- Require exactly one `WI` and exactly one `NATION` row; verify their processing dates match the P1 run metadata. Do not require values for columns intentionally absent on a geography.
- Load only the crosswalk-declared columns; fail closed if any required P1 header or P0 key is invalid.
- For U.S.-only fields, never return the WI cell as a benchmark value.
- Return P0 source date, P1 processing date, run ID, source/crosswalk hashes, and values/statuses.
- Perform no write or transformation to accepted tables.

No SQL is written in Streamlit page code.

## 7. Page contract

Add `pages/4_Staffing_Benchmarks.py` and one native top-navigation entry:
- Facility identity and CCN.
- Two distinct source dates and a short source-timing caveat.
- Staffing rating (Facility/WI/U.S. context).
- Reported staffing hours table, visibly distinguishing U.S.-only fields.
- Turnover and administrator-leaver table.
- Case-mix and adjusted facility-only table.
- Separate footnote annotations.
- Scope disclaimer: source values only; no direct comparative rating, period-aligned delta, ranking, forecast, or operational recommendation.

Use basic Streamlit native tables/containers. UX polish is deferred.

## 8. Failure modes / review focus

- Missing database or unsupported table schema: actionable error and fail closed.
- Duplicate provider, WI, NATION or benchmark run rows: reject.
- Unknown dataset ID or unverified P1 run: reject.
- Missing P0 key, blank/null source field, zero value: keep states distinct.
- Missing/blank P1 field: preserve as unavailable; do not invent value.
- U.S.-only field: no WI value anywhere in rendered table.
- Source processing dates differ: display both; do not imply temporal alignment.

## 9. Acceptance criteria

1. Only the accepted TASK-0014 database and existing P0/P1 tables are read.
2. No additional CMS source acquisition, raw file, data transformation, new database, or schema mutation occurs.
3. The new staffing crosswalk is separate from TASK-0013 quality crosswalk.
4. All 16 contextual mappings preserve geography policy; U.S.-only fields have no WI value.
5. Eight facility-only values and footnotes remain separate and source-backed.
6. All values preserve original strings, source dates, and missingness; no derived values/deltas/rankings.
7. Unit tests cover schema, source identity, unique-row rules, date consistency, missing/blank/null/zero states, U.S.-only suppression, and read-only hash invariance.
8. AppTests verify the visible U.S.-only distinction, separate source dates, context-only messaging, footnotes and empty/error states.
9. Full test suite and Ruff pass.
10. External live database hash and rendered Codespaces review remain an owner-side acceptance check; no merge or deployment.

## 10. References

- CMS Provider Information dataset: https://data.cms.gov/provider-data/dataset/4pq5-n9py
- CMS State US Averages dataset: https://data.cms.gov/provider-data/dataset/xcdc-v8bm
- CMS Nursing Home Data Dictionary, November 2026: https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf
- TASK-0013 accepted P1 evidence: `docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md`
- TASK-0018 accepted-data loader pattern: `src/snf_quality_intelligence/survey_deficiency_data.py`
