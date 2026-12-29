# TASK-0011 — DuckDB analytical store and join integrity

**Status:** Owner-accepted on 2026-12-12 after review of CI and four live DuckDB builds. PR #15 remains open and unmerged; this acceptance does not authorize merge, deployment, or scope expansion.
**Prerequisite:** TASK-0010 owner-accepted on 2026-12-11.
**Scope:** Four accepted Silver source families only; Bethel Home — Miravida Living, CCN `525554`.
**Purpose:** Load the accepted source-faithful Silver outputs into a reproducible local DuckDB analytical store, preserving source semantics and provenance while validating relational joins and source-key integrity.

## 1. Product contract and non-goals

The README remains the product-goal authority. TASK-0011 establishes a durable analytical query layer for later descriptive analysis. It does not calculate benchmarks, infer deterioration, train models, or create a dashboard.

- Bronze remains immutable; Silver JSONL remains the accepted transformation input and is never rewritten.
- Keep MDS, Medicare claims, data collection intervals, and Provider Information as four separate source-family tables.
- Use DuckDB as the only new direct runtime dependency. Prefer SQL and Python standard-library code; do not add pandas, Pandera, or an ORM in this task.
- Store CCN and CMS identifier/code fields as strings. Preserve source score values and source attributes without premature numeric coercion.
- Preserve all Silver lineage fields, source-record hashes, and `value_states`.
- Provider Information is a current-state snapshot, not a longitudinal history.
- Collection intervals are a reference dataset. Multiple rows per measure code are valid; do not deduplicate or join on code alone.
- No PHI, resident-level data, P1/P2 sources, external database, service, aggregate facility score, benchmark, model, forecast, or dashboard.

## 2. Dependency and compatibility boundary

Add only the DuckDB Python package as a new direct runtime dependency, with the constraint `duckdb>=2.0.1,<3.0`. The official DuckDB 2.0 Python documentation lists 2.0.1 as the stable 2.0 release and requires Python 3.11 or newer; this repository requires Python 3.12 or newer. Resolve and record the exact version in `uv.lock`, and run the test suite against the resolved Codespaces environment. Do not use a pre-release build.

