# TASK-0014 — Live Measure Trend Engine Evidence

**Status:** Technically complete; owner acceptance pending.  
**Evidence date:** 2026-12-12  
**Branch:** `phase-0/task-0014-trend-engine-design`  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)

## 1. Scope and result

This evidence records the bounded live build of the approved TASK-0014 descriptive trend engine. It covers only the three inventoried CMS Nursing Home archive ZIPs and the owner-accepted TASK-0013 benchmark database. The output is a separate DuckDB derivative stored outside the Git repository.

The build preserves MDS and Medicare claims as separate measure families. It does not produce deterioration classifications, forecast eligibility, predictions, causal or compliance conclusions, or an aggregate facility risk score. It is a source-linked historical observation layer for later owner-gated descriptive work.

## 2. Input identity and integrity

### Accepted TASK-0013 base database

- Path: `/workspaces/snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z/snf_quality_benchmarks.duckdb`
- SHA-256 before build: `bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3`
- SHA-256 after build: `bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3`
- Source hash unchanged: **true**

### CMS archive inputs

All four required MDS/claims source resources were present in each ZIP. Preflight `sha256sum --check` and the run manifest recorded matching hashes.

| Vintage | Archive SHA-256 | MDS CSV / target rows | Claims CSV / target rows | Processing date |
|---|---|---:|---:|---|
| 2026-06-24 | `6f937b9daf74815b02e234d3e9043b09f975e9cfc633e3bbd3811af41c46b0ef` | `NH_QualityMsr_MDS_Jun2026.csv` / 17 | `NH_QualityMsr_Claims_Jun2026.csv` / 4 | 2026-06-01 |
| 2026-08-26 | `cd828b01bb1958701a9c244d1473cb6ae9f55c825017ae01a67462c50f3b4935` | `djen-97ju_2026-08-01_NH_QualityMsr_MDS_Aug2026.csv` / 17 | `ijh5-nb2v_2026-08-01_NH_QualityMsr_Claims_Aug2026.csv` / 4 | 2026-08-01 |
| 2026-10-28 | `b456ceebba420790142cd833988bbf93e17b7610791a2ba3af6217b6d2b6df28` | `djen-97ju_2026-10-01_NH_QualityMsr_MDS_Oct2026.csv` / 17 | `ijh5-nb2v_2026-10-01_NH_QualityMsr_Claims_Oct2026.csv` / 4 | 2026-10-01 |

Across all vintages, the strict reader retained 51 target-CCN MDS source rows and 12 target-CCN claims source rows. Missing required resources, missing target rows, and source-key validation errors were not reported.

### Configuration identity

| File | SHA-256 |
|---|---|
| `config/measure_specification_boundaries.json` | `fa2150f2e740252127bb6e49745ecdc7292d90f13b045b62c7d196959394a594` |
| `config/benchmark_crosswalk.json` | `30117335aa1c615480fe04c8958e84c88c8cc6e77f1c4583843f05bfec165eb8` |

These are the hashes printed in the Codespaces preflight and recorded in the selected run manifest.

## 3. Reporting-period coverage

The source reporting periods were preserved as published; archive publication dates and processing dates were not substituted for reporting periods.

**MDS four-quarter Measure Period labels observed:**

- 2026-06-24 vintage: `2024Q3-2025Q2`, `2025Q1-2025Q4`
- 2026-08-26 vintage: `2024Q3-2025Q2`, `2025Q2-2026Q1`
- 2026-10-28 vintage: `2025Q3-2026Q2`

**Claims Measure Period labels observed:**

- 2026-06-24 vintage: `20241001-20250930`
- 2026-08-26 vintage: `20250101-20251231`
- 2026-10-28 vintage: `20250401-20260331`

Claims periods remain exact source date ranges. They were not quarterized.

## 4. Selected live output

- Run ID: `20261212T184652.440074Z`
- Run directory: `/workspaces/snf-quality-intelligence-data/duckdb/task-0014-trends/20261212T184652.440074Z/`
- Database: `snf_quality_trends.duckdb`
- Output database SHA-256: `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`
- Validation status: `passed`
- Record-key validation: `passed`
- Validation errors: none

The selected run was created after the footnote-validation correction described in Section 9. The earlier run `20261212T183318.832124Z` remains an immutable external artifact but is superseded for evidence purposes because its validation counter under-reported annual quarter footnotes. No run output or raw archive was committed to Git.

## 5. Version and canonical observation counts

Publication versions are source lineage, not independent reporting observations.

| Source family / grain | Version rows | Canonical observations |
|---|---:|---:|
| MDS quarter | 180 | 90 |
| MDS four-quarter window | 45 | 45 |
| MDS annual period | 6 | 4 |
| Medicare claims reporting period | 12 | 12 |
| **Total** | **243** | **151** |

All 151 canonical observations have resolution status `resolved`. The database contains:

1. `measure_observation_versions` — 243 source-occurrence version rows.
2. `measure_trend_observations` — 151 canonical observations.
3. `measure_trend_run_metadata` — one run metadata row.

## 6. Missingness and footnote treatment

The corrected live validation records:

| Validation measure | Count |
|---|---:|
| Source versions with at least one nonblank footnote | 6 |
| Nonblank quarter-footnote cells | 24 |
| Annual-quarter-unavailable versions (footnote 28) | 6 |
| Primary version value states marked present | 243 |
| Blank/missing primary observation values | 0 |

