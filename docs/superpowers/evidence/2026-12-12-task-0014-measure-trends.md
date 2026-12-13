# TASK-0014 — Measure-Specific Descriptive Trend Engine Evidence

**Status:** Implementation and synthetic/full-suite CI verification complete. Live archive execution and owner acceptance remain pending.  
**Target facility:** Bethel Home — Miravida Living, CCN 525554  
**Feature branch:** phase-0/task-0014-measure-trends  
**Base commit:** 61f8aa354adaaaa310ccfaccd6cf3cac8917be81  
**Verified head:** 3ae911bb7c2f4a62e6fea5366be49d80e9024025

## Delivered

Added src/snf_quality_intelligence/measure_trends.py and tests/unit/test_measure_trends.py.

The engine composes the existing archive comparator. It does not create another CSV reader, acquire sources, write a database, or modify the accepted P0/Bronze/Silver/DuckDB/benchmark paths.

Public API:
- parse_measure_period(family, value): inclusive start/end dates for the observed MDS quarter-range and claims date-range formats.
- build_measure_trend_report(archives, ccn): JSON-compatible report grouped by source family, measure code, resident type, and exact Measure Period.

CLI:
- Repeat --archive VINTAGE=ZIP for each retained CMS archive.
- Optional --ccn; default 525554.
- Writes deterministic JSON to stdout; errors are written to stderr with nonzero exit status.

## Report behaviour

- Repeated archive publications with the same exact reporting-period key become multiple snapshots of one period observation.
- Archive SHA-256, vintage, processing date, source values, footnotes, descriptions, Five-Star inclusion, row count, and duplicate status are retained.
- MDS uses Four Quarter Average Score as the primary descriptive value; claims uses Adjusted Score. Full source score fields are preserved alongside it.
- MDS quarter windows and claims date windows are parsed into inclusive ISO date boundaries. All intersecting windows are flagged.
- A period value is exposed only when all contributing records are unique and the primary score is nonblank and identical across snapshots.
- A processing-date-only change does not constitute a content revision. Score, footnote, description, or Five-Star differences are surfaced as snapshot-content revisions.
- Missing, conflicting, or duplicate values are not coerced to zero and no arbitrary latest publication is selected.
- MDS and claims remain separate. Dataset omissions in change-only archives are recorded as absent, not as zero observations.
- Series report specification continuity as not assessed by TASK-0014. Multiple non-overlapping periods are not a finding of equivalent definitions or forecast eligibility.

No score direction, deterioration threshold, slope, statistical forecast, ranking, alert, or aggregate facility score is produced.

## TDD and CI record

1. **RED:** Commit 7b95eb25d96759b6e5a179a6174d30eb341b8c10 added tests before the implementation. GitHub Actions run [49063884422](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49063884422) collected 150 existing items and failed at collection because the new measure_trends module did not yet exist. This was the expected test-first failure.
2. **Initial implementation:** Commit 4a703f011fb7e473b2b4a2e59685f4e25320e07c produced 163 passing tests; Ruff identified six style issues. Those findings were corrected.
3. **Green:** Commit 0fcade98a6f207c653d8ae27617e2aa243846beb passed 163 tests and Ruff.
4. **Final edge-case pass:** Commit 3ae911bb7c2f4a62e6fea5366be49d80e9024025 added footnote-content revision and CLI JSON tests. GitHub Actions run [49064088473](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49064088473) completed successfully: **165 passed in 2.33 seconds; Ruff all checks passed**.

The full suite was run by GitHub Actions with Python 3.12.16, pytest 8.4.2, and Ruff 0.17.6. A separate local Codespaces/terminal run was not performed in this session. The local container could not resolve github.com for a clone; CI is the actual test evidence. A GitHub compare-patch scan found no added trailing whitespace; git diff --check remains a Codespaces verification item.

## Existing historical evidence and current interpretation

TASK-0007's three-vintage review remains the limit on what can be called a trend:
- The only exact MDS reporting-period repeats found were codes 454 and 472 for one annual period between the June and August publications. Their compared scores/footnotes/descriptions/Five-Star values were unchanged while Processing Date advanced.
- The sampled claims periods overlap in calendar time but are not exact repeated reporting keys.
- Other rolling MDS and claims reporting windows must not be treated as independent observations solely because they appear in separate ZIPs.
- Code-specific MDS specification/risk-adjustment boundaries and claims technical-specification changes remain documented in docs/CMS_MEASURE_COMPARABILITY.md.

The engine was verified using synthetic archive fixtures in CI. The three raw ZIPs remain outside Git in the owner's Codespaces data directory; they were not accessible for a live engine run in this session. Therefore this report makes no claim about newly computed live per-measure counts or statuses.

## Live Codespaces verification

From the repository root, after confirming the three retained ZIPs and their hashes against docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md, run:

    PYTHONPATH=src uv run python -m snf_quality_intelligence.measure_trends \
      --archive 2026-06-24=/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-06-24.zip \
      --archive 2026-08-26=/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-08-26.zip \
      --archive 2026-10-28=/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-10-28.zip \
      --ccn 525554 \
      > /workspaces/snf-quality-intelligence-data/cms-measure-trends-task-0014.json

Review that the output has 17 MDS codes and four claims codes observed in each of the three sampled inventories, no extra dataset/source, no fabricated observation for an omitted dataset, exact-period snapshots grouped once, overlap warnings preserved, and all hashes match the archive inventory. The code counts above describe prior archive verification; the output needs to be checked on execution, not assumed.

## Governance and limitations

- No new runtime dependency.
- No raw archive, source row dump, or DuckDB file added to Git.
- No changes to P0 source contracts, Silver, DuckDB, benchmark logic, or CI workflow.
- No P1/P2 source beyond the prior TASK-0013 exception.
- No merge to main. The feature branch is based on the accepted TASK-0013 task-branch head.
- TASK-0014 remains unchecked pending live archive review and owner acceptance.
- The pre-existing TASK-0011 checklist mismatch is unchanged: tasks/plan.md marks it accepted while tasks/todo.md retains it unchecked. It remains an out-of-scope governance reconciliation item.

## Code review

Author self-review against the TASK-0014 design and repository conventions:
- Reuses the existing archive comparator and exact natural key; no duplicated parser or new dependency.
- Validates period shapes and impossible date/quarter ranges; retains source labels.
- Treats inclusive overlaps, missing values, and duplicates conservatively.
- Keeps the selected value neutral and raw; no metric direction or decision rule.
- JSON serialization, CLI output, snapshot revision, and absent-dataset behaviour are covered by tests.
- No Critical or Important implementation issue identified in this review. This is not an independent reviewer sign-off.

