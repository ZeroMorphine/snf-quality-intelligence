# TASK-0013 — State and U.S. Benchmarks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Acquire the owner-authorized CMS State US Averages snapshot and produce reproducible, measure-level Wisconsin and national benchmark context for Bethel Home only where source semantics and temporal evidence support comparison.

**Architecture:** Keep the four-source P0 ingestion, Silver contracts, and accepted TASK-0011 database unchanged. Add a source-specific standard-library acquisition/validation path for `xcdc-v8bm`, a small reviewed field crosswalk, and a new benchmark-enriched DuckDB copy. Preserve the original P0 database and publish source/generated artifacts outside Git.

**Tech Stack:** Python 3.12+, standard library (`urllib`, `csv`, `json`, `hashlib`, `decimal`, `shutil`), existing DuckDB dependency, pytest, Ruff, uv. No new dependency.

**Spec:** [TASK-0013 design](../specs/2026-12-12-task-0013-state-us-benchmarks-design.md)

## Global Constraints

- Use only public facility-level CMS data; no PHI, resident-level data, private operational records, credentials, or secrets.
- The only newly authorized source is CMS State US Averages, dataset `xcdc-v8bm`; no other P1 or P2 source is authorized.
- Preserve the four P0 source contracts and accepted TASK-0011 database; do not modify `cms_discovery.py`, `cms_ingest.py`, or `cms_silver.py`.
- Store exact CSV, metadata, and data-dictionary PDF bytes outside Git with retrieval/publication metadata, byte sizes, and SHA-256 hashes.
- Resolve the CSV resource from live CMS metadata/catalog evidence; never guess or construct a download URL. Fail closed if the current CSV resource is absent or ambiguous.
- The observed CMS baseline is 54 rows × 51 columns. Treat schema/row changes as review-required drift; do not silently relax validation.
- Retain raw CSV cell text; blank cells remain missing, never zero. Use `Decimal` for comparison arithmetic.
- Keep the benchmark table separate from P0 measure tables. Keep MDS and claims measure families separate.
- A source processing date is not, by itself, proof of reporting-period alignment.
- Calculate signed facility-minus-benchmark differences only for `comparable` crosswalk entries with documented measure, population, units, specification, and temporal evidence. `context_only` entries show values without a difference; `suppressed` entries expose no numeric comparison values.
- Do not infer whether a positive/negative difference is good or bad, make causal/compliance claims, forecast, rank facilities, or create an aggregate facility score.
- The original P0 DuckDB file must remain byte-identical. Build a new external database and verify all four P0 table schemas/logical rows are unchanged in the copy.
- No new dependency, dashboard, other P1/P2 source, or unrelated refactor.

## Review Focus

1. **CMS metadata/resource mismatch:** wrong dataset identifier, absent CSV distribution, multiple current CSV candidates, invalid URL, or bytes inconsistent with the selected release. Task 1 tests rejection.
2. **CSV/schema drift:** duplicate/missing headers, wrong field count, malformed CSV, short/long rows, unexpected dimensions. Task 2 tests rejection without rewriting source bytes.
3. **Geography/cardinality errors:** duplicate state keys, absent or duplicate `WI`/`NATION`, or inconsistent processing dates. Task 2 tests exact cardinality.
4. **Numeric/null semantics:** blank, zero, invalid, non-finite, and high-precision values. Tasks 2–3 test missingness, zero preservation, and decimal arithmetic.
5. **False measure equivalence:** similar labels with different populations, units, specifications, periods, MDS/claims families, or multiple candidate P0 rows. Task 3 tests context-only/suppressed behavior and prohibits arbitrary period selection.

---

### Task 1: Acquire the authorized CMS source and immutable evidence

**Files:**
- Create: `src/snf_quality_intelligence/cms_state_us_averages.py`
- Test: `tests/unit/test_cms_state_us_averages.py`

**Interfaces:**
- `acquire_state_us_averages(output_dir: str | Path, *, opener: Callable[..., Any] = urlopen, clock: Callable[[], datetime] = _utc_now) -> Path`
- `resolve_csv_distribution(metadata: Mapping[str, Any]) -> tuple[str, str]`, returning the exact selected resource URL and media type.
- `main(argv: Sequence[str] | None = None) -> int`, with `--output-dir` for the external capture root.
- Consume the live metadata endpoint for `xcdc-v8bm`, the metadata/catalog-selected CSV URL, and the exact official data-dictionary PDF URL verified from the CMS catalog/project registry.