References:
- [DuckDB Python 2.0 API](https://duckdb.org/docs/2.0/clients/python/overview)
- [DuckDB 2.0.1 release](https://github.com/duckdb/duckdb-python/releases/tag/v2.0.1)

## 3. Inputs and publication layout

Input is one accepted Silver run directory with:
- `manifest.json`;
- `validation.json`;
- the four manifest-listed JSONL outputs.

Before loading, verify each output's byte size, SHA-256, row count, source dataset ID, and Silver schema/transformation versions against the Silver manifest. Require the Bronze validator result to be non-failed and retain its exact warning report in the database run metadata.

Write the database and run report outside the Git repository, in a new run-specific directory. Refuse to overwrite an existing completed run.

Proposed layout:

```text
duckdb/
  <database-run-id>/
    snf_quality.duckdb
    manifest.json
    validation.json
```

The run manifest records input Silver run ID and manifest hash, all four input file hashes/counts, DuckDB version, schema version, transformation version, output database path/size/hash, table counts, validation results, and run timestamp. The database file is an operational artifact; repeatability is verified by logical schema/row-content comparison, not by assuming byte-identical DuckDB files.

## 4. Analytical table contract

Use four source-family tables, loaded without cross-family score joins:

| Table | Grain | Key policy |
|---|---|---|
| `mds_quality_measures` | Facility × measure × resident type × published measure period | Unique `ccn, measure_code, resident_type, published_measure_period` |
| `medicare_claims_quality_measures` | Facility × claims measure × resident type × exact published date-range period | Unique same four-part key within this table |
| `data_collection_intervals` | Measure × collection interval | Preserve every row; do not assert measure_code uniqueness |
| `provider_information` | One current provider profile per CCN per Silver run | Unique `ccn` |

Use explicit DuckDB column types for stable analytical dimensions and preserve source-faithful payload for fields not promoted to columns. The implementation must not silently discard a Silver field. Required typed dimensions include source IDs/names, CCN, measure code, resident type, source/published periods, processing date, interval dates, and schema/transformation versions. Score columns remain source-faithful strings in this task unless the accepted Silver contract explicitly supplies typed values.

Store `value_states`, `source_attributes`, and lineage in queryable JSON columns or equivalent explicit columns; document the chosen representation. Retain the complete Silver record as a queryable JSON payload so any field not promoted to a dedicated column remains recoverable. Do not stringify structured values into an opaque non-queryable blob.

## 5. Integrity and diagnostics

### Source and key validation

- Require exactly the four accepted dataset IDs and exactly one matching JSONL input per source.
- Verify every JSONL record's dataset ID matches its file and Silver manifest.
- Validate required grain keys and reject duplicate natural keys within MDS and claims separately.
- Validate exactly one Provider row for CCN `525554` in the accepted facility snapshot.
- Validate that every MDS/claims facility record for CCN `525554` resolves to exactly one Provider row by CCN. Missing or multiple matches block publication.
- Validate collection-interval rows have no facility CCN; preserve multiple intervals for a code.
- Produce interval-coverage diagnostics by source family and measure code: matched codes, unmatched MDS/claims codes, intervals per code, and multiple-interval codes. These diagnostics are descriptive only; do not imply that collection periods equal published reporting periods.
- Preserve Bronze and Silver lineage; require source record hash and page/snapshot references on every loaded record.

### Publication behavior

Build a temporary staged database and report. Use a transaction for table creation/loading/validation. On failure, roll back, close the connection, remove the staging artifact, and publish no completed run directory. Publish atomically only after all checks pass. Never overwrite an existing run.

## 6. Tests and verification

Tests use small synthetic Silver fixtures; no network access and no dependency on the owner's live snapshot for unit tests.

Required tests:
1. Load each of the four source families and verify explicit table schemas and row counts.
2. Verify source field, score string, value-state, source-attribute, and lineage preservation.
3. Reject bad Silver manifest/output hashes, byte sizes, row counts, versions, or source/file mismatches.
4. Reject missing grain keys and duplicate MDS/claims natural keys.
5. Reject missing or duplicate Provider profiles and facility-record CCN mismatches.
6. Preserve multiple interval rows per code and verify coverage diagnostics without interval-to-period substitution.
7. Prove failed loads do not publish partial database runs and do not alter Silver inputs.
8. Compare logical schema and ordered canonical row content across two builds from the same Silver run.
9. Verify run manifests expose input and output hashes and table counts.

Codespaces verification:
- Focused TASK-0011 tests.
- Full `uv run pytest -q`.
- `uv run ruff check .`.
- `git diff --check`.
- Live build from accepted Silver run into two separate external destinations.
- Compare schemas, table counts, key diagnostics, and canonical row content across builds.
- Recompute Silver file hashes before/after and require no changes.

## 7. Implementation sequence

1. **TASK-0011a — input fixtures and contract tests:** create small synthetic Silver run fixtures and tests for manifest integrity, source-file contracts, and preservation. Tests must fail for unsupported inputs before loader implementation.
2. **TASK-0011b — minimal DuckDB schema and loader:** add the dependency range, explicit table definitions, transactional loading, and run manifest.
3. **TASK-0011c — join integrity and diagnostics:** implement Provider cardinality checks, natural-key checks, and interval-coverage diagnostics.
4. **TASK-0011d — atomic publication and live verification:** staged publication, failure cleanup, deterministic logical comparison, and live Silver immutability verification.

Keep changes incremental and each implementation slice reviewable. Do not add a generic data-ingestion framework or unrelated cleanup.

## 8. Acceptance criteria

- [x] Accepted Silver input manifest, hashes, sizes, row counts, and schema versions are verified before loading.
- [x] Four source-family tables preserve all Silver records, source values, value states, and lineage without cross-family score joins.
- [x] MDS/claims natural keys and Provider CCN uniqueness are enforced.
- [x] Every facility measure row resolves to exactly one Provider row.
- [x] Multiple collection intervals per measure code are preserved and separately diagnosed.
- [x] Database run metadata records input/output provenance, versions, counts, hashes, and validation results.
- [x] Failed runs publish no partial database and leave Silver inputs unchanged.
- [x] Two builds from identical Silver input have matching logical schemas, row counts, key diagnostics, and canonical row content.
- [x] CI verification passed: 99 tests and Ruff. Live logical-content reproducibility and retained Silver input integrity were verified as recorded below.
- [ ] A separate live `git diff --check` result and a timestamped pre/post Silver hash inventory were not retained in the owner-verification transcript; neither was reported as failing.
- [x] Owner reviews and explicitly accepts TASK-0011.

## 9. Owner gate

TASK-0011 is owner-authorized. This authorization covers the four accepted Silver source families, DuckDB analytical storage, provenance preservation, source-key validation, Provider join integrity, interval coverage diagnostics, and atomic publication.

It does not authorize benchmarks, Gold analytical measures, dashboards, predictive models, P1/P2 sources, resident-level data, or changes to Bronze/Silver contracts.


## 10. Owner acceptance record — 2026-12-12

**Disposition:** The repository owner explicitly accepted TASK-0011 on 2026-12-12. The four-source DuckDB implementation and its live reproducibility evidence are accepted.

### CI evidence

- GitHub Actions run [48938184446](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48938184446) passed on implementation head `e77ea6b9fbb1c36710198d7bc7877aeceeeb316b`.
- CI reported 99 tests passed and Ruff passed.

### Live Codespaces evidence

Four completed external runs were inspected under `../snf-quality-intelligence-data/duckdb/`:

| Run | Database SHA-256 |
|---|---|
| `task-0011-live-a` | `718865fd3336585c4324c0b26cdaf14cedc04f4b98501a4ef9e1b1c9f6a85252` |
| `task-0011-live-b` | `35791a26724c55920d66ce4e3b5c7be8f7f8405d2dd302e4ed42d587d7619f52` |
| `task-0011-live-c` | `75d311a68a524c28588bf95715216e7ef1523528aa525e0c8fc9460d0d7d549f` |
| `task-0011-live-d` | `c7903e00eaa84ebb9003b9890672241006f84027b41c36f046e3b219988ecf87` |

All four runs had their database, manifest, and validation artifacts. Each run reported validation status `passed`, and each manifest's database SHA-256 matched its corresponding database file. The four physical database hashes differ, as expected for separately generated DuckDB files.

All four logical database comparisons matched, including schemas, canonical row-content fingerprints, table counts, and persisted input/validation metadata:

| Table | Rows per run | Canonical row-content SHA-256 |
|---|---:|---|
| `mds_quality_measures` | 17 | `f84e1915354ec771be5ba33373fad4b07016d4217d686ef24786a00a27202e84` |
| `medicare_claims_quality_measures` | 4 | `124f0a964b8b3492ace9c7ba72df33462a6f0068a84bbf0feee15517b0330fcf` |
| `data_collection_intervals` | 47 | `4c380b1a41b61becc67340404e8b8b99104019487eff598479478f2e9499f748` |
| `provider_information` | 1 | `f3eba92276fb109895264fe4456d054fe7ff9d37d71ec258664b9d6384c599bd` |

The recorded Silver A manifest hash was `28e1e4aafbb7ba74d1422391b0b744b06398514097c0a3fc0b0bb04bb6c44d88`; the retained Silver A manifest and its four JSONL outputs matched the hashes and byte sizes recorded by the analytical runs. Silver B's JSONL outputs also matched the recorded output hashes and byte sizes. Its manifest differed from Silver A in exactly one field, `transformed_at_utc`, reflecting a separate Silver transformation timestamp rather than different JSONL records.

The live analytical validation confirmed one Provider profile for CCN `525554`, 17 MDS and 4 claims measure codes matched to interval codes, no unmatched measure codes, no missing interval measure codes, and 47 retained interval rows.

### Evidence qualification

The owner verification transcript captured post-build Silver manifest/output hash checks against the hashes recorded by the builds, but did not retain a separate timestamped before/after hash inventory. The transcript also did not include a standalone live `git diff --check` result. These are evidence-record limitations, not observed integrity failures; the owner accepted TASK-0011 with these limitations disclosed. The automated synthetic tests include Silver immutability checks.

### Governance disposition

- TASK-0011 is owner-accepted.
- The four completed DuckDB runs remain outside Git and must be preserved.
- PR #15 is to be marked ready for review; it remains unmerged.
- No merge to `main`, deployment, benchmarks, Gold measures, dashboard expansion, forecasting implementation, P1/P2 acquisition, or changes to Bronze/Silver contracts are authorized by this acceptance.
