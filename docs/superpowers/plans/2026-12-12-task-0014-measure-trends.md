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

- [x] Record the intent, non-goals, competing approaches, source-period contract, provenance contract, and gate boundaries.
- [x] Map the existing archive comparator as the only input parser.
- [x] Preserve known temporal limitations from TASK-0007.

### Task 2: Add failing history-engine tests

**Files:**
- Create: tests/unit/test_measure_trends.py
- Consume: tests/unit/test_archive_comparability.py fixture helpers and src/snf_quality_intelligence/archive_comparability.py

**Interface to produce:**
- build_measure_trend_report(archives: Sequence[tuple[str, str | Path]], *, ccn: str) -> dict[str, Any]

Tests must prove:
- MDS quarter and claims date periods parse to inclusive windows and invalid labels fail.
- Same exact reporting key across two vintages groups into one period with two snapshots.
- Processing-date-only changes retain one stable period value.
- Changed scores across same-period snapshots result in a revised/ambiguous period value, never a selected latest value.
- Distinct period windows are sorted and overlaps identified.
- Duplicate natural keys and blank primary scores suppress the selected period value.
- A dataset missing from a change-only ZIP does not create an observation.
- MDS and claims scores remain in separate series and use their respective primary fields.

Run focused tests first and confirm the new module/API is missing before implementing it.

### Task 3: Implement the minimal report builder and CLI

**Files:**
- Create: src/snf_quality_intelligence/measure_trends.py
- Modify: tests/unit/test_measure_trends.py only if an assertion is clarified by actual source semantics; do not weaken a valid failing test.

**Interface:**
- build_measure_trend_report(archives: Sequence[tuple[str, str | Path]], *, ccn: str) -> dict[str, Any]
- parse_measure_period(dataset: str, value: str) -> tuple[date, date]

Use compare_archive_vintages for archive validation and extraction. Group each archive's unique/ambiguous measure summaries by (measure_code, resident_type, exact Measure Period). Preserve all summary values and archive hashes; do not duplicate CSV parsing. Classify a period as stable only when every contributing snapshot is unique and the primary field is nonblank and identical across snapshots. Otherwise retain the snapshots and suppress the selected period value. Identify all intersecting distinct periods. Use descriptive history statuses only; do not calculate slopes or deterioration scores.

Add a CLI using repeatable --archive VINTAGE=ZIP and --ccn, outputting deterministic JSON to stdout. Do not write a database or persistent raw-data artifact.

### Task 4: Verify the behaviour

Run:
- uv run pytest tests/unit/test_measure_trends.py -q
- uv run pytest
- uv run ruff check .
- git diff --check

Expected:
- Focused tests pass.
- Full suite passes without modifying existing tests.
- Ruff and diff checks pass.

Push each logical slice to the phase-0 feature branch to trigger the repository's push CI workflow. Read actual Actions outcomes before calling the task technically complete. Do not describe unexecuted local commands as run.

### Task 5: Record technical evidence and hand off for owner review

**Files:**
- Create: docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md
- Modify: README.md
- Modify: tasks/plan.md
- Modify: tasks/todo.md

Record test/CI run IDs and actual outcomes, output schema, explicit temporal limitations, and the exact Codespaces command for re-running against the retained ZIPs under ../snf-quality-intelligence-data/cms-archives/. Distinguish synthetic test verification from a live archive execution. Keep TASK-0014 unchecked pending owner acceptance if its live evidence or review remains outstanding. Preserve the pre-existing TASK-0011 checklist discrepancy; do not silently reconcile it in this task.

No merge to main. Open an unmerged PR against phase-0/task-0012-facility-profile-verification only after CI passes.