- [x] **Step 1: Write failing tests.** Cover matching metadata identifier, current CSV resource resolution, exact raw-byte retention, retrieval timestamp, manifest hashes/byte sizes, wrong dataset ID, no CSV distribution, ambiguous current CSV resources, HTTP/encoding failure, repeated run ID, and existing output directory.
- [x] **Step 2: Run the tests and confirm they fail** because the module/API does not exist.

Run: `uv run pytest tests/unit/test_cms_state_us_averages.py -q`  
Expected: FAIL for missing module/API.

- [x] **Step 3: Implement the minimum source-specific adapter.** Inject opener and clock. Fetch exact metadata response bytes; require identifier `xcdc-v8bm`; resolve one current CSV distribution from CMS metadata/catalog evidence; download exact CSV and official dictionary PDF bytes. Record resolved URLs; do not synthesize them. Stage and atomically publish under `../snf-quality-intelligence-data/state-us-averages/<UTC-run-id>/`; refuse overwrite. Expose the acquisition CLI used in Task 5.
- [x] **Step 4: Write the external acquisition manifest.** Record dataset ID/title, catalog/metadata/resource/dictionary URLs, release/modified/issued/planned-update metadata, UTC retrieval time, media types, byte sizes, and SHA-256 hashes. Raw source bytes remain outside Git.
- [x] **Step 5: Run the focused tests and require PASS.**

Run: `uv run pytest tests/unit/test_cms_state_us_averages.py -q`  
Expected: PASS.

- [x] **Step 6: Commit this slice.**

```bash
git add src/snf_quality_intelligence/cms_state_us_averages.py tests/unit/test_cms_state_us_averages.py
git diff --cached --check
git commit -m "feat: acquire CMS State US Averages snapshot"
```

**Execution record (2026-12-12):**  
- RED: commit `7b1edd6` produced eight expected failures because the acquisition module was absent; 99 existing tests passed.
- GREEN: commits `66b450d` and `5533875` implement the adapter and final provenance/lint correction.
- Verification: GitHub Actions run [48940804549](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48940804549) completed successfully; full suite **108 passed**, Ruff **all checks passed**. The full suite included the new acquisition test file; it was not separately invoked as an isolated command.
- Live CMS capture remains a later Codespaces execution step; the unit tests use exact-byte fixtures and do not claim live acquisition.
- Live metadata integration correction (2026-12-12): Codespaces confirmed the current CMS metadata wraps DCAT distribution fields under `distribution[].data`. Regression commit `ab2c913` failed as expected (**1 failed, 121 passed**). Adapter correction `cc579d8` reads nested distribution data while retaining flat-metadata compatibility; Ruff formatting follow-up `51f3728` completed CI run [48942259733](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48942259733): **122 passed**, Ruff **all checks passed**. Live CMS acquisition and snapshot validation remain pending; CI used fixtures only.

### Task 2: Validate the benchmark snapshot without changing source bytes

**Files:**
- Modify: `src/snf_quality_intelligence/cms_state_us_averages.py`
- Modify: `tests/unit/test_cms_state_us_averages.py`

**Interface:**
- `validate_state_us_averages_snapshot(snapshot_dir: str | Path) -> dict[str, Any]`

- [x] **Step 1: Add failing validation tests.** Cover observed 54-row/51-column shape, unique nonblank headers, exact row widths, required geography/processing-date fields, exactly one `WI` and `NATION`, unique geography keys, valid consistent processing dates, metadata identity, duplicate headers/keys, missing WI/NATION, wrong shape, malformed CSV, blank/inconsistent dates, and hash/byte-size mismatch.
- [x] **Step 2: Run the focused tests and confirm the new assertions fail.**

Run: `uv run pytest tests/unit/test_cms_state_us_averages.py -q`  
Expected: FAIL for the new validation cases.

- [x] **Step 3: Implement read-only validation with `csv.DictReader`.** Preserve header spelling and cell strings. Validate hashes before parsing; reject schema/row drift against the approved baseline; keep blanks missing. Verify the dictionary PDF signature and record its captured URL/hash and the catalog-versus-rendered-version discrepancy.
- [x] **Step 4: Write `validation.json` beside the external snapshot.** Include status, row/column counts, ordered headers/header hash, geography keys, processing-date set, errors, and warnings. Do not rewrite raw CSV, metadata, or PDF.
- [x] **Step 5: Run the focused tests and require PASS.**
- [x] **Step 6: Commit this slice.**

