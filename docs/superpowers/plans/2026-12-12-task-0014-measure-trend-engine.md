# TASK-0014 — Measure-Specific Descriptive Trend Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task. Use checkbox (`- [ ]`) syntax to track each step.

**Goal:** Build a reproducible, measure-specific historical observation layer in a separate DuckDB derivative, with period-correct MDS quarters, exact claims windows, publication provenance, and conservative conflict handling.

**Architecture:** Reuse the existing CMS archive reader and extend it to expose all target-facility source occurrences without losing within-archive duplicates. Transform those occurrences into versioned quarter/period facts and resolved canonical observations, then add the trend tables to a new copy of the accepted TASK-0013 benchmark database. Raw CMS ZIPs and generated outputs remain outside Git.

**Tech Stack:** Python 3.12+, existing DuckDB dependency, Python standard library, pytest, Ruff. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-12-task-0014-measure-trend-engine-design.md`

## Global Constraints

- Target only public facility-level CCN `525554`.
- Keep MDS and Medicare claims as separate source families.
- Use only the three inventoried CMS archive vintages and the accepted TASK-0013 database.
- Publication vintage is provenance, not an independent observation.
- MDS quarter mapping comes only from the four-quarter published `Measure Period`; Q1 is oldest and Q4 is newest.
- Preserve CMS four-quarter averages; never recompute them from quarter scores.
- Footnote 28 is annual/unavailable-quarter context; never synthesize quarterly values.
- Claims remain exact date-range periods; overlapping claims windows are not quarterized or treated as independent.
- Blank, missing, unavailable, duplicate, and conflicting values are never converted to zero or arbitrarily resolved.
- No deterioration labels, thresholds, forecast, causal/compliance inference, aggregate risk score, UI, or new source.
- Keep raw ZIPs, generated databases, and run artifacts outside Git. Do not modify Bronze, Silver, TASK-0011, or TASK-0013 source artifacts.
- Owner acceptance is a separate final gate; do not merge to `main` or start TASK-0015/TASK-0020.

## Review Focus

1. **A change-only ZIP lacks a measure CSV:** fail the bounded run with the vintage, family, and missing resource; do not silently interpret absence as zero rows. Test in Task 1.
2. **Malformed or non-four-quarter MDS `Measure Period`:** reject instead of guessing quarter assignments from processing dates or collection intervals. Test in Task 2.
3. **Footnote 28 or blank quarter cells:** emit annual/period context only for documented annual data; preserve blanks as missing. Test in Task 2.
4. **Repeated or conflicting quarter values and duplicate keys:** collapse only identical cross-publication occurrences; preserve all versions and suppress unresolved canonical values. Test in Task 2.
5. **Specification boundaries and overlapping claims periods:** annotate breaks and overlaps; never calculate a cross-boundary quarter difference or a claims period delta. Test in Task 2.

---

### Task 1: Expose source archive occurrences through the existing reader

**Files:**
- Modify: `src/snf_quality_intelligence/archive_comparability.py`
- Test: `tests/unit/test_archive_comparability.py`

**Interface:**
- Add `read_archive_measure_rows(archives: Sequence[tuple[str, str | Path]], *, ccn: str) -> dict[str, Any]`.
- Return sorted archive metadata (vintage, ZIP path, ZIP SHA-256) and MDS/claims source filename, full required measure rows, source row number, natural key, and duplicate-key status.
- Reuse `_member_for_dataset`, the existing CSV/key validation in `_read_dataset`, and the existing ZIP hashing logic. Do not add a second CSV parser.
- Unlike the diagnostic comparator, this strict reader must fail if either selected archive lacks its MDS or claims file.

- [x] **Step 1: Write failing tests.** Add tests for preserving all target rows including duplicate-key rows; returning archive hash, filename and source row number; rejecting invalid CCN, duplicate vintage labels, missing MDS/claims file, ambiguous source CSVs, and malformed required fields.
- [x] **Step 2: Run the new tests and confirm they fail.**

Run: `uv run pytest tests/unit/test_archive_comparability.py -q`  
Expected: failures for the missing public reader/API, with existing comparator tests still collected.

- [x] **Step 3: Implement the smallest shared-reader change.** Extend the internal read result to expose grouped rows and row numbers while preserving the current comparator's unique-key and summary behavior. Implement the strict public wrapper using those same helpers.
- [x] **Step 4: Run the focused archive tests.**

Run: `uv run pytest tests/unit/test_archive_comparability.py -q`  
Expected: all archive tests pass.

- [x] **Step 5: Commit this slice.**

```bash
git add -- src/snf_quality_intelligence/archive_comparability.py tests/unit/test_archive_comparability.py
git diff --cached --check
git commit -m "feat: expose CMS archive measure occurrences"
```

**Task 1 execution record — 2026-12-12**

- RED: commit `1f0215013dcb760244a69eb66a2db3d575bf0e28`; GitHub Actions run 175 showed 12 new strict-reader tests failing at the absent API while the existing 150 tests passed.
- GREEN: implementation commit `e09b45082de7ac75f735559d4d8e7ea2794c6116`, followed by clarity refactor `7c7e59aa53703f108d8dfc6c718b46f2680a7afe`; run 177 passed 162 tests and Ruff.
- Shared archive parser remains the only CSV ingestion path. Existing comparator tests verify that its prior comparison behavior is retained.
- Verification adaptation: the available GitHub connection provides branch file edits and Actions, not a checked-out worktree or shell. The target test module ran within the full `uv run pytest` suite; a separate focused-only invocation was unavailable. No external CMS archives or databases were read or modified in this task.

### Task 2: Normalize quarter/period observations and resolve publication versions

**Files:**
- Create: `config/measure_specification_boundaries.json`
- Create: `src/snf_quality_intelligence/measure_trends.py`
- Test: `tests/unit/test_measure_trends.py`

**Interfaces:**
- `load_specification_boundaries(path: str | Path) -> dict[str, Any]`
- `build_measure_observation_versions(archive_data: Mapping[str, Any], boundaries: Mapping[str, Any]) -> list[dict[str, Any]]`
- `resolve_measure_trend_observations(versions: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]`
- Version records carry source family, CCN, measure code/description, resident type, observation grain/period, original Measure Period, quarter slot, raw score/footnote values, value state, archive vintage/hash, source file/row, processing date, and specification segment.
- Canonical records carry the exact observation key, resolved value or null, resolution status, occurrence count, retained version references, applicable specification segment, claims-overlap diagnostics, and eligible MDS quarter arithmetic difference (as a Decimal-preserving string).
- Per-measure references and versions are read from the existing `config/benchmark_crosswalk.json`; the new boundary config adds only the five dated MDS splits. Claims versions are retained without inferred date segmentation.

- [x] **Step 1: Write failing tests.** Cover:
  - Mapping `2025Q3-2026Q2` Q1–Q4 to 2025Q3, 2025Q4, 2026Q1, 2026Q2; reject malformed, reversed, and non-four-quarter periods.
  - Preserving `Four Quarter Average Score` as its own rolling-window observation without recomputing it.
  - Footnote 28 annual handling for measures 454/472: emit one `mds_annual_period` observation from the published four-quarter value, retain all Q1–Q4 footnotes, and emit neither quarter rows nor a duplicate `mds_four_quarter_window` row; blank quarter cells remain missing.
  - Blank versus numeric zero; raw footnotes; duplicate natural keys within one archive.
  - Identical repeated quarter values across archives collapsing to one canonical value with all provenance retained.
  - Different repeated values or footnotes producing an unresolved conflict with no selected canonical score.
  - Exact claims periods, overlap annotations, and no claims quarterization/delta.
  - Specification-segment assignment at 2026-01-01 for MDS codes 401, 451, 479, 480 and the legacy/hybrid boundary for 481; reject quarter deltas across a boundary.
  - MDS quarter differences only for present, consecutive, no-footnote values in the same specification segment.

- [x] **Step 2: Run the tests and confirm they fail.**

Run: `uv run pytest tests/unit/test_measure_trends.py -q`  
Expected: failures for the absent module/API and behavior.

- [x] **Step 3: Add the minimal specification-boundary configuration.** Record only the five documented 2026-01-01 boundaries and their before/after technical specification references and rationale, sourced from `docs/CMS_MEASURE_COMPARABILITY.md` and `config/benchmark_crosswalk.json`. Do not add future unsupported observations.

- [x] **Step 4: Implement mapping and conservative resolution.** Parse MDS Measure Period as exactly four contiguous quarters; map Q1 oldest through Q4 newest. For non-annual MDS rows, emit four quarter-slot observations plus one separate `mds_four_quarter_window` value; for footnote 28 annual rows, emit exactly one `mds_annual_period` value from the published four-quarter field and retain the four quarter-footnote states without manufacturing Q slots or a duplicate window row. Parse claims start/end from exact period labels only. Resolve identical source occurrences; keep conflicts and in-archive duplicates unresolved. Annotate specification boundaries and claims overlap. Use `Decimal` for any eligible MDS arithmetic and serialize without float conversion; do not generate thresholds or interpretations.

- [x] **Step 5: Run the focused trend tests.**

Run: `uv run pytest tests/unit/test_measure_trends.py -q`  
Expected: all trend transformation tests pass.

- [x] **Step 6: Commit this slice.**

```bash
git add -- config/measure_specification_boundaries.json src/snf_quality_intelligence/measure_trends.py tests/unit/test_measure_trends.py
git diff --cached --check
git commit -m "feat: normalize measure-specific historical observations"
```

**Task 2 execution record — 2026-12-12**

- RED: commit `c3ea1c0f6ab45f7183c5d044f530507c06041497`; [CI run 182](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49006643700) produced 21 expected failures for the absent trend module while all 162 existing tests passed.
- GREEN: implemented exact four-quarter MDS mapping, separate rolling-window values, annual footnote-28 handling, exact claims date ranges, cross-publication resolution, same-publication duplicate ambiguity, claims overlap annotations, dated MDS specification segmentation, and guarded Decimal quarter differences.
- Specification lineage is sourced from the existing benchmark crosswalk for both measure families. The new config contains only the five reviewed 2026-01-01 MDS boundaries; claims specification versions are preserved but not assigned unsupported date boundaries.
- Additional review tests cover overlapping MDS windows inside one publication, footnote-only revisions, cross-publication conflict flags, and high-precision Decimal arithmetic.
- Final verification: [CI run 195](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49007541219) passed **187 tests** and Ruff.
- The connected GitHub environment exposed Actions verification, not a checked-out worktree or shell; a standalone focused-only pytest command and live external CMS archive execution were not available. The full CI suite includes all TASK-0014 normalization tests. No external archive or database was read or modified in Task 2.

### Task 3: Publish a separate trend-enriched DuckDB derivative

**Files:**
- Modify: `src/snf_quality_intelligence/measure_trend_database.py`
- Modify: `tests/unit/test_measure_trend_database.py`

**Interface:**
- `build_measure_trend_database(base_database: str | Path, archives: Sequence[tuple[str, str | Path]], boundary_config: str | Path, output_run_dir: str | Path) -> Path`
- `main(argv: Sequence[str] | None = None) -> int`, with `--base-database`, repeatable `--archive VINTAGE=ZIP`, `--boundary-config`, and `--output-dir`. The executable entrypoint is `python -m snf_quality_intelligence.measure_trend_database`.
- Default live base database: `../snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z/snf_quality_benchmarks.duckdb`.
- Default output root: `../snf-quality-intelligence-data/duckdb/task-0014-trends`.

- [x] **Step 1: Write failing builder integration tests.** Use a synthetic TASK-0013-like DuckDB containing all four P0 tables and three benchmark tables, plus synthetic CMS ZIPs. Assert the three trend tables, exact retained observation/version data, run metadata, source/output hashes, and unchanged schemas/logical rows for every pre-existing table. Cover missing archives/files, non-empty WAL, existing output directory, malformed source, failed trend resolution, and staging cleanup.

- [x] **Step 2: Run the integration tests and confirm they fail.**

Run: `uv run pytest tests/unit/test_measure_trend_database.py tests/unit/test_measure_trends.py -q`  
Expected: failures for missing builder behavior.

- [x] **Step 3: Implement the staged-copy builder.** Copy the accepted TASK-0013 database; add only `measure_observation_versions`, `measure_trend_observations`, and `measure_trend_run_metadata`. Keep raw source score/footnote strings in version rows; store canonical scores and differences without float conversion. Use a run transaction and external staging directory.

- [x] **Step 4: Verify immutability and atomic publication.** Fingerprint every table in the base database before/after (schema plus canonical logical rows), verify the source DB SHA-256 is unchanged, compare the copied pre-existing tables, write `run_manifest.json` and `validation.json`, then atomically publish. Refuse overwrite and remove staging artifacts on failure. All outputs must be outside the Git repository.

- [x] **Step 5: Run focused integration tests.**

Run: `uv run pytest tests/unit/test_measure_trend_database.py tests/unit/test_measure_trends.py -q`  
Expected: all trend unit and builder integration tests pass.

- [x] **Step 6: Commit this slice.**

```bash
git add -- src/snf_quality_intelligence/measure_trends.py tests/unit/test_measure_trends.py
git diff --cached --check
git commit -m "feat: publish measure trend DuckDB derivative"
```

**Task 3 execution record — 2026-12-12**

- RED: [CI run 200](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49008094454) showed the seven new builder tests failing at the absent builder module while the prior 187 tests passed.
- Builder implementation is isolated in `src/snf_quality_intelligence/measure_trend_database.py`; period logic remains in `measure_trends.py`. This keeps DuckDB publication orchestration separate from source-period semantics.
- The builder requires the exact three inventoried vintages and distinct ZIP paths; it reuses the shared strict archive reader and fails closed for missing MDS/claims resources or unmapped measure/resident-type pairs.
- Publication copies the accepted TASK-0013 database into an external same-filesystem staging directory, adds exactly the three approved tables, stores raw scores/footnotes as strings, stores JSON provenance, and uses a DuckDB transaction.
- It fingerprints every pre-existing base table's schema and logical rows, verifies the copied and enriched database retain all seven TASK-0013 tables unchanged, verifies new-table row counts, checks the base database/WAL plus archive/config/crosswalk hashes immediately before publish, and atomically renames the completed run directory. Failure rolls back the DuckDB transaction and removes staging.
- CLI coverage runs `python -m snf_quality_intelligence.measure_trend_database` with explicit archive arguments.
- Final verification: [CI run 217](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49009246302) passed **198 tests** and Ruff.
- Final hardening added unique archive-path enforcement, persisted-row-count assertions, and a final pre-publication re-hash of the base DB, ZIPs, boundary config, and crosswalk. The latest [CI run 223](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49009408319) passed **199 tests** and Ruff.
- Execution adaptation: the connected GitHub environment provides branch edits and Actions, not the Codespaces worktree or external data directory. The full CI run includes both focused test modules; the explicitly isolated pytest command was not run. No live CMS ZIP or TASK-0013 database was read, and no production/external DuckDB derivative was created. Task 4 remains the live evidence gate.

### Task 4: Live Codespaces verification and evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md`
- Modify: this plan's execution record/checklist only.

