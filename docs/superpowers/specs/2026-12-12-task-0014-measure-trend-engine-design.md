# TASK-0014 — Measure-Specific Descriptive Trend Engine

**Status:** Design proposal for owner approval  
**Owner-selected approach:** A — quarter-native MDS history in a separate DuckDB derivative  
**Base:** Accepted TASK-0013 branch and benchmark-enriched database  
**Target facility:** Bethel Home — Miravida Living, CCN `525554`

## 1. Intent

Create a reproducible, measure-specific historical data layer that turns the available CMS archive snapshots into period-correct observations for descriptive analysis. The output will be a new DuckDB derivative of the accepted TASK-0013 benchmark database. The accepted TASK-0013 database and the original TASK-0011 P0 database remain read-only.

The engine is a historical data preparation and descriptive-query layer. It is not a deterioration detector, clinical decision system, prediction engine, or dashboard.

## 2. Product constraints and non-goals

- Use public facility-level CMS data for CCN `525554` only.
- Keep MDS and Medicare claims as separate source families.
- Retain source reporting periods, archive vintages, processing dates, footnotes, missingness, specification metadata, and SHA-256 provenance.
- Treat an archive publication as a source version, not a new measure observation.
- Never count a repeated quarter or repeated reporting window as a new independent observation.
- Never convert blank, unavailable, suppressed, or ambiguous values to zero.
- Do not interpolate missing quarters, infer resident-level outcomes, or compute an aggregate facility score.
- Do not add sources, dependencies, a dashboard, a model, forecast eligibility, deterioration direction, meaningful-change thresholds, or causal/compliance claims.
- Keep all raw ZIPs, generated databases, and run artifacts outside Git.

## 3. Approaches considered

### A. Quarter-native MDS history in a separate DuckDB derivative — selected

Expand the four published MDS quarterly score fields into explicit calendar-quarter observations, while retaining the original four-quarter window and publication-version records. Keep claims as exact full reporting-period observations. Reconcile repeated observations conservatively, annotate specification boundaries, and publish the results in a new database copied from TASK-0013.

This reuses the existing DuckDB architecture and gives later descriptive and presentation tasks a queryable, source-linked contract.

### B. JSON-only history report — not selected

A JSON artifact would be smaller initially, but the later dashboard and other analyses would need to parse and reimplement the same temporal and deduplication rules. It does not provide the reusable analytical layer requested by the project roadmap.

### C. Add history directly to the accepted TASK-0013 database — rejected

This would mutate an already accepted task artifact and blur the evidence boundary between benchmark and trend runs. A separate derivative preserves a reproducible baseline and allows independent validation.

## 4. Source and temporal contract

### Inputs

1. The accepted TASK-0013 benchmark-enriched database:
   `/workspaces/snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z/snf_quality_benchmarks.duckdb`
2. The three retained CMS Nursing Home archive ZIPs outside Git:
   - `/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-06-24.zip`
   - `/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-08-26.zip`
   - `/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-10-28.zip`

These are the three already inventoried vintages, not a claim of continuous archive coverage. Each selected ZIP must contain both the MDS and claims source files. A missing file in a change-only ZIP is not an empty dataset or a zero-row observation: this bounded run must fail closed and report the missing resource rather than silently dropping history. Supporting inherited resources from other archive vintages is a separate extension.

The existing `archive_comparability.compare_archive_vintages` reader should be reused for ZIP integrity, target-CCN filtering, source keys, duplicate-key detection, archive hashes, source filenames, processing dates, score fields, and footnotes. Do not introduce a second general-purpose CMS archive parser.

### MDS quarter mapping

The MDS PDC contract publishes Q1–Q4 individual quarterly scores and a `Measure Period` in `yyyyQq-yyyyQq` form describing the four-quarter range. The CMS Five-Star Technical Users’ Guide describes Q1–Q4 as the four most recent quarters and explains that the published four-quarter value is denominator-weighted. Therefore:

