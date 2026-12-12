# TASK-0013 — Wisconsin and U.S. Benchmark Design

**Status:** Proposed design — owner review required before implementation  
**Owner authorization:** 2026-12-12 — acquire only P1 CMS State US Averages (`xcdc-v8bm`)  
**Target facility:** Bethel Home — Miravida Living, CCN `525554`

## Intent

Acquire the authorized CMS State US Averages snapshot and determine which quality-measure fields can be defensibly compared with Bethel's published CMS measures. Produce Wisconsin and national benchmark context without changing the accepted P0 acquisition or Silver contracts.

The objective is transparent facility-level comparison, not a facility ranking, causal explanation, or forecast.

## Goals

- Preserve the exact CMS CSV and dataset metadata as immutable external evidence.
- Validate source identity, schema, row grain, state/nation keys, processing date, and SHA-256.
- Keep the P1 source isolated from the four-source P0 pipeline.
- Build a documented field-level crosswalk before computing any comparison.
- Calculate facility-minus-Wisconsin and facility-minus-national differences only where the measure, population, units, and temporal basis are sufficiently comparable.
- Report unavailable, context-only, or suppressed comparisons with an explicit reason.

## Non-goals

- Acquiring any other P1 or P2 source.
- Expanding or rewriting `CMSP0Acquirer`, the P0 Silver source map, or the four accepted P0 source contracts.
- Benchmarking staffing, ratings, deficiency counts, penalties, or survey summaries in TASK-0013. Preserve those source fields; defer their analysis to the relevant later task.
- Dashboard implementation, deterioration thresholds, predictive models, causal claims, or a composite facility score.
- Adding a package solely for CSV parsing or benchmark calculations.

## Approaches considered

1. **Extend the P0 pipeline with a fifth source.** Rejected: P0 approval and its manifest/Silver contracts are intentionally limited to four sources; broadening them creates unnecessary regression risk.
2. **Add a source-specific P1 adapter and benchmark table.** Recommended: keep P0 unchanged, reuse its provenance and validation conventions, and add only the State US Averages acquisition and analytical path.
3. **One-off manual CSV import.** Rejected: it is difficult to reproduce, validate, and trace to an immutable CMS publication.

**Selected approach:** option 2, as approved by the owner. Use Python standard-library CSV/JSON/HTTP handling and the already-installed DuckDB dependency. No new dependency is planned.

## Verified source facts and open source checks

The CMS catalog page currently identifies:

- Dataset: State US Averages
- Dataset ID: `xcdc-v8bm`
- Catalog URL: https://data.cms.gov/provider-data/dataset/xcdc-v8bm
- Metadata endpoint: https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/xcdc-v8bm?show-reference-ids
- Displayed release: 2026-10-28
- Displayed last-modified date: 2026-10-01
- Displayed planned update: 2026-12-02
- Displayed table size: 54 rows and 51 columns
- Resource filename: `NH_StateUSAverages_Oct2026.csv`

The CMS catalog still displays the October 28 release and a December 2 planned update, which is already past as of the 2026-12-12 review. The live metadata endpoint and resource bytes must be captured during acquisition; do not assume the catalog's planned date means a new publication occurred.

The catalog describes one row per state/territory and a national average. The October 2026 consolidated data dictionary's Table 3 describes `State or Nation` as a two-character state/territory abbreviation or `NATION`, numeric benchmark fields, and a `Processing Date` described as the date the data was retrieved. It does not supply a separate measure reporting-period column.

**Dictionary version discrepancy:** the catalog text identifies the linked dictionary as updated October 2026, while the rendered pages for Table 3 show a June 2026 footer. Acquisition must retain the exact PDF bytes and hash and resolve this version mismatch before treating its field descriptions as the final authority.

The dictionary also explicitly labels selected RN staffing, total nurse staffing, and case-mix staffing fields as U.S. values calculated quarterly. Those fields must not be represented as Wisconsin-specific observations. Staffing fields are outside TASK-0013's initial quality-measure scope.

## Data acquisition and evidence contract

Acquire only dataset `xcdc-v8bm`. Retain, outside Git, a timestamped directory under:

