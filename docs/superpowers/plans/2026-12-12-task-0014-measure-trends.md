# TASK-0014 — Measure-Specific Descriptive Trend Engine Implementation Plan

> **For agentic workers:** Use an inline execution workflow. Work test-first and keep each change independently reviewable.

**Goal:** Build a deterministic, measure-specific descriptive history report from existing CMS archive ZIPs without treating repeated publication snapshots or overlapping reporting windows as independent observations.

**Architecture:** Compose the existing archive comparator as the validated source reader. A small report module parses the two observed Measure Period formats, groups exact measure-period observations across publication vintages, preserves all source snapshots, and emits overlap/revision/ambiguity diagnostics.

**Tech Stack:** Python 3.12+, standard library, existing pytest/Ruff stack. No new dependencies.

**Spec:** docs/superpowers/specs/2026-12-12-task-0014-measure-trends-design.md

## Global Constraints

- Public facility-level CMS data only; no PHI, resident-level data, or private operational records.
- Preserve the accepted four-source P0, Silver, and DuckDB contracts; do not modify ingestion or benchmark builders.
- No P1/P2 source expansion beyond the narrow TASK-0013 approval.
- MDS and claims remain separate source families.
- Reporting-period labels, collection intervals, archive vintage, and processing date remain distinct.
- Missing values are not zero; ambiguous duplicate keys are not resolved by arbitrary selection.
- No deterioration direction, threshold, alert, forecast, ranking, aggregate facility score, or dashboard.
- Standard library and existing dependencies only; raw archives remain outside Git.

## Review Focus

1. A period label with a valid-looking but impossible quarter/date must fail closed.
2. Two archive snapshots with the same natural key must form one period observation, not two points.
3. A processing-date-only change must not be reported as a score revision.
4. A conflicting score or duplicate natural key must not yield a chosen numeric period value.
5. Missing dataset members in change-only ZIPs must not be represented as zero-valued observations.

---

### Task 1: Specify period-aware history behaviour

**Files:**
- Create: docs/superpowers/specs/2026-12-12-task-0014-measure-trends-design.md
- Create: docs/superpowers/plans/2026-12-12-task-0014-measure-trends.md

- [x] Record intent, non-goals, alternatives, period/provenance contract, and gate boundaries.
- [x] Reuse the existing archive comparator as the sole parser.
- [x] Incorporate the known temporal limitations from TASK-0007.

### Task 2: Add failing history-engine tests

**Files:**
- Create: tests/unit/test_measure_trends.py

**Interface:**
- build_measure_trend_report(archives: Sequence[tuple[str, str | Path]], *, ccn: str) -> dict[str, Any]
- parse_measure_period(dataset: str, value: str) -> tuple[date, date]

- [x] Add synthetic archive fixtures and tests for both period formats, invalid ranges, de-duplication, snapshot revision, overlap, ambiguous/missing values, absent change-only datasets, family separation, and JSON output.
- [x] Confirm the tests fail because measure_trends is not implemented. Expected RED collection failure recorded in Actions run 49063884422: 150 existing tests collected and one missing-module error.

### Task 3: Implement the minimal report builder and CLI

**Files:**
- Create: src/snf_quality_intelligence/measure_trends.py

- [x] Compose compare_archive_vintages; do not duplicate CSV parsing or mutate input archives.
- [x] Group by family, measure code, resident type, and exact Measure Period. Repeated publication vintages become snapshots under one period.
- [x] Preserve hashes, dates, raw score fields, footnotes, descriptions, Five-Star inclusion, and duplicate status.
- [x] Parse inclusive MDS quarter ranges and claims date ranges; sort periods and report all intersections.
- [x] Suppress period values on ambiguity, missingness, or conflicting primary scores. Report content revisions independently of processing-date changes.
- [x] Add deterministic JSON CLI using repeatable --archive VINTAGE=ZIP and --ccn arguments.
- [x] Explicitly mark specification continuity as not assessed.

### Task 4: Verify the implementation

- [x] Full CI pytest run and Ruff pass: Actions run 49064088473 on commit 3ae911bb7c2f4a62e6fea5366be49d80e9024025 reports 165 passed in 2.33s and Ruff "All checks passed".
- [x] JSON serialization and CLI output covered by tests.
- [x] GitHub compare-patch scan found no added trailing whitespace.
- [ ] Run git diff --check in the owner's Codespaces checkout; this environment did not have network access for a local clone.

### Task 5: Evidence and owner handoff

**Files:**
- Create: docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md
- Modify: README.md, tasks/plan.md, tasks/todo.md

- [x] Record implementation scope, actual CI evidence, output contract, and known temporal limits.
- [x] Update roadmap with implementation-ready status.
- [ ] Execute the live command against the three retained external ZIPs in Codespaces and review the resulting JSON.
- [ ] Owner reviews and accepts TASK-0014.

No merge to main. Do not change the pre-existing TASK-0011 status discrepancy while completing TASK-0014.
