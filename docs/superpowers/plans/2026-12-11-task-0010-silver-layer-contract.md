# TASK-0010 — Silver-layer contract and implementation gate

**Status:** Owner-accepted; implementation and live verification complete.
**Baseline:** `1f7e1cfbccdebf70fae9d6ebdeff31e346e27e96`
**Scope:** Four owner-approved P0 CMS sources only; CCN `525554` for facility sources.
**Purpose:** Define and document the deterministic, auditable raw-to-Silver transformation contract and its verified implementation.

## 1. Decisions and non-goals

- Bronze remains the immutable timestamped snapshot produced by TASK-0008 and validated read-only by TASK-0009. Silver writes new derived artifacts; it never edits, replaces, or deletes Bronze.
- Silver is a typed, source-faithful representation, not a scoring, benchmarking, forecasting, or interpretation layer.
- Keep MDS, claims, collection intervals, and provider profile as separate source families and separate outputs. Do not join them in this task.
- Preserve CMS source values and semantic distinctions. Do not infer zero, calculate replacement values, infer deterioration direction, or backcast definitions.
- No DuckDB, pandas, Pandera, dashboard, P1/P2 source, model, aggregate facility score, or new dependency is included.
- Initial implementation should use Python standard-library types and JSON-compatible output unless existing project dependencies prove a concrete need otherwise.
- Provider Information is a current-state profile snapshot, not a longitudinal measure series.

## 2. Input and output contract

### Bronze inputs

Read only a completed snapshot directory containing:
- `manifest.json`;
- each source's exact `metadata.json`;
- each page listed in the source manifest.

Run the existing offline validator before transformation. A failed validation blocks the run. A `passed_with_warnings` result is preserved in the Silver run report. The status alone does not establish that warnings are acceptable: every warning class must be reviewed and dispositioned before the Silver run is accepted. An unresolved mapping or semantic ambiguity blocks acceptance, even if transformation artifacts were produced.

### Silver output layout (proposed)

Write outside the Git repository, in a new run-specific directory. Never overwrite an existing run.

```text
silver/
  <silver-run-id>/
    manifest.json
    mds_quality_measures.jsonl
    medicare_claims_quality_measures.jsonl
    data_collection_intervals.jsonl
    provider_information.jsonl
    validation.json
```

JSON Lines is the initial interchange format: one deterministic JSON object per source record. Keep one output per source family. Do not introduce a database in TASK-0010.

Every Silver record carries a common lineage envelope:
- `silver_schema_version`;
- `source_dataset_id`;
- `source_name`;
- `bronze_snapshot_id` (the snapshot directory/run ID);
- `bronze_manifest_sha256`;
- `bronze_metadata_sha256`;
- `bronze_page_file` and `bronze_page_sha256`;
- `bronze_page_offset` and `bronze_record_index` (zero-based within that page);
- `source_record_sha256` (SHA-256 of canonical JSON for the source record);
- `transformation_version`.

The Silver manifest records input snapshot path/ID, manifest hash, validator status and warnings, source IDs, input/output row counts, output hashes/byte sizes, schema version, transformation version, run timestamp, and per-source errors/warnings. The operational `transformed_at_utc` timestamp belongs to the manifest, not the deterministic per-record payload. Record-level lineage must resolve to exactly one raw page and record. Do not rely on row order alone as identity.

Determinism applies to transformed record content and output bytes for the same input snapshot and transformation version. The operational `transformed_at_utc` is run metadata and is not part of the deterministic record payload; sort keys and JSON serialization must be stable. Do not use random IDs.

## 3. Explicit P0 field mappings

The CMS PDC API returns normalized snake_case field keys in the captured records. The following mapping is the minimum Silver contract. Source fields not listed as analytical fields must still be retained under `source_attributes` with their original key and value, or cause a visible unmapped-field warning; they must never be silently discarded. Mapping review must compare against the actual schema fields in the input manifest before any run.

### MDS Quality Measures — `djen-97ju`

Grain: one facility × measure code × resident type × published measure period.