```bash
git add src/snf_quality_intelligence/cms_state_us_averages.py tests/unit/test_cms_state_us_averages.py
git diff --cached --check
git commit -m "feat: validate CMS state benchmark snapshot"
```

**Execution record (2026-12-12):**  
- RED: commit `1a343be` produced 13 expected validation failures because the validator was not present; 99 existing tests passed.
- GREEN: validator implementation is in `3b49545`; the initial valid-fixture test exposed a list/tuple header-contract comparison bug, fixed in `8ce6c3d`. Formatting/import corrections and preservation of the nine Task 1 acquisition tests followed in `e0701d9`, `71da40a`, and `ef8f569`.
- Final verification: GitHub Actions run [48941487804](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48941487804) reports **121 passed** and **Ruff all checks passed**. The repository-wide suite included the focused acquisition/validation module; it was not run as a separate isolated command.
- Raw CSV, metadata, and PDF are read-only inputs. The validator writes `validation.json` and adds validation results to `manifest.json`; it does not alter the source-file bytes.
- Live CMS acquisition and validation of the actual capture remain pending a Codespaces run.

### Task 3: Define the measure crosswalk and calculate only supported comparisons

**Files:**
- Create: `config/benchmark_crosswalk.json`
- Create: `src/snf_quality_intelligence/cms_benchmarks.py`
- Test: `tests/unit/test_cms_benchmarks.py`

**Interfaces:**
- `load_benchmark_crosswalk(path: str | Path, headers: Sequence[str]) -> list[dict[str, Any]]`
- `compute_benchmark_comparisons(connection: Any, benchmark_rows: Sequence[Mapping[str, str | None]], crosswalk: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]`

- [x] **Step 1: Write failing tests.** Cover valid MDS and claims mappings, duplicate mapping keys, absent benchmark headers, unknown source family/value fields, invalid status/unit, P0 lookup with zero/one/multiple exact matches, context-only/suppressed no-delta behavior, and blank/zero/invalid/high-precision values.
- [x] **Step 2: Run the focused tests and confirm the new tests fail.**

Run: `uv run pytest tests/unit/test_cms_benchmarks.py -q`  
Expected: FAIL for missing crosswalk/API. The RED failure was confirmed by CI test collection.

- [x] **Step 3: Build the crosswalk from actual captured headers, CMS dictionary, and existing measure specification review.** Each entry records benchmark column, P0 source family, PDC measure code, resident type, exact P0 value field, exact published-period selector, unit/difference type, specification reference/version, temporal basis, status (`comparable`, `context_only`, or `suppressed`), and rationale. Include only supported quality-measure fields; exclude ratings, staffing, deficiencies, penalties, and unrelated attributes. Similar names alone do not establish equivalence.
- [x] **Step 4: Implement validation and arithmetic.** Require exactly one P0 record for the specified CCN, source family, measure code, resident type, and published period; never silently choose a latest/arbitrary row. Read exact `WI` and `NATION` values. Parse only approved mapped cells with `Decimal`. Calculate signed facility-minus-benchmark differences only for `comparable` entries; use percentage-point differences for percentage measures. Keep MDS and claims separate. Context-only returns values/reason without a difference; suppressed returns no numeric comparison values.
- [x] **Step 5: Run the focused tests and require PASS.** The new test module is included in the repository-wide CI pytest run (144 total passed); no separate single-file run was claimed.
- [x] **Step 6: Commit the crosswalk/calculation slice.**

**Execution record (2026-12-12):**  
- RED: commit `55d927f` added 22 benchmark tests before the implementation. CI run [48943454786](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48943454786) failed at collection with the expected missing `cms_benchmarks` module; the prior 122 tests remained collected.
- Crosswalk evidence: 21 quality-measure fields mapped (17 MDS and four claims). P0 MDS values use `four_quarter_average_score`; claims values use `adjusted_score`. Each entry has an exact P0 period selector, resident type, unit, and specification/version note. The P1 dictionary has no benchmark measure-period field; its Processing Date is retrieval metadata. A matching P0/P1 processing date therefore does not prove reporting-period equivalence.
- Disposition: **20 context-only, one suppressed, zero comparable**. Context-only entries retain P0/WI/NATION values without deltas. MDS measure 481 is suppressed because its P0 period crosses the legacy-to-hybrid specification boundary effective 2026-01-01 and the P1 row does not identify the benchmark definition. No raw source rows or benchmark values were committed.
- GREEN: implementation and crosswalk are in `8e7b421`; subsequent validation/style-only corrections culminated in `9c89996`. MDS and claims are queried from separate P0 tables; exact selectors and one-row cardinality are enforced; blanks/non-finite values suppress, zero is retained, and arithmetic uses `Decimal`.
- Final verification: GitHub Actions run [48944070622](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48944070622) completed successfully: **144 passed**, Ruff **all checks passed**. The test module is part of the full suite; a separate focused command remains listed for live Codespaces verification.
- This task does not establish temporal comparability for any field and deliberately produces no signed benchmark differences from this P1 vintage.