All 24 quarterly footnote cells in this sample contain CMS footnote 28. The six associated annual-period versions preserve the source quarter-footnote states and are marked `annual-quarter-unavailable`; no artificial quarterly scores are emitted for those annual-only records.

The `present` count describes each version's primary observation value. It does not mean that the Q1–Q4 fields of annual footnote-28 records were present. Those quarterly cells are separately preserved and counted above.

## 7. Conflicts, duplicates, specification boundaries, and claims overlap

### Publication resolution

- Cross-publication score/footnote conflicts: **0**
- Ambiguous same-publication duplicate observations: **0**
- Canonical observations resolved: **151 / 151**

Repeated publication rows remain represented in the version table; canonical observations are not inflated by publication vintage.

### MDS specification boundaries

The validator reported the following status counts across 231 MDS versions:

| Boundary status | Version count |
|---|---:|
| Before documented boundary | 50 |
| After documented boundary | 15 |
| Four-quarter window crosses a boundary | 10 |
| No documented boundary for that measure | 156 |
| **Total** | **231** |

Cross-boundary four-quarter windows are retained with an explicit boundary annotation. Quarterly arithmetic does not bridge a documented specification break.

### Claims overlaps

- Claims canonical observations with at least one overlapping period: **12 / 12**
- Recorded overlap references: **24**

All observed claims windows overlap other claims windows in this bounded sample. They remain descriptive reporting-period observations; they must not be treated as independent samples or used for period-over-period claims deltas.

## 8. Base database invariance

The selected run reports `source_tables_unchanged: true` and equal source database hashes before and after the build.

The derivative contained 8 pre-existing tables before enrichment and 11 tables after enrichment. The 8 pre-existing tables were preserved; exactly the 3 approved trend tables were added.

Pre-existing table inventory in the accepted source database:

| Table | Rows | Columns |
|---|---:|---:|
| `analytical_run_metadata` | 1 | 11 |
| `benchmark_comparisons` | 21 | 20 |
| `benchmark_run_metadata` | 1 | 16 |
| `data_collection_intervals` | 47 | 17 |
| `mds_quality_measures` | 17 | 36 |
| `medicare_claims_quality_measures` | 4 | 30 |
| `provider_information` | 1 | 21 |
| `state_us_averages` | 54 | 51 |
| **Total** | **146** | **—** |

The builder compares pre-existing table schemas and logical rows in the copied derivative against the source before publishing. No Bronze, Silver, TASK-0011, or accepted TASK-0013 source artifact was modified.

## 9. Verification and corrective regression

### Codespaces verification on the corrected implementation

Commands were run from the repository root on `phase-0/task-0014-trend-engine-design`.

| Command | Result |
|---|---|
| Focused: `PYTHONPATH=src uv run pytest tests/unit/test_archive_comparability.py tests/unit/test_measure_trends.py tests/unit/test_measure_trend_database.py -q` | 62 passed in 1.90s |
| Full: `uv run pytest -q` | 200 passed in 4.78s |
| `uv run ruff check .` | All checks passed |
| `git diff --check` | Passed; no output |

### Annual footnote reporting correction

A regression test was added for annual MDS records containing footnote 28 in the separate Q1–Q4 footnote fields. The first CI run demonstrated the defect: the regression expected 3 footnoted versions but the validator returned 0; 199 other tests passed. The production counter was then corrected to count either the primary footnote or any quarter footnote, with separate counts for quarterly footnote cells and annual-quarter-unavailable versions.

- Regression test commit: `2929e3b1b9a031a5d8d0d0bb140b9a89b218be83`
- Fix commit: `7c3de8aa275809e0e377d13e9ceb082aa57220f8`
- RED CI run 229: [expected regression failure](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49011820693)
- GREEN CI run 230: [200 tests passed and Ruff passed](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49011865817)

The corrected builder was rerun in Codespaces, producing the selected output in Section 4. The refreshed manifest reports 6 footnoted versions, 24 quarter-footnote cells, and 6 annual-quarter-unavailable versions.

## 10. Interpretation and limitations

This result is a bounded, descriptive historical data derivative for one facility and three archive vintages. It is not evidence of continuous quarterly coverage for every measure.

In particular:

- Annual footnote-28 measures do not have quarterly observations in these source records.
- Every claims observation overlaps other claims windows; those windows are not independent and no claims period delta is produced.
- Specification boundaries prevent cross-boundary quarterly arithmetic.
- No measure deterioration direction, meaningful-change threshold, forecast eligibility, model, prediction, causal conclusion, compliance determination, or aggregate facility risk score is produced.
- Additional CMS data sources, facility acquisition, dashboard work, and predictive development remain outside TASK-0014 approval.

**Technical completion conclusion:** the selected live run passed the approved source, temporal, lineage, conflict, invariance, test, and lint gates. TASK-0014 is technically complete on this feature branch.

## 11. Owner acceptance

- **Status:** Owner-accepted on 2026-12-12.
- **Approver:** Repository owner (`ZeroMorphine`).
- **Authority:** Repository-owner decision authority established in `AGENTS.md`.
- **Approval record:** The repository owner explicitly approved TASK-0014 in this conversation on 2026-12-12. No separate approval timestamp was captured.
- **Scope accepted:** The TASK-0014 design and implementation, the corrected live build and validation documented in this report, and the resulting evidence.
- **Effect:** TASK-0014 is closed as owner-accepted.
- **Not authorized by this acceptance:** Merging the feature branch to `main`; beginning TASK-0015 or TASK-0020; adding CMS sources; or broadening the approved descriptive-only scope. Each requires separate explicit owner authorization.