| Bronze field | Silver field | Rule |
|---|---|---|
| `cms_certification_number_ccn` | `ccn` | String; preserve leading zeros; required. |
| `provider_name` | `provider_name` | Preserve source text. |
| `provider_address`, `citytown`, `state`, `zip_code`, `location` | `provider_address`, `city`, `state`, `postal_code`, `source_location` | Optional descriptive attributes; preserve source values. |
| `measure_code` | `measure_code` | String identifier; never cast to integer. |
| `measure_description` | `measure_description` | Preserve published description. |
| `resident_type` | `resident_type` | Preserve category exactly. |
| `q1_measure_score` … `q4_measure_score` | `quarterly_scores.q1` … `.q4` | Preserve each source value and value state independently; numeric parsing is additive, never destructive. |
| `footnote_for_q1_measure_score` … `footnote_for_q4_measure_score` | `quarterly_footnotes.q1` … `.q4` | Preserve code/text exactly; never infer from blank score. |
| `four_quarter_average_score` | `four_quarter_average_score` | Separate annual/rolling aggregate; not another quarter. |
| `footnote_for_four_quarter_average_score` | `four_quarter_average_footnote` | Preserve exactly. |
| `used_in_quality_measure_five_star_rating` | `included_in_five_star_rating` | Preserve source boolean/string representation and parsed state separately if typed. |
| `measure_period` | `published_measure_period` | Preserve source string; parse to start/end quarter fields only under a separately tested parser. |
| `processing_date` | `source_processing_date` | Preserve as source date; not reporting period or retrieval timestamp. |

MDS quarterly scores and the four-quarter average remain distinct. Annual-only measures and CMS footnote 28 must not be expanded into synthetic quarter values. The measure crosswalk and specification effective dates remain separate reference metadata; this task does not decide comparability.

### Medicare Claims Quality Measures — `ijh5-nb2v`

Grain: one facility × claims measure code × resident type × exact published date-range period.

| Bronze field | Silver field | Rule |
|---|---|---|
| `cms_certification_number_ccn` | `ccn` | String; preserve leading zeros; required. |
| `provider_name` | `provider_name` | Preserve source text. |
| `provider_address`, `citytown`, `state`, `zip_code`, `location` | `provider_address`, `city`, `state`, `postal_code`, `source_location` | Optional descriptive attributes. |
| `measure_code` | `measure_code` | String identifier. |
| `measure_description` | `measure_description` | Preserve published description. |
| `resident_type` | `resident_type` | Preserve category. |
| `adjusted_score` | `adjusted_score` | Preserve separately; no recomputation. |
| `observed_score` | `observed_score` | Preserve separately; no recomputation. |
| `expected_score` | `expected_score` | Preserve separately; no recomputation. |
| `footnote_for_score` | `score_footnote` | Preserve exact code/text. |
| `used_in_quality_measure_five_star_rating` | `included_in_five_star_rating` | Preserve original representation. |
| `measure_period` | `published_measure_period` | Preserve exact `YYYYMMDD-YYYYMMDD` string; parse start/end dates without converting to calendar quarters. |
| `processing_date` | `source_processing_date` | Separate from reporting period and retrieval time. |

Claims measures remain a separate family from MDS. Do not treat overlapping date ranges as independent quarterly observations or combine adjusted, observed, and expected scores.

### Nursing Home Data Collection Intervals — `qmdc-9999`

Grain: measure code × collection interval; this is a reference dataset and has no facility CCN.

| Bronze field | Silver field | Rule |
|---|---|---|
| `measure_code` | `measure_code` | String identifier. |
| `measure_description` | `measure_description` | Preserve source text. |
| `data_collection_period_from_date` | `collection_period_start` | Parse source `MM/DD/YYYY` to ISO date only after strict validation; retain original value. |
| `data_collection_period_through_date` | `collection_period_end` | Same; reject start after end. |
| `measure_date_range` | `measure_date_range` | Preserve exactly, including blank/null state. Do not substitute collection dates. |
| `processing_date` | `source_processing_date` | Preserve source value; current observed format is compact `YYYYMMDD`. |

Multiple intervals per measure code are valid and retained. This table is not joined to MDS/claims in TASK-0010. Collection intervals are not substitutes for published measure periods.

### Provider Information — `4pq5-n9py`

Grain: one current provider row per CCN in the captured snapshot.