- Parse and validate that each `Measure Period` spans exactly four contiguous calendar quarters.
- Map Q1 to the first (oldest) quarter in that range, Q2 to the next, through Q4 as the last (most recent) quarter.
- Reject malformed or non-four-quarter periods; do not guess a quarter from processing date or collection interval.
- Preserve each quarter score and its own footnote as source values.
- Preserve `Four Quarter Average Score` as a separate rolling-window value. Do not recompute it by averaging Q1–Q4: the CMS calculation weights quarterly values by eligible-resident denominators that are not present in this file.
- Preserve the original `Measure Period` on every expanded quarter row so every quarter can be traced to the CMS record that supplied it.

### Annual-only MDS measures

CMS footnote 28 means the measure is annual and individual quarterly data is unavailable; the current dictionary identifies this as applying to the flu-vaccination measures. For a record carrying footnote 28 on its quarter fields:

- Do not emit four artificial quarterly observations.
- Emit one annual/measure-period observation from the published four-quarter value and preserve its footnote.
- Preserve the Q1–Q4 footnote states in source-version evidence.

Blank quarter cells without footnote 28 remain blank/missing; they are not assumed to be annual.

### Medicare claims

Claims measures are not split into Q1–Q4 in the accepted source contract. Retain one observation per exact source `Measure Period` date range, with adjusted, observed, and expected scores and the score footnote. Parse the exact start/end dates for ordering and overlap checks, but never quarterize or interpolate a rolling claims window.

When claims periods overlap, record the overlap relationship and retain the periods as overlapping descriptive windows. Do not calculate a period-over-period delta or treat overlapping windows as independent observations.

## 5. Repeated observations, revisions, and missingness

Retain every source occurrence in a version table with at least:

- Source family, CCN, measure code, description, and resident type.
- Observation grain: `mds_quarter`, `mds_four_quarter_window`, `mds_annual_period`, or `claims_reporting_period`.
- Calendar-quarter or exact period label, period start/end, original `Measure Period`, and Q slot when applicable.
- Raw score string(s), observed/expected claims score strings, raw footnote(s), and explicit value state.
- Archive vintage, archive SHA-256, source CSV filename, source processing date, and source record status.
- CMS specification reference/version and any applicable series-boundary annotation.

A canonical observation is resolved only when all source occurrences for the same facility, measure, resident type, observation grain, and exact observation period agree on the score and relevant footnote state. Identical occurrences collapse to one canonical observation with an occurrence count and links to all versions. If any occurrence differs, mark the canonical observation as a revision/conflict, expose no selected score in the canonical row, and retain all raw versions for review. Do not silently choose the latest archive or average conflicting values.

Duplicate natural keys within one archive remain ambiguous, consistent with TASK-0007. They must not be promoted as valid canonical scores.

Only the following value-state distinctions are required in this task: present, blank/missing, annual-quarter-unavailable (footnote 28), duplicate-key-ambiguous, and cross-publication-conflict. Other CMS footnotes are retained verbatim and are not reinterpreted unless the existing documentation expressly defines them.

## 6. Specification boundaries and descriptive changes

Use the existing measure-level specification review in `docs/CMS_MEASURE_COMPARABILITY.md` and specification/version references in `config/benchmark_crosswalk.json`. Add one small, version-controlled `config/measure_specification_boundaries.json` only for explicit effective-date boundaries that the descriptive engine must enforce.

The current archive range includes MDS version boundaries effective 2026-01-01 for codes 401, 451, 479, 480, and the legacy-to-hybrid change for code 481. The boundary configuration must state the before/after references, effective date, and reason from the existing project evidence. Assign quarter observations to the applicable segment by their calendar-quarter start; do not connect changes across a specification boundary. A four-quarter summary spanning a boundary is retained but marked as crossing that boundary. Code 481 remains split at its legacy-to-hybrid boundary; it must not be stitched. Future lifecycle events for code 410 and retired measures 409/472 are documented but lie beyond the latest archived quarter in this bounded run; no future observation is fabricated.

For MDS quarterly observations, a raw numeric quarter-to-prior-quarter difference may be recorded only when:
- Both canonical observations are resolved and present, with no nonblank footnote.
- They are exactly consecutive calendar quarters for the same measure and resident type.
- Both belong to the same documented specification segment.

