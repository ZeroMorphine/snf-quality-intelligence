# TASK-0014A — Codespaces Live Coverage Audit Evidence

**Execution date:** 2026-12-13  
**Branch:** `phase-0/task-0014a-measure-coverage-audit`  
**Target:** Bethel Home — Miravida Living, CCN `525554`  
**Status:** Read-only audit, per-measure interpretation, and technical/evidence review accepted for the owner-directed descriptive handoff. This acceptance does not set forecast policy, thresholds, history minima, or eligibility.

## Accepted input and immutability

The audit was run against the existing TASK-0014 derivative:

`/workspaces/snf-quality-intelligence-data/duckdb/task-0014-trends/20261212T184652.440074Z/snf_quality_trends.duckdb`

SHA-256 before audit:

`903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`

SHA-256 after audit:

`903dc0697ae9f6cce1ec52312beb9e6b2e8b234079b86ed856ead`

The hashes are identical. The audit reported `audit_status=passed`, `database_hash_unchanged=true`, and wrote its JSON report outside the repository.

## Audit output and reconciliation

Output:

`/workspaces/snf-quality-intelligence-data/reports/measure-coverage-audit.json`

Report SHA-256:

`84c256e98ccb9214e36cc7042095381fee9df53ee5e15a83905760148a541824`

| Report dimension | Result |
|---|---:|
| Policy measures | 21 |
| Source-occurrence versions | 243 |
| Canonical observations | 151 |
| Resolved and present observations | 151 |
| Unmapped observation keys | 0 |
| MDS quarter-native observations | 90 |
| MDS four-quarter rolling windows | 45 |
| MDS annual observations | 4 |
| Claims reporting-period observations | 12 |
| Displayable quarter points | 90 |
| Measures with quarter points | 15 |
| Measures with at least one consecutive-quarter segment | 15 |
| Total connected descriptive segments | 20 |
| Forecast-eligible measures | 0 |

The grain totals reconcile exactly: 90 + 45 + 4 + 12 = 151 canonical observations. The 243 versions are publication/source-occurrence lineage, not additional independent reporting periods. The 45 rolling windows overlap by construction and are not 45 independent observations. The 12 claims periods also overlap and are not quarterized or treated as independent quarters.

## Per-measure coverage review

### Quarterly MDS measures

All 15 quarterly MDS measures have six displayable points from 2025Q1 through 2026Q2. The 90 points are measure-specific and must not be pooled into a common sample or treated as interchangeable outcomes.

**Ten measures have one continuous six-quarter descriptive segment:**

- 404 — loss of too much weight
- 406 — catheter use
- 407 — urinary tract infection
- 408 — depressive symptoms
- 409 — physical restraints
- 410 — falls with major injury
- 415 — long-stay pneumococcal vaccination
- 430 — short-stay pneumococcal vaccination
- 434 — short-stay antipsychotic medication
- 452 — long-stay antianxiety or hypnotic medication

**Five measures have two segments because a documented specification boundary must not be bridged:**

| Measure | Boundary | Legacy/pre-boundary | New/post-boundary |
|---|---|---|---|
| 401 | V16 N028.03 → V18 N028.04, effective 2026-01-01 | 4 quarters | 2 quarters |
| 451 | V16 N035.04 → V18 N035.06, effective 2026-01-01 | 4 quarters | 2 quarters |
| 479 | V16 N045.01 → V18 N045.02, effective 2026-01-01 | 4 quarters | 2 quarters |
| 480 | V16 N046.01 → V18 N046.02, effective 2026-01-01 | 4 quarters | 2 quarters |
| 481 | Legacy N031.04 → Hybrid N047.01, effective 2026-01-01 | 4 quarters | 2 quarters |

Those five measures account for ten of the 20 total connected segments; the other ten measures account for one segment each. No line or change calculation should bridge these specification segments. The separate scheduled V19 risk-adjustment event effective 2027-01-01 is retained for 406, 451, 479, and 480; the audit also starts a new quarterly display run at each risk-adjustment boundary without changing the underlying measure-definition segment.

The audit found zero quarter-trajectory footnoted points, conflicts/duplicate observations, or blank/missing observations in these 15 per-measure rows. This is a statement about the reported audit fields, not a claim that the broader source archive has no footnotes.

### Annual-only MDS measures

- 454 — long-stay seasonal influenza vaccination: two annual periods; no quarterly points.
- 472 — short-stay seasonal influenza vaccination: two annual periods; no quarterly points.

Annual observations stay annual. They are not interpolated into quarters or mixed with the quarterly series.

### Claims-only measures

- 521 — short-stay rehospitalization
- 522 — short-stay outpatient emergency department visit
- 551 — long-stay hospitalizations per 1,000 resident days
- 552 — long-stay outpatient emergency department visits per 1,000 resident days