| Bronze field | Silver field | Rule |
|---|---|---|
| `cms_certification_number_ccn` | `ccn` | String; preserve leading zeros; required. |
| `provider_name` | `provider_name` | Preserve source text. |
| `provider_address` | `provider_address` | Preserve source text. |
| `citytown` | `city` | Preserve source text. |
| `state` | `state` | Preserve source text. |
| `zip_code` | `postal_code` | Preserve as string. |
| `number_of_certified_beds` | `certified_bed_count` | Preserve raw value; parse integer only if valid and non-lossy. |
| `overall_rating` | `overall_rating` | Preserve source value; do not treat as a quality measure score. |
| `health_inspection_rating` | `health_inspection_rating` | Preserve source value. |
| `qm_rating` | `quality_measure_rating` | Preserve source value. |
| `staffing_rating` | `staffing_rating` | Preserve source value. |
| `processing_date` | `source_processing_date` | Preserve source date. |

Provider Information contains many additional CMS attributes (the catalog schema has substantially more columns than the minimal validated contract). Until a field is individually mapped and reviewed, retain it in `source_attributes` with its original field name and raw value. Do not claim the current Silver profile is a complete semantic mapping of all 102 catalog columns. Provider data is current-state only; successive snapshots are not a provider history until a separate temporal design is approved.

## 4. Value-state contract

A value is represented as a value plus an explicit state. The state vocabulary is:

| State | Meaning | Example |
|---|---|---|
| `present` | Source field exists and contains a value, including numeric zero. | score `0` |
| `explicit_null` | Field exists and JSON value is `null`. | `"observed_score": null` |
| `blank` | Field exists as an empty or whitespace-only string. | `"score": ""` |
| `missing_field` | Field is absent from this record. | no `expected_score` key |
| `suppressed` | CMS explicitly indicates suppression, normally via documented footnote/status semantics. | suppression footnote |
| `unavailable` | Source or CMS explicitly indicates data is unavailable/not reported. | documented unavailable state |
| `not_applicable` | The field is structurally not applicable to this source/grain. | CCN on collection-interval reference rows |

Rules:
- Never collapse zero into null, blank, missing, suppressed, or unavailable.
- Do not infer `suppressed` or `unavailable` from a blank score alone. Only classify those states when a source footnote/code or authoritative CMS documentation supports the interpretation; otherwise retain `blank` plus the original footnote.
- Missing field and explicit JSON null remain distinct.
- For the interval source, CCN is `not_applicable`, not a missing facility identifier.
- Preserve the raw value and raw footnote alongside any parsed numeric/date value.
- Unknown footnote codes remain `unclassified_footnote` warnings, not silently interpreted statuses.
- Do not convert a source's literal string `"0"` to a null-like value.
- The mapping helper can carry an explicitly documented `suppressed` state, but no unverified CMS suppression footnote code is guessed. Unknown footnotes remain warnings until their semantics are verified.

Implementation should use a small shared value-state helper only if multiple source mappers need it; avoid a general-purpose data-quality framework.

## 5. Period and specification boundaries

Every output keeps these separate:
- CMS dataset release/modified metadata from source metadata;
- Bronze retrieval timestamp;
- record-level source processing date;
- published reporting period;
- CMS data collection interval;
- measure code and resident type;
- measure specification identifier/version and effective dates, where established by the maintained crosswalk.

MDS period parsing: retain the exact CMS `measure_period` label (for example, `2025Q1-2025Q4`) and parse only to quarter boundaries. Quarterly score slots Q1–Q4 are positions within that published measure period; they are not independent reporting periods unless CMS definition confirms that interpretation.

Claims period parsing: retain exact start/end dates from the source period string. Never bucket into quarters or infer a common cadence.

Intervals: retain start/end and measure-date-range separately. Multiple intervals per code are valid.