**Live inputs:**
- Accepted TASK-0013 database above.
- Three inventoried CMS ZIPs under `/workspaces/snf-quality-intelligence-data/cms-archives/`; verify the expected SHA-256 values from `docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md` before using.
- External output root `/workspaces/snf-quality-intelligence-data/duckdb/task-0014-trends/`.

**Current execution status — 2026-12-12:** Steps 1–5 are not yet executed. The connected GitHub environment cannot access the Codespaces external data directory or its shell. Do not create the evidence report until the actual Codespaces run returns its input/output hashes and validation results.

The expected input hashes, sourced from the owner-accepted TASK-0013 evidence and the historical archive inventory, are:

- TASK-0013 benchmark database: `bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3`
- 2026-06-24 CMS ZIP: `6f937b9daf74815b02e234d3e9043b09f975e9cfc633e3bbd3811af41c46b0ef`
- 2026-08-26 CMS ZIP: `cd828b01bb1958701a9c244d1473cb6ae9f55c825017ae01a67462c50f3b4935`
- 2026-10-28 CMS ZIP: `b456ceebba420790142cd833988bbf93e17b7610791a2ba3af6217b6d2b6df28`

After the branch is checked out cleanly in Codespaces, execute from the repository root:

```bash
set -euo pipefail

test -z "$(git status --porcelain)" || {
  echo "Stop: Codespaces worktree is not clean." >&2
  exit 1
}
git fetch origin
git switch phase-0/task-0014-trend-engine-design
git pull --ff-only origin phase-0/task-0014-trend-engine-design
test "$(git branch --show-current)" = "phase-0/task-0014-trend-engine-design"
test -z "$(git status --porcelain)"

BASE_DB="../snf-quality-intelligence-data/duckdb/task-0013-benchmarks/20261212T070250.021077Z/snf_quality_benchmarks.duckdb"
ARCHIVE_DIR="../snf-quality-intelligence-data/cms-archives"

printf '%s  %s\n' \
  'bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3' "$BASE_DB" \
  | sha256sum --check -

printf '%s  %s\n' \
  '6f937b9daf74815b02e234d3e9043b09f975e9cfc633e3bbd3811af41c46b0ef' "$ARCHIVE_DIR/nursing-homes_2026-06-24.zip" \
  'cd828b01bb1958701a9c244d1473cb6ae9f55c825017ae01a67462c50f3b4935' "$ARCHIVE_DIR/nursing-homes_2026-08-26.zip" \
  'b456ceebba420790142cd833988bbf93e17b7610791a2ba3af6217b6d2b6df28' "$ARCHIVE_DIR/nursing-homes_2026-10-28.zip" \
  | sha256sum --check -

sha256sum config/measure_specification_boundaries.json config/benchmark_crosswalk.json
PYTHONPATH=src uv run python -m snf_quality_intelligence.measure_trend_database
```

