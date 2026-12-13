# TASK-0014 — Measure-Specific Descriptive Trend Design

**Status:** Execution design — proceeding under the owner's TASK-0014 direction, 2026-12-12  
**Target facility:** Bethel Home — Miravida Living, CCN 525554

## Intent

Build a reproducible, measure-specific history engine from the CMS historical archive ZIPs already acquired and validated in TASK-0006/TASK-0007. The output is a source-linked series of published measure-period observations, grouped by measure family, code, and resident type. It distinguishes unique reporting periods from repeated publication snapshots and identifies overlapping periods, revisions, missing values, and ambiguous duplicate keys.

The engine supports descriptive review and later dashboard use. It does not claim that every sequence is a valid statistical trend.

## Goals

- Reuse the existing archive reader and its exact natural key: Measure Code + Resident type + Measure Period, within each source family and target CCN.
- Parse and validate the period labels used by the approved source files: MDS quarter ranges (YYYYQn-YYYYQn) and claims date ranges (YYYYMMDD-YYYYMMDD).
- Group repeated publication snapshots under one reporting-period observation. A repeated vintage is not a new time-series observation.
- Retain vintage, archive hash, processing date, score fields, footnotes, descriptions, Five-Star inclusion, and duplicate status.
- Identify overlaps between distinct reporting windows and avoid interpreting rolling four-quarter averages or overlapping claims windows as independent observations.
- Preserve missing and ambiguous values as missing/ambiguous; never convert them to zero or select an arbitrary duplicate/latest revision.
- Produce a deterministic JSON-compatible report and a bounded CLI that accepts the same archive arguments as the existing comparator.
- Keep MDS and claims as distinct measure families.

## Non-goals

- No source acquisition, P1/P2 expansion, CMS live API calls, or alteration of Bronze, Silver, P0 DuckDB, or benchmark tables.
- No new runtime dependencies.
- No score direction, deterioration thresholds, alerts, rankings, aggregate facility score, slopes, forecasts, model training, or resident-level analytics.
- No statistical claim that non-overlapping periods are specification-equivalent. The report is descriptive evidence only; forecast eligibility remains a later owner-gated decision.
- No dashboard work.

## Approaches considered

1. **Extend the accepted DuckDB schema with trend tables.** Rejected: the currently accepted database contains one current publication period per measure and historical ZIPs are the historical input. A second database representation would add state/provenance obligations without adding capability.
2. **Build an independent CSV trend ingester.** Rejected: it duplicates the existing validated parser and risks diverging on duplicate keys, change-only ZIP omissions, footnotes, and archive hashes.
3. **Compose the existing archive comparator into a small report builder.** Selected: reuse archive validation, exact-key grouping, score/footnote extraction, duplicate handling, and hashes. Add only period parsing, cross-vintage grouping, revision/overlap diagnostics, and report formatting.

## Data and interpretation contract

- An observation is keyed by source family, measure code, resident type, and exact source Measure Period.
- Archive vintage and Processing Date are publication metadata. Neither is an independent observation.
- An exact period repeated across archives contributes one period observation with multiple publication snapshots.
- A duplicate natural key within an archive remains ambiguous; no score is exposed for that snapshot.
- A period is stable only when all unique snapshots contain the same nonblank primary score. A changed score, blank/nonblank discrepancy, or ambiguous duplicate prevents selecting a single period value.
- The primary descriptive field is MDS Four Quarter Average Score and claims Adjusted Score. All source score fields and footnotes remain present in each snapshot.
- Reporting-period windows are inclusive. Distinct periods are sorted by start/end date. Any intersection is flagged; collection intervals are not substituted for Measure Period.
- Unknown or malformed period labels fail closed with a validation error.
- The output classifies history sufficiency and overlap; it does not calculate deterioration interpretation or forecast.
- Specification continuity is explicitly not assessed by this task.

## Output contract

The report contains target CCN and comparison key; source archive inventory, hashes, and dataset-presence indicators; separate MDS and claims measure-series collections; and per-measure histories.

Each measure includes code, resident type, descriptions, primary score field, distinct period count, publication snapshot count, overlap pairs, history status, and period observations. Each period includes the original Measure Period, normalized ISO start/end, primary value status/value, snapshot-content status, and all contributing publication snapshots. Each snapshot retains archive vintage/hash, row count/status, processing dates, score fields, footnotes, descriptions, and Five-Star inclusion.

History statuses are descriptive only: single reporting period, publication revisions only, overlapping reporting windows, ambiguous/missing values, or multiple non-overlapping periods observed. No status means forecast-ready.

## Constraints and acceptance

- Python 3.12+, standard library, existing dependencies only.
- Use the existing archive comparator as the only CSV parser.
- Synthetic tests cover MDS/claims period parsing, invalid period labels, ordering/overlap, exact-period de-duplication, processing-date-only changes, score/footnote revisions, duplicate ambiguity, missing values, change-only omissions, family separation, and JSON CLI output.
- Full pytest suite and Ruff must pass in CI. Diff whitespace is checked separately where the Git checkout is available.
- Raw archive ZIPs remain outside Git. A live re-run against the owner's external archive directory must be clearly distinguished from synthetic verification.
- TASK-0014 does not authorize merging to main or changes to predictive/dashboard gates.