Specification lifecycle:
- Use `docs/CMS_MEASURE_COMPARABILITY.md` as the current evidence crosswalk, not as a universal assertion of comparability.
- Preserve known breaks: MDS code 410 legacy N013.02 → hybrid N048.01 effective 2027-01-01; code 481 legacy N031.04 → hybrid N047.01 effective 2026-01-01; code 409 retirement effective 2027-01-01; code 472 retirement effective 2027-01-01; code 451/479/480 specification and/or risk-adjustment changes.
- Do not backcast hybrid specifications, stitch across series breaks, or infer missing specification version from code alone.
- Unknown specification mapping is an explicit unresolved state/warning, not an invented version. The current mapper emits `specification_resolution_status=crosswalk_review_required` and a reference to `docs/CMS_MEASURE_COMPARABILITY.md` for MDS and claims records; it deliberately does not assign a specification version automatically. A period-aware, measure-specific crosswalk resolver remains a separately reviewable enhancement.

## 6. Validation and warning contract

### Errors — block the affected run

- Invalid/missing Bronze manifest or manifest hash mismatch.
- Any source ID outside the four P0 approvals, missing approved source, or duplicate source entry.
- Bronze validator status is `failed`.
- Unsafe/missing page path, page hash/byte-size mismatch, malformed JSON, invalid record envelope, or record/page count mismatch.
- Missing required key fields for the source grain.
- Facility-source CCN differs from requested CCN; intervals source must remain unfiltered.
- Duplicate natural key within a source snapshot:
  - MDS/claims: CCN + measure code + resident type + exact measure period.
  - Provider: CCN.
  - Intervals: preserve every row. Report exact duplicate interval tuples as warnings until CMS interval-row identity and duplicate semantics are independently established; do not deduplicate them.
- Invalid date syntax, impossible dates, reversed interval, invalid MDS period, or malformed claims date-range period.
- A source value cannot be parsed where the Silver contract requires a typed value and preserving the raw value would not make the target field safe. Prefer raw-preserving warning over unnecessary hard failure for optional fields.

### Warnings — retain output, surface in manifest

- Additional/unmapped CMS fields retained under `source_attributes`.
- Known optional field absent from a record.
- Null/blank/missing score state or unclassified footnote.
- Unknown measure/specification mapping or effective-date ambiguity.
- Additional CMS field-set variants within a source.
- Source warning from TASK-0009 that is not a blocking integrity failure.
- A type conversion was intentionally not applied because the source value was not safely parseable, provided the raw value and state are preserved.

Silver transformation warnings must include source ID, the most specific available locator (record, page, or source), field when applicable, warning code, and message. Do not invent a record locator for a source-level warning. Inherited Bronze validator warnings are preserved verbatim under `bronze_validation`; retain their native structure rather than inventing warning codes or fields. Bronze validation errors retain their available context, and a `failed` validator status prevents Silver publication. Transformation errors prevent publication of a partial Silver run. Stage outputs in a temporary directory and publish atomically only after all four source outputs and manifest validate.

## 7. Determinism and tests

The same Bronze snapshot plus the same transformation version must produce identical record content, stable record order, identical JSONL bytes, and identical output hashes. Sort records by documented source natural key; preserve original record locator in lineage. Serialize UTF-8 JSON with sorted keys, fixed separators, stable newline policy, and no non-deterministic generated IDs.

Required tests:
1. One fixture record per P0 source verifies its field mapping and lineage.
2. Zero, explicit null, blank, absent key, suppression footnote, and unavailable state remain distinguishable.
3. Unknown footnote remains unclassified; no suppression inference from blank alone.
4. MDS quarter slots, four-quarter average, and footnotes remain separate.
5. Claims adjusted/observed/expected values and exact period remain separate.
6. Interval rows retain multiple intervals and do not receive a CCN filter.
7. Provider fields remain current-state and extra fields are preserved.
8. Specification boundary examples are not stitched or backcast.
9. Duplicate natural keys and malformed periods fail validation.
10. Running transformation twice on the same fixture/snapshot yields identical record bytes and hashes.
11. Input Bronze manifest, metadata, and page hashes are unchanged after transformation.
12. A failed source mapping or write does not publish a partial run.

Tests should be standard-library/pytest compatible with existing repository patterns. No network calls in transformation tests.

## 8. Implementation record