The difference is an arithmetic score-point change only. It must not be labelled as improvement, deterioration, risk, or clinical significance. No threshold, trend classification, smoothing, statistical inference, or forecast is produced. Do not compute changes between overlapping four-quarter averages or between overlapping claims periods.

## 7. Output and implementation boundary

Create a separate, run-specific output under:

`/workspaces/snf-quality-intelligence-data/duckdb/task-0014-trends/<run-id>/`

The published run contains:

- `snf_quality_trends.duckdb`: a copy of the accepted TASK-0013 benchmark database plus the minimum trend objects.
- `run_manifest.json`: base database hash, archive paths/vintages/hashes, source filenames, processing dates, output hash, counts, and schema/version information.
- `validation.json`: source-presence, record-key, temporal mapping, deduplication, conflicts, missingness, and specification-boundary results.

Minimum DuckDB additions:

1. `measure_observation_versions`: append-only source-occurrence facts; one row per actual quarterly or period observation per archive occurrence.
2. `measure_trend_observations`: canonical measure-period/quarter observations, resolution status, version/occurrence count, and eligible descriptive quarter change.
3. `measure_trend_run_metadata`: run identity, base database and archive hashes, counts, and validation status.

The builder copies the TASK-0013 database and adds only these objects. It verifies the original base database hash before/after, and verifies that every pre-existing TASK-0013 table schema and logical row set is unchanged in the derivative. Publish atomically only after validation; refuse overwrite and remove staging artifacts on failure.

Use DuckDB already in the project, Python standard library for ZIP/JSON/date/Decimal handling, and existing project modules. No new runtime or development dependencies. Raw ZIPs, generated database files, and run outputs remain outside Git.

## 8. Tests and acceptance criteria

Tests must use small synthetic CMS ZIPs and a synthetic TASK-0013 DuckDB copy. They must cover:

1. Q1–Q4 map to the exact four quarters in a valid `Measure Period`; malformed, reversed, or non-four-quarter periods fail closed.
2. Footnote 28 produces one annual observation and no quarter observations.
3. A blank score is missing, not zero; raw footnotes remain preserved.
4. Claims remain exact date-range observations; overlapping windows are flagged and never quarterized.
5. Identical repeated quarter/period occurrences collapse without losing provenance; differing values/footnotes and duplicate keys are flagged and never arbitrarily resolved.
6. Specification boundaries split a series and prevent cross-boundary changes.
7. A missing MDS or claims file in a selected archive fails closed.
8. The base TASK-0013 database hash and every existing table schema/logical row set remain unchanged; partial output is not published on failure.
9. Run manifest and validation outputs retain hashes, source versions, counts, and warnings.

Live Codespaces acceptance must verify the three retained archive ZIPs and accepted TASK-0013 database, then run focused tests, full `uv run pytest -q`, `uv run ruff check .`, and `git diff --check`. The final evidence report records what was actually executed and the exact output database/source hashes.

## 9. Explicit non-goals and owner boundary

TASK-0014 does not authorize additional CMS datasets, broader facility acquisition, changes to Bronze/Silver/P0 contracts, dashboard work, prediction, deterioration thresholds, measure eligibility decisions, or merge to `main`. TASK-0020 remains the owner-gated task for deterioration definitions and predictive eligibility.

## 10. References

- CMS Nursing Home Data Dictionary, October 2026, Table 11 (MDS quarter fields and four-quarter Measure Period) and Table 15 (footnote 28): https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf
- CMS Design for Care Compare Nursing Home Five-Star Quality Rating System: Technical Users’ Guide, September 2026 (four most recent quarters, denominator-weighted MDS four-quarter value, full-year claims windows): https://www.cms.gov/Medicare/Provider-Enrollment-and-Certification/CertificationandComplianc/downloads/usersguide.pdf
- CMS MDS Quality Measures dataset `djen-97ju`: https://data.cms.gov/provider-data/dataset/djen-97ju
- CMS Medicare Claims Quality Measures dataset `ijh5-nb2v`: https://data.cms.gov/provider-data/dataset/ijh5-nb2v
- CMS MDS Quality Measures User’s Manual / version announcements: https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures
- Existing project measure-level evidence: `docs/CMS_MEASURE_COMPARABILITY.md`