Each has three exact claims reporting periods. All three periods for each measure have overlap references. Preserve the source date ranges; do not convert them to quarters or count the overlapping windows as independent periods.

## Specification and lifecycle timeline

The audit retained these dated events from the repository configuration:

- **2026-01-01:** V16-to-V18 specification boundaries for 401, 451, 479, and 480.
- **2026-01-01:** 481 changes from legacy MDS-only N031.04 to the hybrid N047.01 definition, which includes claims/encounter data as well as MDS. Keep legacy and hybrid histories separate.
- **2027-01-01:** 409 scheduled for removal from NHQI; retain historical descriptive data but do not forecast post-removal NHQI outcomes.
- **2027-01-01:** 472 scheduled for removal from NHQI; retain historical descriptive data but do not forecast post-removal NHQI outcomes.
- **2027-01-01:** 410 scheduled for hybrid Falls with Major Injury respecification; do not carry the legacy assessment-only history into the hybrid series.
- **2027-01-01:** V19 risk-adjustment recalibration events for 406 (long-stay catheter), 451 (long-stay function), 479 (pressure ulcer), and 480 (bowel/bladder); retain pre- and post-effective-date quarterly runs separately. These are risk-adjustment boundaries, not new measure-definition mappings.

These events are specification/lifecycle constraints, not observations or forecasts.

The accepted TASK-0014 history currently ends at 2026Q2. It contains no post-2027-01-01 Bethel quarterly observations, so the existing live-audit coverage counts are unchanged by this boundary. The new logic is a fail-closed rule for future post-effective-date observations; it does not create synthetic history or backfill V19 scores.

## TASK-0020 policy gates

The audit preserved every existing policy state:

- 17 measures remain `descriptive_only`.
- Four measures remain `suppressed`: 409, 410, 472, and 481.
- Zero measures are forecast-eligible.
- Direction remains `proposed_from_measure_definition`, not owner-approved.
- Meaningful-change thresholds remain `owner_review_required`.
- Minimum history requirements remain `owner_review_required`.
- Chronological validation remains `not_started`.

The five measures with specification-split quarterly histories are not forecast candidates merely because they have descriptive line segments. Even the ten continuous six-quarter segments do not establish an approved history minimum, calibrated threshold, sufficient independent periods, or chronological forecast performance.

## Codespaces and CI verification

### Focused audit and initial execution

The first Codespaces run reported:
- Focused audit tests: **8 passed in 7.86 seconds**.
- Ruff: **All checks passed**.
- Audit status: passed.
- Database SHA-256 before/after: identical.

### Python 3.12.16 rerun

The user installed CPython **3.12.16**, recreated the environment with `uv sync --dev --python 3.12`, then ran the dashboard test by itself and the full test suite:

- Standalone `tests/unit/test_dashboard_app.py::test_renders_executive_overview_from_read_only_data_contract`: **failed once** because Streamlit `AppTest` timed out after its 3-second default.
- Immediately following full suite: **316 passed in 12.90 seconds**.
- The same dashboard test is included in that passing full-suite run; therefore the standalone timeout is not deterministic under the same Python 3.12 environment. Its trigger has not been isolated.
- Do not increase the timeout, weaken the test, or change dashboard code without a reproducible root cause.

The current PR head also passed GitHub Actions [run 49141294948](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49141294948): Python 3.12.16, **316 tests passed**, and Ruff **All checks passed**.

## Interpretation, controls, and remaining work

The audit supports a descriptive coverage map, not a deterioration assessment. The matrix contains no score-value trend analysis, causal interpretation, significance test, minimum-history approval, or forecast. Quarterly points are specific to each measure; annual periods and claims windows remain at their native grains; specification boundaries must remain visible.

The accepted TASK-0014 DuckDB and the generated JSON report remain outside Git. No CMS source was refreshed or newly acquired, no database was written, no schema or dependency was changed, and no project data was transmitted to Hex or another external analytics provider.

TASK-0007's bounded three-vintage historical-comparability assessment was owner-accepted on 2026-12-13 for its sampled archives and documented limitations only. TASK-0020 direction/threshold/history approvals remain pending. TASK-0021 forecasting remains gated. A/T20 source history was integrated into A by two-parent commit `af28356a196c93b0e26460cd9741ae84cffec2b2`; PR #21 then merged the A handoff into the TASK-0020 feature branch by merge commit `3dd588efb5bcce44e98a416a19dae879fe387b8d` on 2026-12-13. The resulting TASK-0020 feature head passed [run 49157499757](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49157499757): **318 tests passed in 8.44 seconds** and Ruff **All checks passed**. This was feature-branch integration only; no merge to `main` occurred.
