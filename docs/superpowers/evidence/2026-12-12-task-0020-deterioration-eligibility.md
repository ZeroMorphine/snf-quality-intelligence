# TASK-0020 Evidence — Measure-Specific Deterioration and Eligibility

**Date:** 2026-12-12  
**Branch:** `phase-0/task-0020-deterioration-eligibility-reconciled`  
**Status:** Reconciled TASK-0020 definitions/eligibility proposal submitted for owner review. GitHub Actions [49041056803](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49041056803) passed 285 tests and Ruff on head `1a80f5afceab90dcf7a81a9bcc01d9579f1dba98`.

## Authorization and scope

The repository owner accepted the TASK-0007 bounded historical feasibility findings and authorized TASK-0020 on 2026-12-12. The authorization is limited to definitions and eligibility screening. It does not authorize baseline forecasts, model training, calibration, decision-support UI, additional CMS acquisition, database modification, merge, or deployment.

## Source evidence used

The work is based on:
- `docs/CMS_MEASURE_COMPARABILITY.md` (TASK-0007);
- `docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md` (TASK-0006);
- `config/measure_specification_boundaries.json`;
- the accepted TASK-0014 trend-engine data contract and its canonical observation grains/fields.

The bounded archives are 2026-06-24, 2026-08-26, and 2026-10-28. Each sample contains 17 MDS and four claims rows for CCN 525554.

## Findings carried into configuration

- Codes 454 and 472 have one exact repeated annual reporting period (`2024Q3-2025Q2`) across June and August. The compared fields were unchanged, but this is a single publication-revision check, not independent annual observations.
- Claims reporting periods are `20241001-20250930`, `20250101-20251231`, and `20250401-20260331`. They overlap and do not establish a non-overlapping five-period sequence.
- MDS code 481 changes from legacy MDS-only N031.04 to hybrid N047.01 effective 2026-01-01.
- MDS code 410 changes from legacy MDS-only N013.02 to hybrid N048.01 effective 2027-01-01; public reporting begins October 2027.
- Codes 401, 451, 479, and 480 preserve specification/risk-adjustment boundaries.
- Codes 409 and 472 are removed from NHQI effective 2027-01-01.
- Claims codes retain 2024 vs June 2025 technical specification/reference-year versions. Exact effective boundary mapping remains unresolved. Section GG changes are limited to claims codes 522 and 552.

## Resulting eligibility policy

| Grain | Screening floor | Chronological split | Current outcome from TASK-0007 |
|---|---:|---:|---|
| MDS quarterly | 12 consecutive distinct periods | 8 train / 4 holdout | Suppressed; bounded sample does not prove 12 per-measure/per-segment periods. |
| MDS annual/seasonal | 8 distinct periods | 5 train / 3 holdout | Suppressed; only one unique repeated annual period is demonstrated. |
| Claims | 5 non-overlapping 12-month periods | 3 train / 2 holdout | Suppressed; three sampled rolling windows overlap. |

These are conservative project screening rules, not CMS standards. Passing a screen would not itself approve a forecast or model.

The direction field reflects each measure's public construct. Higher adverse-event, decline, medication-use, hospitalization and ED values are directionally adverse; lower vaccination-coverage values are directionally adverse. This is not a CMS alert rule and does not create an automatic deterioration label.

All 21 thresholds remain `null` / `not_established`; all 21 measures have `forecast_eligible=false`. The current bounded-evidence result is zero forecast-ready measures.

## Changes in this task

- Added `config/measure_deterioration_eligibility.json` with all 21 measure definitions, direction, unit, grain, target field, thresholds, screening floors, current suppression state, and known lifecycle/specification boundaries.
- Added `tests/unit/test_deterioration_eligibility_config.py` to validate the static contract.
- Added TASK-0020 design, plan, and evidence documents.
- Updated `tasks/todo.md`, `tasks/plan.md`, `AGENTS.md`, and README project status to reflect the owner's authorization and keep subsequent modeling gates explicit. The reconciled branch excludes deferred PR #5 navigation/UX changes.

No runtime forecast or dashboard code was added. No CMS data was downloaded. No DuckDB file or raw source data was opened or modified in this task. No dependency was added.

## Verification status

The clean reconciled branch is based on `phase-0/task-0019-staffing-benchmark-reconciled` at `b38a85bc7eaed8002e50dbe3213e33ae51c4e77d`. GitHub Actions run [49041056803](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49041056803) completed successfully on code/test head `1a80f5afceab90dcf7a81a9bcc01d9579f1dba98`: `uv run pytest` reported **285 passed in 10.73s**, and `uv run ruff check .` reported **All checks passed**.

The connected GitHub environment did not provide an owner Codespace shell or the external TASK-0014 database path; therefore this evidence does not claim a local full-suite run, per-measure live database count, external database before/after hash check, Streamlit browser check, or model validation.

## Limitations and open evidence

1. No per-measure/per-specification-segment audit was rerun against the external accepted DuckDB in this execution. The overall archive span must not be treated as proof that every quarterly code has eight or twelve eligible observations.
2. The 12/8/4, 8/5/3, and 5/3/2 floors are provisional screening criteria. Their adequacy must be challenged in TASK-0022 with chronological validation.
3. No numeric meaningful-change threshold is supported by the bounded sample. A threshold requires a separate evidence-backed proposal and owner approval.
4. Claims technical specification effective dates need precise mapping before adjacent periods can be treated as one series.
5. Measure descriptions/direction reflect the code-to-specification mapping in TASK-0007 and must be revalidated when CMS changes its manuals or dataset definitions.

## Owner review

Pending. This report records the implemented proposal and authorization scope; it does not assert owner acceptance of TASK-0020.
