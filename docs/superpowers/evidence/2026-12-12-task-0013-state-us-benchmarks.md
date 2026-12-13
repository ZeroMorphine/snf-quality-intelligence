# TASK-0013 — CMS State and U.S. Benchmark Evidence

**Execution date:** 2026-12-12  
**Repository:** `ZeroMorphine/snf-quality-intelligence`  
**Branch:** `phase-0/task-0013-benchmark-design`  
**Target facility:** Bethel Home — Miravida Living, CCN `525554`  
**Status:** Technical verification complete; owner-accepted on 2026-12-12.

## 1. Scope and outcome

TASK-0013 added one owner-authorized P1 source, CMS State US Averages (`xcdc-v8bm`), to the existing four-source P0 facility-quality foundation. The implementation captures and validates the P1 source, defines a 21-field measure crosswalk, and builds a separate benchmark-enriched copy of the accepted TASK-0011 DuckDB database.

The live result contains 21 measure-level mappings: 17 MDS and four Medicare claims. Their dispositions are:

| Disposition | Count | Behavior |
|---|---:|---|
| `context_only` | 20 | Retain facility, Wisconsin, and national values; do not calculate signed deltas. |
| `suppressed` | 1 | Expose no numeric facility or benchmark values. |
| `comparable` | 0 | No signed facility-minus-benchmark difference is currently supported. |

The single suppressed entry is MDS measure `481` (long-stay antipsychotic use). Its P0 reporting period crosses the legacy-MDS to hybrid-measure transition effective 2026-01-01, and the P1 row does not identify its measure period or specification. The remaining entries retain values without claiming that their time windows or measure specifications are equivalent.

This is deliberately conservative. A matching P0/P1 processing date does not establish reporting-period equivalence. The CMS P1 file publishes a Processing Date but no benchmark measure-period field. No aggregate risk score, ranking, forecast, causal or compliance inference is produced.

## 2. CMS source capture

| Attribute | Captured value |
|---|---|
| Dataset | State US Averages (`xcdc-v8bm`) |
| Resource | `https://data.cms.gov/provider-data/sites/default/files/resources/3bd9173f7d1e1e3d9ebc7dc15a0c2a6f_1795025716/NH_StateUSAverages_Nov2026.csv` |
| Source release | 2026-12-02 |
| Source modified | 2026-11-01 |
| Source issued | 2025-07-01 |
| P1 processing date | 2026-11-01 |
| Retrieved UTC | 2026-12-12T06:36:09.728598+00:00 |
| External snapshot | `/workspaces/snf-quality-intelligence-data/state-us-averages/20261212T063609.728598Z` |
| Validation | Passed; 54 geography rows × 51 columns; exactly one WI and one NATION row; one consistent processing date |

### Captured source-file integrity

| File | Bytes | SHA-256 |
|---|---:|---|
| `metadata.json` | 2,641 | `36767c8dbb3f61f0598d1f192ed01f00375e4702bd71a48f62f0b25ed6f81a38` |
| `state_us_averages.csv` | 22,553 | `bbba4a1ba93700ce8c5f7b50fbb13098d5cf4fe1115099808742ae9dbb182cb5` |
| `nursing_home_data_dictionary.pdf` | 1,881,053 | `4b8494a2e1cd6db64215197dd4be18f5e3206b8f167bf25cf19a72954b135c07` |

The captured data dictionary itself contains a version-label discrepancy: its cover identifies October 2026, while the Table 3 page 13 footer identifies June 2026. The exact PDF bytes are retained externally and identified by the hash above; this discrepancy is not treated as evidence that P1 measure specifications or reporting periods align with P0.

The validated source has 54 geography records, including WI and NATION. Non-quality-measure fields such as ratings, staffing, deficiencies, and fines are retained in the source table for provenance but are not crosswalked as quality measures.

## 3. Measure crosswalk

The authoritative field-level mapping is `config/benchmark_crosswalk.json` (21 entries). It records the P1 column, P0 source family, measure code, resident type, selected P0 value field and published period, unit, specification/version reference, P0 collection-period context, temporal limitation, status, and rationale.

| P0 family | P0 codes | Mapped P1 fields | Status |
|---|---|---:|---|
| MDS | 401, 404, 406, 407, 408, 409, 410, 415, 430, 434, 451, 452, 454, 472, 479, 480 | 16 | Context-only |
| MDS | 481 | 1 | Suppressed |
| Medicare claims | 521, 522, 551, 552 | 4 | Context-only |
| **Total** | | **21** | **20 context-only; 1 suppressed** |

