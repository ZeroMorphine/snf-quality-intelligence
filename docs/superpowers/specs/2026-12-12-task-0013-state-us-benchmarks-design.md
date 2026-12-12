# TASK-0013 — Wisconsin and U.S. Benchmark Design

**Status:** Owner-approved design — 2026-12-12  
**Owner authorization:** 2026-12-12 — acquire only P1 CMS State US Averages (`xcdc-v8bm`)  
**Target facility:** Bethel Home — Miravida Living, CCN `525554`

## Intent

Acquire the authorized CMS State US Averages snapshot and determine which quality-measure fields can be defensibly compared with Bethel's published CMS measures. Produce Wisconsin and national benchmark context without changing the accepted P0 acquisition or Silver contracts.

The objective is transparent facility-level comparison, not a facility ranking, causal explanation, or forecast.

## Goals

- Preserve exact CMS CSV and metadata bytes as immutable external evidence.
- Validate source identity, schema, row grain, state/nation keys, processing date, and SHA-256.
- Keep the P1 source isolated from the four-source P0 pipeline.
- Build a documented field-level crosswalk before computing comparisons.
- Calculate facility-minus-Wisconsin and facility-minus-national differences only where measure, population, units, and temporal basis are sufficiently comparable.
- Report unavailable, context-only, or suppressed comparisons with an explicit reason.

## Non-goals

- Acquiring any other P1 or P2 source.
- Expanding or rewriting `CMSP0Acquirer`, the P0 Silver source map, or the four accepted P0 source contracts.
- Benchmarking staffing, ratings, deficiency counts, penalties, or survey summaries in TASK-0013.
- Dashboard implementation, deterioration thresholds, predictive models, causal claims, or a composite facility score.
- Adding a package solely for CSV parsing or benchmark calculations.

## Approaches considered

1. **Extend the P0 pipeline with a fifth source.** Rejected: P0 approval and its manifest/Silver contracts are intentionally limited to four sources; broadening them creates unnecessary regression risk.
2. **Add a source-specific P1 adapter and benchmark table.** Recommended and owner-approved: keep P0 unchanged, reuse its provenance and validation conventions, and add only the State US Averages acquisition and analytical path.
3. **One-off manual CSV import.** Rejected: it is difficult to reproduce, validate, and trace to an immutable CMS publication.

## Verified source facts and open source checks

The CMS catalog identifies State US Averages, dataset ID `xcdc-v8bm`. It displays 54 rows and 51 columns, release date October 28, 2026, modified date October 1, 2026, and planned update December 2, 2026. The catalog exposes a CSV resource. Capture and verify live metadata/resource bytes during acquisition; do not assume the planned update means a new publication occurred. [CMS dataset catalog](https://data.cms.gov/provider-data/dataset/xcdc-v8bm).

The catalog description says the table contains state/territory rows and a national average. The displayed fields include quality measures, staffing, ratings, deficiencies, fines, and processing date. Only quality-measure fields are in TASK-0013's comparison scope.

The CMS consolidated nursing-home data dictionary must be retained by exact PDF bytes and hash. The catalog text describes the linked dictionary as updated October 2026, while the rendered PDF pages show a June 2026 footer. Resolve and document this version discrepancy before treating the field descriptions as final authority.

Selected RN staffing, total nurse staffing, and case-mix staffing fields are identified as U.S.-only values in the reviewed dictionary. They must not be presented as Wisconsin-specific observations and are outside TASK-0013's quality-measure scope.

## Data acquisition and evidence contract

Acquire only dataset `xcdc-v8bm`. Retain, outside Git, a timestamped directory under:

`../snf-quality-intelligence-data/state-us-averages/<UTC-run-id>/`

Retain the exact source CSV, raw metadata JSON, exact data dictionary PDF, and manifest. The manifest records dataset ID/title, exact catalog/resource/metadata/dictionary URLs, release/modified/issued/planned-update metadata, UTC retrieval time, media types, byte sizes, SHA-256 hashes, row count, ordered CSV headers, validation findings, and warnings.

Never rewrite the raw CSV or PDF. Do not commit raw source files or generated DuckDB databases. If metadata does not resolve one current CSV resource unambiguously, stop rather than guessing a URL.

## Analytical contract

Preserve all 54 source rows and 51 source columns. Keep `State or Nation` as text. Preserve raw cell strings; blanks remain missing. Numeric parsing occurs only for a crosswalk-approved comparison field and uses decimal arithmetic.

Build a field-level crosswalk for each candidate quality-measure comparison. It identifies the P1 source column, P0 source family, P0 measure code, resident type, exact P0 published-period selector, unit, specification reference/version, temporal basis, comparability status, and rationale.

Use exactly the `WI` and `NATION` rows; require one row for each. Keep MDS and claims measure families separate. Require exactly one P0 record for the full crosswalk key; never silently choose the latest of multiple periods.

Comparability states:

- **Comparable:** matching meaning, population/resident type, unit, specification, and sufficiently aligned reporting/vintage basis. Calculate signed difference as facility value minus benchmark; percentage measures use percentage-point differences.
- **Context only:** meaning appears aligned, but reporting-period or vintage alignment is not established. Display dates and values separately; do not calculate or label a facility-minus-benchmark difference.
- **Suppressed:** definition, population, unit, source value, or mapping is ambiguous, invalid, or absent. Do not display numeric comparison values.

The P1 source has a processing date but no explicit measure-period field. A processing-date match alone is not proof of reporting-period equivalence. Every crosswalk entry must cite evidence supporting its status.

## DuckDB integration

Do not alter the accepted TASK-0011 database in place. Create a new benchmark-enriched database by copying the accepted P0 DuckDB file, adding `state_us_averages`, `benchmark_comparisons`, and `benchmark_run_metadata` tables. Preserve original source column names and raw values as text. Record P0 source DB hash and P1 source, dictionary, and crosswalk hashes in the new run manifest.

Verify all four P0 table schemas and logical row contents are identical between source database and new copy. Recompute the source database hash before and after and require no change.

## Acceptance criteria

- [ ] Only CMS dataset `xcdc-v8bm` is acquired.
- [ ] Exact CSV, metadata, and dictionary bytes are retained outside Git with verified SHA-256 and byte sizes.
- [ ] Live metadata confirms dataset identity and captured publication/retrieval dates.
- [ ] Source schema, row count, unique state keys, one `WI` row, one `NATION` row, and processing-date values are validated.
- [ ] All source columns are retained; blank cells remain missing, not zero.
- [ ] Only quality-measure fields with an approved field-level crosswalk are evaluated.
- [ ] No difference is calculated for context-only or suppressed comparisons.
- [ ] The new DuckDB artifact contains benchmark data/provenance; prior P0 database is unchanged.
- [ ] Synthetic tests cover schema drift, duplicate/missing keys, nulls, invalid numerics, wrong dataset identity, hash mismatch, and comparison suppression.
- [ ] Focused tests, full test suite, Ruff, and `git diff --check` pass in Codespaces.
- [ ] Owner reviews evidence and accepts TASK-0013 before the next task begins.

## Explicit boundaries

The owner's 2026-12-12 approval authorizes only CMS State US Averages (`xcdc-v8bm`) for TASK-0013. It does not authorize other P1/P2 acquisition, changes to the four-source P0 approvals, or promotion of unsupported comparisons. Results remain descriptive decision support; the human user retains all decision authority.