1. **TASK-0010a — Contract fixtures and mapping tests:** implemented for all four source families, including mapping and value-state regression coverage.
2. **TASK-0010b — Deterministic record transformation:** implemented with source-specific mappings and shared lineage/value-state handling.
3. **TASK-0010c — Run orchestration and publication:** implemented with offline validation, JSONL outputs, manifest, hashes, warnings/errors, and staged publication.
4. **TASK-0010d — Verification:** Codespaces tests, Ruff, retained-snapshot validation, repeat-run output comparison, and Bronze immutability checks completed.

Provider Information extras are preserved in `source_attributes`; each retained attribute receives an individual value-state classification while the original raw value is retained. No speculative mappings are added for unknown fields.

## 9. Verification commands and recorded results

Run from the repository root:

```bash
PYTHONPATH=src uv run pytest tests/unit/test_cms_silver.py -q
PYTHONPATH=src uv run pytest -q
uv run ruff check .
git diff --check
```

Run the existing offline Bronze validator first:

```bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.cms_validation \
  --snapshot ../snf-quality-intelligence-data/cms-p0/20261212T015737.505576Z \
  --ccn 525554
```

Then run the Silver transformation into the external data directory:

```bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.cms_silver \
  --snapshot ../snf-quality-intelligence-data/cms-p0/20261212T015737.505576Z \
  --output-dir ../snf-quality-intelligence-data/silver \
  --ccn 525554
```

The command refuses to overwrite an existing deterministic run directory. Use a separate output directory for a repeatability comparison. Each completed run contains four source JSONL files, `manifest.json`, and `validation.json`.

Capture a sorted SHA-256 inventory of the complete Bronze snapshot before and after transformation and require no differences. Verify output hashes by rerunning the same transformation into a separate temporary destination and comparing the record JSONL files byte-for-byte. Keep generated Silver data and reports outside Git.

Recorded verification: focused Silver tests passed (22); full test suite passed (65); Ruff passed; `git diff --check` was clean. The retained Bronze snapshot validated with zero errors and 22 additional-field warnings: 17 MDS, four claims, and one Provider. All 145 observed fields were accounted for: 58 explicitly mapped and 87 Provider fields retained in `source_attributes` with value states. Silver `transformation_warnings` was empty. Two Silver runs produced the same deterministic run ID and byte-identical record JSONL outputs; all 69 records had complete lineage. The Bronze SHA-256 inventory was unchanged. Generated Silver data remained outside Git.

## 10. Acceptance criteria

- [x] Every P0 source has an explicit field mapping reviewed against the actual captured schema; additional Provider attributes are retained with value states until individually mapped.
- [x] Every Silver record has demonstrable record-to-page-to-snapshot lineage and source hashes.
- [x] Null, zero, blank, missing, suppressed, unavailable, and not-applicable states remain distinguishable.
- [x] Reporting period, processing date, collection interval, publication vintage, and specification boundaries remain separate.
- [x] Validation errors block publication; warning context and retention are defined, and the retained snapshot's 22 warnings have documented non-blocking dispositions.
- [x] Deterministic transformations are proven by repeat-run byte/hash equality tests.
- [x] Implementation scope, exclusions, and exact verification commands are documented.
- [x] Bronze snapshot hashes remain unchanged.
- [x] Owner reviewed the actual field mappings and verification evidence and accepted TASK-0010 on 2026-12-11.

## 11. Owner gate

**Current disposition: TASK-0010 owner-accepted on 2026-12-11.**

Owner authorization covers the four P0 sources, source-faithful JSONL outputs, lineage, value-state preservation, validation, and deterministic transformation. It does not authorize TASK-0011 DuckDB, P1/P2 acquisition, dashboards, or predictive work.

Provider Information's additional catalog fields are retained under `source_attributes` until individually mapped. This is a deliberate preservation strategy, not a claim that all 102 columns have semantic mappings.

Implementation status:
- [x] Initial source-specific mapping functions and value-state helper added.
- [x] Offline snapshot validation is invoked before transformation.
- [x] JSONL output, per-record lineage, run manifest, and validation report added.
- [x] Focused tests authored for mappings, value states, repeatability, warnings, and Bronze immutability.
- [x] Codespaces test/lint execution and live retained-snapshot verification.
- [x] Owner acceptance after reviewing actual outputs and verification evidence.

TASK-0010 implementation, verification, and owner acceptance are complete.