MDS facility values are read from `mds_quality_measures.four_quarter_average_score`; claims values are read separately from `medicare_claims_quality_measures.adjusted_score`. The MDS and claims families are never combined into one source family.

P0 MDS rows use published period `2025Q3-2026Q2`; claims rows use `20250401-20260331`. The MDS P0 collection intervals include shorter-stay measures with different collection windows. The crosswalk preserves those distinctions. It does not treat a shared processing date or similar label as proof of temporal or specification equivalence.

Crosswalk file SHA-256:

`30117335aa1c615480fe04c8958e84c88c8cc6e77f1c4583843f05bfec165eb8`

## 4. Live benchmark-enriched database

The Codespaces execution used the existing TASK-0011 database as a read-only source and published a new external copy.

| Artifact | Value |
|---|---|
| Source P0 DB | `/workspaces/snf-quality-intelligence-data/duckdb/task-0011-live-a/snf_quality.duckdb` |
| New output DB | `/workspaces/snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z/snf_quality_benchmarks.duckdb` |
| External run directory | `/workspaces/snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z` |
| New tables | `state_us_averages`, `benchmark_comparisons`, `benchmark_run_metadata` |
| P1 rows inserted | 54 |
| P1 columns retained | 51 |

The P1 table preserves the 51 source headers and stores nonblank source values as text; blank source cells remain missing (SQL NULL), not zero. The comparison table records each crosswalk disposition and rationale. The run metadata table records source identity, hashes, row counts, and status counts.

### P0 preservation

| Check | Result |
|---|---|
| Original P0 DB SHA-256 before enrichment | `718865fd3336585c4324c0b26cdaf14cedc04f4b98501a4ef9e1b1c9f6a85252` |
| Original P0 DB SHA-256 after enrichment | `718865fd3336585c4324c0b26cdaf14cedc04f4b98501a4ef9e1b1c9f6a85252` |
| Original database hash unchanged | Yes |
| Four P0 table schemas and logical rows in copied DB | Verified unchanged |
| Builder-reported `p0_table_invariance_verified` | `true` |

The enriched output database SHA-256 is:

`bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3`

Raw source files, the original TASK-0011 database, the enriched DuckDB, and the run manifest remain outside Git.

## 5. Verification

### Live Codespaces output

The builder returned:

```json
{
  "status": "success",
  "database_path": "/workspaces/snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z/snf_quality_benchmarks.duckdb",
  "run_dir": "/workspaces/snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z",
  "comparison_status_counts": {
    "comparable": 0,
    "context_only": 20,
    "suppressed": 1
  },
  "p0_table_invariance_verified": true
}
```

### Actual repository checks

| Check | Result |
|---|---|
| Focused acquisition + benchmark tests | **51 passed** in 1.28s |
| Full pytest suite | **150 passed** in 3.02s |
| Ruff | **All checks passed** |
| `git diff --check` | Passed (exit status 0) |
| Worktree before fast-forward pull | Clean |
| Branch update | Fast-forward only; no merge commit |

GitHub Actions run [48944717020](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48944717020) also completed successfully with **150 passed** and Ruff **all checks passed** on the implementation and plan state immediately preceding this live evidence capture.

The test suite includes synthetic integration tests for exact source-file hash validation, crosswalk/snapshot binding, the four P0 tables' schema and logical-row preservation, original database hash preservation, missing or malformed inputs, existing output directories, and cleanup after failures. The live Codespaces commands above additionally verified the real external P0 database and captured CMS snapshot.

## 6. Limitations and interpretation

- The CMS State US Averages source is cross-sectional. It does not provide a benchmark reporting period in the captured data contract.
- The 20 context-only entries are descriptive context, not temporally validated comparisons. No signed facility-minus-WI or facility-minus-national deltas were calculated.
- Measure-specific values must not be interpreted as causal effects, CMS compliance determinations, quality deterioration, or proof of better/worse performance.
- MDS and claims scores retain their distinct source families, value fields, published periods, populations, and units.
- This task does not establish resident-level insight, predictive validity, or forecast performance. No PHI or resident-level data were used.
- No other P1/P2 source, dashboard, predictive model, P0 pipeline modification, main-branch merge, or TASK-0014 implementation was included.

## 7. Completion status

Tasks 1–5 have been executed, the live external database has been built, source integrity and P0 invariance have been verified, and the evidence is recorded here.

**Technical completion:** verified for TASK-0013.  
**Owner acceptance:** accepted by the repository owner on 2026-12-12.  
**Next task:** TASK-0014's prerequisite gate is satisfied, but it remains unstarted. This acceptance does not authorize a merge to `main`, additional P1/P2 sources, changes to P0 contracts, predictive work, or dashboard implementation.