Record the actual config/crosswalk hashes and CLI JSON output in the evidence report. A mismatch must stop the run; do not fetch substitute archives.

- [ ] **Step 1: Verify the branch, clean worktree, base database, all three archive hashes, and boundary-config hash.** Stop on any mismatch; do not fetch replacement vintages or expand source scope without owner review.

- [ ] **Step 2: Run the live builder.** Record CLI success, output path, validation counts, conflicts, unresolved duplicates, specification segments, claims overlaps, base database SHA-256 before/after, and output database SHA-256.

- [ ] **Step 3: Run repository verification.**

```bash
PYTHONPATH=src uv run pytest tests/unit/test_archive_comparability.py tests/unit/test_measure_trends.py tests/unit/test_measure_trend_database.py -q
uv run pytest -q
uv run ruff check .
git diff --check
```

Expected: focused and full tests pass, Ruff passes, and diff check is clean.

- [ ] **Step 4: Write an evidence report.** Include exact input archive/base DB hashes, periods, source row counts, observation/version counts by family and grain, blank/footnote/duplicate/conflict counts, specification boundary diagnostics, overlapping claims windows, output table counts, P0/TASK-0013 table invariance, output hash, and exact verification outputs. State that this is descriptive history only and does not establish deterioration or forecast eligibility.

- [ ] **Step 5: Review and commit only the evidence report and plan status.** Keep all raw ZIPs and generated DuckDB/run files outside Git.

## Completion Gate

TASK-0014 is technically complete only when all selected archive inputs pass hash/source-contract validation, quarter/period mapping and version resolution pass, every original TASK-0013 table remains unchanged in the derivative, the live external database is published with hashes and evidence, and focused/full tests, Ruff, and diff check pass. Owner acceptance remains a separate gate. TASK-0015 and TASK-0020 must not begin from an unaccepted TASK-0014 result.

## Explicit Owner Boundary

The approved design authorizes only the bounded three-archive history for CCN `525554`, the accepted TASK-0013 database derivative, and the descriptive measures described in the spec. It does not authorize additional CMS sources, new facility data, Bronze/Silver/TASK-0011/TASK-0013 mutation, dashboards, prediction, deterioration thresholds, or merge to `main`.