`../snf-quality-intelligence-data/state-us-averages/<UTC-run-id>/`

Retain the exact source CSV, raw metadata JSON, the exact data dictionary PDF used for mapping, and a manifest. The manifest records dataset ID/title, catalog and resource URLs, metadata endpoint, source release/modified/issued/planned-update values, retrieval timestamp in UTC, media types, byte sizes, SHA-256 hashes, row count, ordered CSV headers, validation findings, and any warnings.

Never rewrite the raw CSV or PDF. Do not commit the raw source files or generated DuckDB databases.

The currently observed 54-row/51-column shape is a validation baseline, not permission to silently accept schema drift. A changed header set, duplicate header, unexpected grain, duplicate state key, absent WI/NATION row, inconsistent processing date, or invalid numeric value must fail or be explicitly classified; never coerce missing values to zero.

## Analytical contract

Store all 54 source rows in a separate `state_us_averages` table while preserving the original source field names and values. Keep `State or Nation` as text. Parse numeric columns only after header validation; preserve blanks as SQL NULL. Retain raw CSV and the source manifest as the byte-level provenance record.

Build a field-level crosswalk for each candidate quality-measure comparison. It must identify the P1 source column, P0 source family, P0 measure code, resident type, unit/scale, specification reference/version, processing/publication vintage, comparability status, and rationale.

Use exactly the `WI` and `NATION` rows for the two requested comparators. Require one row for each. Keep MDS and claims measure families separate.

Comparability states:

- **Comparable:** matching meaning, population/resident type, unit, specification, and sufficiently aligned reporting/vintage basis. Calculate signed difference as facility value minus benchmark; percentage measures use percentage-point differences.
- **Context only:** meaning appears aligned, but reporting-period or vintage alignment is not established. Display dates and values separately; do not calculate or label a facility-minus-benchmark difference.
- **Suppressed:** definition, population, unit, source value, or mapping is ambiguous, invalid, or absent. Do not display a numeric comparison.

The P1 source has a processing date but no explicit measure-period field. Therefore a processing-date match alone is not proof of reporting-period equivalence. The crosswalk must use the existing CMS measure-comparability evidence and the exact source specifications; uncertainty is visible rather than silently resolved.

## DuckDB integration

Do not alter the accepted TASK-0011 database in place. The proposed path is to create a new benchmark-enriched database run from a verified copy of the accepted P0 DuckDB file, add the separate `state_us_averages` table, and verify that the source P0 database file and its four existing table schemas/rows remain unchanged. Record the source database hash and P1 source hashes in the new run manifest.

This preserves the earlier accepted P0 artifact and avoids changing the existing P0 loader.

## Acceptance criteria

- [ ] Only CMS dataset `xcdc-v8bm` is acquired.
- [ ] Exact CSV, metadata, and dictionary bytes are retained outside Git with verified SHA-256 and byte sizes.
- [ ] Live metadata confirms the dataset identity and the captured publication/retrieval dates.
- [ ] Source schema, row count, unique state keys, one `WI` row, one `NATION` row, and processing-date values are validated.
- [ ] All source columns are retained; blank cells remain null, not zero.
- [ ] Only quality-measure fields with an approved field-level crosswalk are evaluated in TASK-0013.
- [ ] No delta is calculated for context-only or suppressed comparisons.
- [ ] The new DuckDB artifact contains the separate benchmark table and provenance; the prior P0 database is unchanged.
- [ ] Synthetic tests cover schema drift, duplicate/missing keys, nulls, invalid numerics, wrong dataset identity, hash mismatch, and comparison suppression.
- [ ] Focused tests, full test suite, Ruff, and `git diff --check` pass in Codespaces.
- [ ] Owner reviews the evidence and accepts TASK-0013 before the next task begins.

## Explicit boundaries

This design implements the owner's 2026-12-12 authorization for one P1 source only. It does not authorize other P1/P2 acquisition, alter the four-source P0 approvals, or promote unsupported benchmark comparisons. All analytical results remain descriptive decision support; the human user retains all decision authority.
