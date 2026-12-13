# TASK-0014A — Read-only Per-Measure Coverage Audit and Descriptive Trend Readiness

**Date:** 2026-12-13  
**Status:** Implementation and CI verification complete (316 tests and Ruff passed in run 49131928868); Codespaces execution and source-data findings pending  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN 525554)  
**Base:** phase-0/task-0020-measure-eligibility

## Intent

Produce an auditable per-measure coverage matrix from the accepted TASK-0014 trend DuckDB derivative. Establish which MDS series have actual displayable quarter-native observations and which may be drawn as one or more contiguous, specification-consistent descriptive segments.

The audit is an evidence-discovery step for later descriptive-trend presentation. It does not create forecasts, classify deterioration, approve thresholds, change eligibility, or infer a minimum history requirement.

## Scope

- Read the existing measure_trend_observations, measure_observation_versions, and measure_trend_run_metadata tables.
- Reconcile the 21 expected measure keys against the authoritative crosswalk and TASK-0020 policy.
- Emit one row per policy measure, including measures with zero observations.
- Summarize observation coverage by grain, resolution status, and value state.
- Assess MDS quarter-native displayability, footnotes, consecutive calendar-quarter runs, specification segments, gaps, conflicts, and the existing source-computed adjacent-quarter differences.
- Keep annual MDS records, four-quarter rolling windows, and claims reporting periods separate.
- Summarize claims exact reporting periods and existing overlap relationships without quarterization or period deltas.
- Build a date-ordered timeline from explicit specification boundaries, lifecycle dates, and scheduled V19 risk-adjustment updates recorded in policy; use risk-adjustment update dates to keep pre/post quarterly display runs separate.
- Preserve current forecast disposition, direction status, threshold state, history requirement, chronological-validation status, and reason codes as read-only policy fields.
- Record trend-run identity, table/source invariance metadata, and audit database SHA-256 before and after the read.

## Explicit exclusions

- No CMS API calls, new archives, new source acquisition, or refresh.
- No writes to the accepted TASK-0013 or TASK-0014 databases; no table, schema, or migration changes.
- No new runtime or development dependencies.
- No model fitting, forecast evaluation, deterioration classification, statistical significance claims, threshold selection, independent-history minimum selection, or owner policy approval.
- No dashboard UI implementation in this task; this task supplies the machine-readable coverage contract for a later presentation slice.
- No external database upload, raw-data export to Hex, or other external data transmission.
- No change to TASK-0007 owner-review status or TASK-0020 policy gates.

## Read-only contract

The audit opens the accepted external TASK-0014 DuckDB file with DuckDB read_only=True. It performs SELECT-only queries against the three expected trend tables. It does not attach writable databases, create temporary tables in the source, update metadata, or modify source files.

The audit records the database SHA-256 immediately before and after processing and fails if the values differ. It also checks that TASK-0014 run metadata records the TASK-0013 base database hash as unchanged and the pre-existing TASK-0013 tables as unchanged.

The JSON report is written outside the Git repository, normally under:

/workspaces/snf-quality-intelligence-data/reports/measure-coverage-audit.json

The DuckDB path and report path must be outside the repository. No generated database or raw archive is committed.

## Measurement contract

### Quarter-native MDS points

A quarter point is displayable when its canonical observation is resolved, its value state is present, its canonical score is populated, and its specification-boundary status is not crosses_boundary.

A nonblank footnote does not erase a resolved source value. It remains a displayable point with an annotation and is excluded from the source-computed adjacent-quarter difference under the existing TASK-0014 rules.

A connected line segment requires at least two exactly consecutive calendar quarters for the same measure, resident type, measure-definition segment, and risk-adjustment segment. Scheduled risk-adjustment effective dates from policy reason codes split quarterly runs; a quarter that straddles an effective date is not displayable. This is a visualization condition only; it is not an approved forecast minimum or an assertion of independent statistical observations. Segments may not cross specification boundaries, risk-adjustment updates, or missing/conflicting periods.

The audit reports both actual displayable points and connected segments. A single point remains a point, not a line or a trend. Nonconsecutive points remain disconnected.

The audit counts existing score_change_from_prior_quarter values rather than recalculating or reinterpreting them. It does not label movement as improvement, deterioration, clinically meaningful, or statistically significant.

### Other observation grains

- mds_annual_period: retain as discrete annual observations; never manufacture quarters.
- mds_four_quarter_window: retain as separate published rolling-window context; do not connect overlapping windows or calculate deltas.
- claims_reporting_period: retain exact source date ranges; count overlap annotations; do not quarterize, calculate period deltas, or count overlapping windows as independent history.

### Insufficient-data behavior

Every measure in the policy appears in the audit even when its observation count is zero. Missing, blank, conflict, duplicate, and unavailable states remain distinct. No missing value is converted to zero, no gap is interpolated, and no minimum point count is selected by this task.

## Deliverable contract

The JSON report contains:
- source run and audit database identity/integrity;
- summary counts for all 21 policy measures and all observed grain/resolution/value states;
- a measure-specific readiness matrix with exact gate statuses copied from policy;
- quarterly trajectory coverage and specification-specific connected segment counts;
- separate annual, rolling-window, and claims histories;
- the dated specification/lifecycle/risk-adjustment timeline;
- explicit guardrails and display rules.

This report provides data coverage evidence only. It is not yet the interactive dashboard or the owner-accepted clinical/operational interpretation.

## Acceptance criteria

1. Exactly 21 crosswalk-policy measure keys are matched, with no duplicate keys or silent omissions.
2. Measures with no observations are explicitly represented with zero coverage.
3. Only resolved, present, non-cross-boundary MDS quarter values count as displayable trajectory points.
4. Footnoted values remain annotated; conflicts, ambiguous duplicates, blank values, and unavailable quarters are not plotted as canonical scores.
5. Connected segments require consecutive quarters in one specification segment; no line bridges a gap or definition boundary.
6. Annual measures and rolling windows remain separate; claims windows remain exact and overlapping periods are never quarterized.
7. The report includes current forecast gates unchanged and records no newly eligible measures.
8. The accepted trend database is opened read-only, and its SHA-256 is identical before and after the audit.
9. Focused and full tests plus Ruff pass in the repository workflow.
10. Codespaces execution records the exact accepted database path/hash, run ID, output path/hash, coverage counts, and actual command results.

## Hex boundary

Hex is selected only as an optional read-only statistical research aid after the user connects it. It is not a runtime dependency, source-of-truth engine, policy evaluator, forecast engine, or replacement for the local deterministic Python/DuckDB implementation. This task sends no project data or database artifact to Hex. Any future transfer of approved aggregate data requires separate explicit authorization and must retain provenance and the README's data-handling limits.

## Owner boundary

TASK-0014A does not approve TASK-0021, change TASK-0007 owner-review status, approve TASK-0020 policy fields, create a minimum history rule, add CMS sources, modify accepted database artifacts, deploy, or merge any branch. The owner retains final authority.