```bash
git add config/benchmark_crosswalk.json src/snf_quality_intelligence/cms_benchmarks.py tests/unit/test_cms_benchmarks.py
git diff --cached --check
git commit -m "feat: define CMS benchmark comparability crosswalk"
```

### Task 4: Publish a benchmark-enriched DuckDB copy and preserve the P0 baseline

**Files:**
- Modify: `src/snf_quality_intelligence/cms_benchmarks.py`
- Modify: `tests/unit/test_cms_benchmarks.py`

**Interface:**
- `build_benchmark_database(source_database: str | Path, snapshot_dir: str | Path, crosswalk_path: str | Path, output_run_dir: str | Path) -> Path`
- `main(argv: Sequence[str] | None = None) -> int`, with `--source-database`, `--snapshot`, `--crosswalk`, and `--output-dir` arguments.

- [x] **Step 1: Add failing integration tests.** Use a synthetic TASK-0011 DuckDB fixture. Assert new `state_us_averages`, `benchmark_comparisons`, and `benchmark_run_metadata` tables; preservation of all source headers/values as text; provenance hashes; and unchanged schemas/logical rows in all four P0 tables. Test invalid/missing source DB, failed snapshot validation, existing output directory, comparison failure, and staging cleanup.
- [x] **Step 2: Run the focused tests and confirm the new assertions fail.**

Run: `uv run pytest tests/unit/test_cms_benchmarks.py -q`  
Expected: FAIL for new builder behavior. CI run [48944327384](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48944327384) confirmed the expected RED import failure because `build_benchmark_database` was not yet implemented.

- [x] **Step 3: Implement the minimal staged-copy builder.** Hash the original P0 DB, copy it to a unique external staging directory, add the three benchmark tables to the copy, insert all 54 source rows preserving original columns/text values, write provenance and measure-level comparison results, and create an external run manifest/validation report. Keep the source DB and raw capture read-only. Expose the CLI arguments listed above.
- [x] **Step 4: Verify P0 invariance and atomic publication.** Compare P0 table schemas and canonical logical rows before/after extension; verify the original database SHA-256 is unchanged. Publish only after all checks pass; refuse overwrite; remove staging artifacts on failure. Record source DB, CSV, metadata, dictionary, and crosswalk hashes.
- [x] **Step 5: Run the focused tests and require PASS.** The benchmark integration tests are included in the repository-wide CI run; no isolated local focused run is claimed.
- [x] **Step 6: Commit this slice.**

```bash
git add src/snf_quality_intelligence/cms_benchmarks.py tests/unit/test_cms_benchmarks.py
git diff --cached --check
git commit -m "feat: publish benchmark-enriched DuckDB copy"
```

**Execution record (2026-12-12):**  
- RED: integration tests commit `c158d46` failed at collection with the expected missing `build_benchmark_database` API.
- GREEN: builder commit `17b8631`, staging cleanup correction `4a58af7`, and assertion normalization `a6a72e6`.
- Builder creates a new external copy and adds three benchmark tables; original four P0 source tables are verified by schema and canonical logical-row fingerprints before/after enrichment. The source database SHA-256 is checked before and after; P1 file hashes and crosswalk provenance are verified against the immutable snapshot.
- Test fixture verifies all 54 rows and 51 headers are preserved in `state_us_averages` as VARCHAR, blank source cells remain SQL NULL, context-only values are retained without deltas, the output DB hash is recorded, existing run directories are not overwritten, and all staging files are cleaned on failure.
- Final CI: run [48944567775](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48944567775) completed successfully with **150 passed** and **Ruff all checks passed**.
- Tests use a synthetic four-table P0 database and synthetic validated snapshot. The live TASK-0011 database and live snapshot have not yet been used to build an output database; that is Task 5.

