# TASK-0014A — Read-only Per-Measure Coverage Audit Implementation Plan

**Branch:** phase-0/task-0014a-measure-coverage-audit  
**Base:** phase-0/task-0020-measure-eligibility  
**Status:** Implementation, CI verification, and initial Codespaces read-only audit complete; detailed per-measure review and local Python 3.12 full-suite rerun pending

## Objective

Create a DuckDB read-only audit that produces a machine-readable coverage/readiness matrix for all 21 policy measures and determines which MDS quarter-native series have contiguous, specification-consistent descriptive points.

## Implementation decisions

- Reuse the accepted TASK-0014 trend derivative and its current table contracts; do not rebuild or refresh it.
- Read the three existing trend tables with a DuckDB read-only connection.
- Match exact (source_family, measure_code, resident_type) keys against both crosswalk and deterioration policy.
- Keep all 21 policies in the output, including no-observation rows.
- Use the existing canonical resolution and stored quarter-difference fields rather than recomputing source logic.
- A line is available only for at least two consecutive, displayable MDS quarters within the same specification segment. This is a drawing rule, not a forecast minimum.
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
- [x] Add the scheduled 2027-01-01 V19 risk-adjustment events to the specification timeline from policy reason codes.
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
- [x] Ran focused tests (8 passed), full tests (315 passed; one Streamlit AppTest timeout under Python 3.14), and Ruff (passed); results are recorded in the live evidence. Python 3.12 local rerun remains pending.
- [x] Executed the audit; output reports 21 policy measures, 90 displayable MDS quarter points, zero forecast-eligible measures, and successful audit status. Per-measure row and timeline inspection remains pending.
- [x] Confirmed identical database SHA-256 before and after; TASK-0014 source-base hash invariance checks passed.
- [x] Retained JSON report outside Git; DuckDB and report were not committed.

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
