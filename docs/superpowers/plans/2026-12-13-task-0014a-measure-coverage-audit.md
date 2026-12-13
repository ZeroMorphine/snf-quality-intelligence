# TASK-0014A — Read-only Per-Measure Coverage Audit Implementation Plan

**Branch:** phase-0/task-0014a-measure-coverage-audit  
**Base:** phase-0/task-0020-measure-eligibility  
**Status:** Implementation, CI verification, read-only audit, per-measure review, and Python 3.12.16 full-suite verification complete; owner review pending

## Objective

Create a DuckDB read-only audit that produces a machine-readable coverage/readiness matrix for all 21 policy measures and determines which MDS quarter-native series have contiguous, specification-consistent descriptive points.

## Implementation decisions

- Reuse the accepted TASK-0014 trend derivative and its current table contracts; do not rebuild or refresh it.
- Read the three existing trend tables with a DuckDB read-only connection.
- Match exact (source_family, measure_code, resident_type) keys against both crosswalk and deterioration policy.
- Keep all 21 policies in the output, including no-observation rows.
- Use the existing canonical resolution and stored quarter-difference fields rather than recomputing source logic.
- A line is available only for at least two consecutive, displayable MDS quarters within the same measure-definition and risk-adjustment segment. Scheduled V19 recalibration boundaries come from policy reason codes; no line or source-computed delta may bridge them. This is a drawing rule, not a forecast minimum.
- Keep annual, rolling four-quarter, and claims grains separate.
- Keep every policy gate unchanged.
- Emit the JSON report outside the repository and never send database or source data to Hex during this task.

## Tasks

### Slice 1 — Read-only audit contract and tests

- [x] Add synthetic DuckDB tests for 21-measure coverage, zero-observation measures, specification splits, footnotes, conflicts/missing values, annual/rolling/claims grain behavior, hash invariance, and required-table failures.
- [x] Add the minimal audit module and CLI.
- [x] Correct CI lint issues and retain the synthetic regression tests.

### Slice 2 — Evidence lineage and dated event coverage

- [x] Include run ID, observation/version counts, source table invariance, and audit file SHA-256 before/after.
- [x] Validate the TASK-0013 source database hash invariance recorded by TASK-0014 run metadata.
- [x] Add the scheduled 2027-01-01 V19 risk-adjustment events to the timeline from policy reason codes and split future quarterly display runs at those effective dates.
- [x] Complete CI verification; GitHub Actions run 49131928868 passed 316 tests and Ruff.

### Slice 3 — Codespaces read-only execution

Run from repository root after checking out this branch:

~~~bash
uv sync --dev
PYTHONPATH=src uv run pytest tests/unit/test_measure_coverage_audit.py -q
uv run pytest -q
uv run ruff check .
PYTHONPATH=src uv run python -m snf_quality_intelligence.measure_coverage_audit \
  --database /workspaces/snf-quality-intelligence-data/duckdb/task-0014-trends/<run-id>/snf_quality_trends.duckdb \
  --output /workspaces/snf-quality-intelligence-data/reports/measure-coverage-audit.json
~~~

- [x] Confirmed the existing external TASK-0014 run `20261212T184652.440074Z`; no new run or CMS refresh.
- [x] Captured exact input database path, run ID, database SHA-256, report path, and report SHA-256 in [live execution evidence](../evidence/2026-12-13-task-0014a-codespaces-coverage-audit.md).
- [x] Ran focused audit tests (8 passed) and Ruff (passed) in the initial Codespaces run. The Python 3.12.16 rerun then reported 316 passed in the full suite. One standalone dashboard AppTest timed out after 3 seconds but passed in the full suite; its trigger remains unisolated. No timeout increase, weakened assertion, or dashboard code change was made.
- [x] Executed the audit and reviewed all 21 measure rows and the specification/lifecycle timeline. The report reconciles 151 resolved/present observations across 90 MDS quarter points, 45 rolling windows, four annual periods, and 12 overlapping claims periods. Fifteen measures have quarter points: ten have one six-quarter segment and five have two specification-consistent segments (401, 451, 479, 480, 481). Four policies remain suppressed and zero are forecast-eligible.
- [x] Confirmed identical database SHA-256 before and after; TASK-0014 source-base hash invariance checks passed.
- [x] Retained JSON report outside Git; DuckDB and report were not committed.

## Review conclusion

- The 90 quarterly points are 15 independent measure-specific series with six points each; they are not one pooled time series.
- Ten measures have one continuous six-quarter segment. Five measures split at documented 2026-01-01 definition boundaries and must not be bridged.
- Annual measures 454/472 remain annual. Claims measures 521/522/551/552 retain three overlapping exact reporting periods each.
- No report value changes the TASK-0020 policy gates or authorizes TASK-0021.
- The standalone Streamlit AppTest timeout is recorded as a non-deterministic test observation because it failed once in isolation and passed in the subsequent 316-test Python 3.12.16 suite. Root cause is not established.

## Expected review outputs

1. Readiness matrix: all 21 measures, latest represented periods, period grain coverage, observation states, and unchanged forecast gate fields.
2. MDS quarter trajectory inventory: displayable points, footnotes, contiguous segments, gaps, spec splits, conflicts, and existing adjacent-difference count.
3. Specification/lifecycle timeline including 2026-01-01 boundaries, 2027-01-01 lifecycle events, and 2027 V19 risk-adjustment updates.
4. Exact annual, rolling-window, and claims date-range coverage without manufacturing comparable time series.
5. Evidence statement: which MDS series may render as discrete points or contiguous descriptive line segments, not which measures are forecast-eligible.

## Follow-up presentation design

After the Codespaces coverage evidence is reviewed, implement the descriptive presentation in a separate scoped slice:
- readiness matrix with explicit per-gate states;
- selectable MDS measure trajectory with visible gaps and specification breaks;
- dated specification and lifecycle timeline;
- separate annual and claims displays with their existing grain restrictions.

Do not use aggregate facility risk scoring or AI confidence. The presentation must distinguish a single data point, a contiguous descriptive line, a meaningful deterioration classification, and a validated forecast.

## Verification and owner boundaries

- TASK-0007 owner review remains open before forecasting.
- TASK-0020 direction/threshold/history policy approval remains pending.
- No forecast, model fit, deterioration label, statistical significance, or prediction probability is produced.
- No new CMS source, raw archive, database derivative, schema, dependency, or external transmission is authorized.
- No merge to main, merge of PR #20, or deployment is authorized.