```bash
git add src/snf_quality_intelligence/cms_benchmarks.py tests/unit/test_cms_benchmarks.py
git diff --cached --check
git commit -m "feat: publish benchmark-enriched DuckDB copy"
```

### Task 5: Live Codespaces verification and acceptance evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md`

**Consumes:**
- Completed Tasks 1–4.
- Verify this existing live P0 database path before use: `/workspaces/snf-quality-intelligence-data/duckdb/task-0011-live-a/snf_quality.duckdb`.

- [x] **Step 1: Run source acquisition in Codespaces.**

```bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.cms_state_us_averages \
  --output-dir ../snf-quality-intelligence-data/state-us-averages
```

Expected: one new immutable snapshot outside Git with current metadata, resolved URL, row/column counts, and source hashes. Review any release/dictionary discrepancy before proceeding.

- [x] **Step 2: Build the new benchmark database in Codespaces.**

```bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.cms_benchmarks \
  --source-database ../snf-quality-intelligence-data/duckdb/task-0011-live-a/snf_quality.duckdb \
  --snapshot <verified-snapshot-directory> \
  --crosswalk config/benchmark_crosswalk.json \
  --output-dir ../snf-quality-intelligence-data/duckdb/task-0013-benchmarks
```

Expected: a new external database run; original P0 DB hash unchanged; P0 schemas/rows identical; comparison statuses/counts recorded. No raw CSV, PDF, or DuckDB artifacts enter Git.

- [x] **Step 3: Run repository verification.**

```bash
PYTHONPATH=src uv run pytest tests/unit/test_cms_state_us_averages.py tests/unit/test_cms_benchmarks.py -q
uv run pytest -q
uv run ruff check .
git diff --check
```

Expected: focused tests, full suite, Ruff, and diff check all pass. Do not weaken gates.

- [x] **Step 4: Write the evidence report.** Record dataset/release metadata, retrieval time, external capture path, CSV/metadata/PDF/crosswalk/source-DB/output-DB hashes, row/column counts, field-level crosswalk results, WI/NATION validation, comparable/context-only/suppressed counts, limitations, and exact test outputs. State that benchmark differences do not establish causation or deterioration.
- [x] **Step 5: Review and commit only the evidence report.**

```bash
git add docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md
git diff --cached --check
git diff --cached
git commit -m "docs: record TASK-0013 benchmark evidence"
```


**Execution record (2026-12-12):**  
- Live source capture: `xcdc-v8bm`, released 2026-12-02, modified 2026-11-01, P1 processing date 2026-11-01; retrieved at `2026-12-12T06:36:09.728598+00:00`. External snapshot `/workspaces/snf-quality-intelligence-data/state-us-averages/20261212T063609.728598Z`; validator passed with 54 rows × 51 columns, exactly one WI and one NATION row, and one consistent processing date.
- Live database build: `/workspaces/snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z/snf_quality_benchmarks.duckdb`; 54 P1 rows; status counts 0 comparable, 20 context-only, 1 suppressed.
- P0 source DB SHA-256 before/after: `718865fd3336585c4324c0b26cdaf14cedc04f4b98501a4ef9e1b1c9f6a85252` (identical). The builder also verified schemas and logical rows in all four P0 tables. Enriched DB SHA-256: `bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3`.
- Focused Tests: **51 passed**; full suite: **150 passed**; Ruff: **All checks passed**; `git diff --check`: passed.
- Evidence report committed alone in `35632761f2112a958ff1e1988c39c6f3e8361061`: [TASK-0013 live benchmark evidence](../evidence/2026-12-12-task-0013-state-us-benchmarks.md). This plan-status update is a separate documentation-only commit.
- GitHub Actions run [48944717020](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48944717020) completed successfully with **150 passed** and Ruff **all checks passed**.
- No raw CMS files, source P0 DB, enriched DB, or other generated database artifact was committed. No main merge or unrelated P0 changes occurred.
## Completion Gate

TASK-0013 is technically complete only after live acquisition, schema validation, crosswalk, benchmark calculations, P0 invariance, external artifact hashes, focused/full tests, Ruff, diff check, and evidence review pass. Owner acceptance is a separate final gate. TASK-0014 must not begin before TASK-0013 is accepted.

## Explicit owner boundary

The 2026-12-12 approval authorizes only CMS State US Averages (`xcdc-v8bm`) for TASK-0013. It does not authorize other P1/P2 acquisition, changes to P0 acquisition/Silver contracts, predictive work, dashboard implementation, or merge to `main`.
