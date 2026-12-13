# Dashboard MVP Data Verification — Evidence

**Date:** 2026-12-12  
**Status:** Technical CI, live artifact verification, and viewport acceptance complete; keyboard-navigation acceptance remains unverified  
**Branch:** `phase-0/dashboard-mvp-verifier-reconciled`  
**Base:** `phase-0/task-0020-deterioration-eligibility-reconciled` at `66981b5bb3cd550b8706faf97c524fc502ccf60b`  
**Implementation verification head:** `a374140c2867f7c48439bfb315bdc33020935dff`  
**Reconciled code/test CI:** passed — [GitHub Actions run 49047483790](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49047483790)

## Scope

A read-only integration verifier exercises the four distinct data-loader functions used by the Streamlit Executive Overview and four pages: Facility Profile shares the Executive Overview loader; Quality Measures, Survey & Deficiencies, and Staffing & Benchmarks each use their own loader. Verification uses the explicitly selected TASK-0014 DuckDB artifact. It pins the accepted database SHA-256 and TASK-0014 run ID, validates source and crosswalk invariants, verifies that TASK-0020's 21 measure definitions remain suppressed with no numeric thresholds, and hashes the database before and after loader execution.

The command is exposed by the package module:

```bash
export PYTHONPATH="$PWD/src"
export SNF_QUALITY_DATABASE=../snf-quality-intelligence-data/duckdb/task-0014-trends/20261212T184652.440074Z/snf_quality_trends.duckdb
uv run python -m snf_quality_intelligence.dashboard_mvp_verification
```

It also accepts `--database` as an explicit path. Missing configuration, an unexpected artifact hash, inconsistent lineage, forecast/threshold promotion, a loader error, or a changed database hash results in a non-zero exit and structured JSON error.

## CI verification

GitHub Actions [run 49047483790](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49047483790) completed successfully on implementation verification head `a374140c2867f7c48439bfb315bdc33020935dff`:

- Workflow conclusion: `success`.
- Owner-side full-suite verification: **307 passed**.
- `uv run ruff check .`: **All checks passed**.
- `git diff --check`: passed.
- No changes to `pyproject.toml`, `uv.lock`, runtime dependencies, source data, or DuckDB schema in the implementation correction.

## Contract checked by the verifier

The current accepted values pinned into this integration check are:

| Contract | Expected value |
|---|---:|
| Target facility CCN | `525554` |
| TASK-0014 run ID | `20261212T184652.440074Z` |
| TASK-0014 database SHA-256 | `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead` |
| TASK-0013 source database SHA-256 | `bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3` |
| TASK-0013 benchmark run ID | `20261212T070250.021077Z` |
| TASK-0013 P1 processing date | `2026-11-01` |
| TASK-0013 crosswalk SHA-256 | `30117335aa1c615480fe04c8958e84c88c8cc6e77f1c4583843f05bfec165eb8` |
| P0 MDS / claims source rows | 17 / 4 |
| TASK-0014 publication versions / canonical observations | 243 / 151 (all 151 resolved) |
| Benchmark dispositions | 20 context-only / 1 suppressed / 0 comparable |

| Survey summary fields | 20 |
| Staffing mappings | 16 context-only / 8 facility-only |
| Staffing footnotes | 6 |
| TASK-0020 measure definitions | 21 |
| Forecast-eligible measures / thresholds established | 0 / 0 |

The verifier pins the TASK-0013 run ID, P1 processing date, and exact source crosswalk hash exposed by the existing Staffing & Benchmarks loader. Executive Overview supplies the persisted Quality Measures benchmark disposition counts (20 context-only / 1 suppressed / 0 comparable), while the staffing loader independently validates P1 run provenance. The four distinct application loaders open DuckDB read-only and close their connections. The verifier itself does not download or modify data.

## Test-first evidence

- Run [49036712028](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49036712028) showed the new contract tests failing because the verifier function was absent (7 new verifier tests failed while the previous 294 tests passed).
- Run [49037488048](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49037488048) showed the CLI regression test failing because package-module execution returned exit code 0 without invoking the verifier.
- Review tests were expanded for absent and weakened TASK-0020 safeguards. Run [49038062831](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49038062831) reproduced five fail-open cases (missing forecast flag, non-final threshold status, missing threshold, disabled owner approval, and removed no-auto-label policy); the final verifier rejects each.
- The old verifier branch depended on a separate Quality Measures benchmark-context loader that was not part of the reconciled TASK-0017 application. The first clean-chain run exposed the missing import; the revised verifier uses the actual Staffing & Benchmarks loader's TASK-0013 run ID, processing date, source hash, and source-crosswalk hash, alongside the persisted 20/1/0 benchmark disposition counts returned by Executive Overview. A stale five-item test-fixture unpack was corrected.
- The final implementation correction was committed as `a374140c2867f7c48439bfb315bdc33020935dff`. GitHub Actions run [49047483790](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49047483790) passed on that head; owner-side checks additionally recorded 307 passing tests, Ruff success, and a clean `git diff --check`.

## Live artifact verification

The accepted external TASK-0014 DuckDB artifact was tested in the owner's Codespaces workspace using the live verifier command above. The verifier returned:

- `status: passed`.
- `database_hash_unchanged: true`.
- Target CCN: `525554`; run ID: `20261212T184652.440074Z`.
- Source records: 17 MDS and 4 claims.
- Trend history: 151 canonical observations across 243 publication versions.
- Benchmark mappings: 20 context-only, 1 suppressed, 0 comparable.
- Staffing mappings: 16 context-only, 8 facility-only, six footnotes.
- Survey summary fields: 20.
- Predictive safeguards: 21 measures, 0 forecast-eligible, 0 numeric thresholds established.

## Live browser acceptance

Owner-reported manual browser inspection covered all five dashboard views:

1. Executive Overview.
2. Facility Profile.
3. Quality Measures.
4. Survey & Deficiencies.
5. Staffing & Benchmarks.

All five views rendered successfully at each of the four tested viewport widths: **320px, 768px, 1024px, and 1440px** (20/20 page-and-viewport combinations).

The database was independently hashed immediately before and after the complete live Streamlit browser session:

| Check | SHA-256 |
|---|---|
| Before browser session | `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead` |
| After browser session | `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead` |

The owner reported that `diff -u /tmp/snf-dashboard-db-before.sha256 /tmp/snf-dashboard-db-after.sha256` produced no output. The browser session therefore left the accepted DuckDB artifact unchanged.

**Keyboard-navigation status:** source inspection found Streamlit-native multipage navigation, four native selectboxes on Quality Measures, and seven expander sections across the five views. Existing AppTests exercise the selectboxes' programmatic state, but do not simulate real keyboard events. Manual browser keyboard-navigation acceptance remains unverified. Browser-console cleanliness and network-request inspection were not assessed.

## Remaining acceptance and governance

- [x] Live verifier passed against the accepted external TASK-0014 artifact.
- [x] Independent before/after DuckDB hash comparison passed for the full browser session.
- [x] All five views rendered at all four specified viewport widths (20/20).
- [ ] Keyboard-navigation inspection remains unverified.

CI uses temporary files and stubbed loader results; it proves orchestration and fail-closed contracts, not live-artifact correctness. The owner-side live verifier covers the accepted artifact and read-only loader path; manual browser acceptance covers viewport rendering and database integrity.

No live CMS acquisition, external database modification, merge, or deployment occurred. This reconciled verifier branch targets the clean TASK-0020 branch; the original verifier PR #9 remains unchanged and draft. Owner acceptance remains separate from technical verification and is not claimed.
