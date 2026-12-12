# TASK-0020 Implementation Plan — Deterioration Definitions and Eligibility

## Objective

Turn the owner-reviewed TASK-0007 comparability evidence into an explicit, testable, per-measure contract for directional deterioration, metric grain, thresholds, minimum history, specification segmentation, and suppression. Do not implement forecasts or model code.

## Authorized scope

Owner authorization was recorded on 2026-12-12 for TASK-0020 only. This plan does not authorize TASK-0021 through TASK-0024, additional data acquisition, changes to accepted data artifacts, merge to `main`, or deployment.

## Work items

1. **Measure inventory and direction.** Define all 21 observed codes (17 MDS, four claims), population, unit, direction, observation grain, and canonical target field.
2. **Threshold policy.** Keep every numeric threshold unset. Document the evidence necessary to propose one and require explicit owner approval.
3. **History screening.** Define provisional minimum periods and chronological train/holdout floors by source family/grain.
4. **Specification/lifecycle controls.** Preserve MDS version/risk-adjustment boundaries, hybrid series breaks, retirements, and unresolved claims technical-specification dates.
5. **Machine-readable contract.** Add `config/measure_deterioration_eligibility.json`.
6. **Contract tests.** Add a standard-library JSON contract test under `tests/unit`.
7. **Governance synchronization.** Record TASK-0007 approval and TASK-0020 authorization in the task register, implementation plan, repository operating instructions, and README status.
8. **Evidence and review.** Record exactly what the bounded sample supports, run CI, and submit a draft PR for owner review.

## Verification

- JSON parses and the contract test covers exact code inventory and source-family assignment.
- Direction rules are consistent with measure constructs; vaccination coverage codes 415/430/454/472 are lower-is-worse.
- MDS quarterly, annual MDS, and claims grain/target fields cannot be accidentally conflated.
- All numeric thresholds remain null and every measure remains suppressed.
- Forecast screening floors enforce chronological holdouts and exclude overlapping/archive duplicates.
- Series breaks, retirement dates, and claims Section GG applicability are explicit.
- Existing application behavior and accepted database/source artifacts remain untouched.
- GitHub Actions full pytest/Ruff workflow is the execution gate. No local Codespaces or external DB verification is claimed for this documentation/configuration task.

## Proposed screening floors

- Quarterly MDS: 12 distinct consecutive quarter observations, at least 8 training plus four chronological holdout.
- Annual/seasonal MDS: eight distinct annual/seasonal periods, at least five training plus three chronological holdout.
- Claims: five full, non-overlapping 12-month periods, at least three training plus two chronological holdout.

These are conservative project screening floors, not CMS thresholds or guarantees. TASK-0022 must review them against actual observation density, variability, and chronological model performance before any future eligibility decision.

## Completion gate

TASK-0020 is limited to the configuration and contract tests. The reconciled branch is based on `phase-0/task-0019-staffing-benchmark-reconciled` at `b38a85bc7eaed8002e50dbe3213e33ae51c4e77d`. GitHub Actions [49041056803](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49041056803) passed **285 tests and Ruff** on code/test head `1a80f5afceab90dcf7a81a9bcc01d9579f1dba98`. The draft PR is available for owner review. Forecasts remain blocked until separately authorized TASK-0021 and later work.
