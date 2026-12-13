# TASK-0020 — Measure-Specific Deterioration and Forecast Eligibility Evidence

**Status:** Technical implementation and CI verification complete; owner policy review remains separate.  
**Repository:** `ZeroMorphine/snf-quality-intelligence`  
**Branch:** `phase-0/task-0020-measure-eligibility`  
**Base:** `b66d8e57da960230bf50c986c151101fe395fdff` (accepted TASK-0019 head)  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)  
**Evidence date:** 2026-12-12 (America/Chicago)

## 1. Outcome

Implemented a versioned, source-crosswalk-validated policy for all 21 measure codes currently included in the TASK-0014 measure crosswalk, plus a small pure-Python evaluator for direction-oriented score movement and fail-closed forecast eligibility.

| Result | Count |
|---|---:|
| Measure policies | 21 |
| MDS measures | 17 |
| Medicare claims measures | 4 |
| `descriptive_only` | 17 |
| `suppressed` for lifecycle/series breaks | 4 |
| Forecast-eligible | 0 |
| Approved numeric meaningful-change thresholds | 0 |
| Approved minimum independent-period requirements | 0 |
| Completed chronological validations | 0 |

No forecast was fitted or produced. No new CMS data was acquired, no accepted DuckDB database or source artifact was read or modified, and no runtime dependency or data-store schema was added.

## 2. Canonical policy contract

The per-measure record is maintained in `config/measure_deterioration_policy.json`, not duplicated as a competing source of truth in documentation. Each record declares source family, PDC code, measure label, resident type, units, specification reference/version, proposed direction, direction basis, threshold status/unit, history requirement, chronological validation state, forecast disposition, reason codes, lifecycle metadata where applicable, and CMS/project evidence links.

| Family | PDC | CMS measure label | Population | Proposed adverse direction | Value unit | Specification lineage | Disposition | Current reason codes |
|---|---:|---|---|---|---|---|---|---|
| MDS | 401 | Percentage of long stay residents whose need for help with daily activities has increased | Long Stay | higher_is_worse | percentage | V18 | descriptive_only | specification_segment_required, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 404 | Percentage of long stay residents who lose too much weight | Long Stay | higher_is_worse | percentage | V16/V18 | descriptive_only | direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 406 | Percentage of long stay residents with a catheter inserted and left in their bladder | Long Stay | higher_is_worse | percentage | V16/V18; V18 Update ID 4 → V19 Update ID 5 risk-adjustment boundary effective 2027-01-01 | descriptive_only | specification_and_risk_adjustment_segment_required, scheduled_risk_adjustment_update_2027, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 407 | Percentage of long stay residents with a urinary tract infection | Long Stay | higher_is_worse | percentage | V16/V18 | descriptive_only | direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 408 | Percentage of long stay residents who have depressive symptoms | Long Stay | higher_is_worse | percentage | V16/V18 | descriptive_only | direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 409 | Percentage of long stay residents who were physically restrained | Long Stay | higher_is_worse | percentage | V18; pre-removal snapshot | suppressed | measure_retirement_scheduled_2027_01_01 |
| MDS | 410 | Percentage of long stay residents experiencing one or more falls with major injury | Long Stay | higher_is_worse | percentage | V18 legacy | suppressed | hybrid_respecification_effective_2027_01_01 |
| MDS | 415 | Percentage of long stay residents assessed and appropriately given the pneumococcal vaccine | Long Stay | lower_is_worse | percentage | V16/V18 | descriptive_only | direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 430 | Percentage of short stay residents assessed and appropriately given the pneumococcal vaccine | Short Stay | lower_is_worse | percentage | V16/V18 | descriptive_only | direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 434 | Percentage of short stay residents who newly received an antipsychotic medication | Short Stay | higher_is_worse | percentage | V16/V18 | descriptive_only | direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 451 | Percentage of long stay residents whose ability to walk independently worsened | Long Stay | higher_is_worse | percentage | V16/V18 risk-adjustment transition | descriptive_only | specification_and_risk_adjustment_segment_required, scheduled_risk_adjustment_update_2027, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 452 | Percentage of long stay residents who received an antianxiety or hypnotic medication | Long Stay | higher_is_worse | percentage | V16/V18 | descriptive_only | direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 454 | Percentage of long stay residents assessed and appropriately given the seasonal influenza vaccine | Long Stay | lower_is_worse | percentage | V16/V18; annual seasonal measure | descriptive_only | annual_only, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 472 | Percentage of short stay residents who were assessed and appropriately given the seasonal influenza vaccine | Short Stay | lower_is_worse | percentage | V18; pre-removal snapshot; annual seasonal measure | suppressed | measure_retirement_scheduled_2027_01_01, annual_only |
| MDS | 479 | Percentage of long stay residents with pressure ulcers | Long Stay | higher_is_worse | percentage | V16/V18 specification and risk-adjustment transition | descriptive_only | specification_and_risk_adjustment_segment_required, scheduled_risk_adjustment_update_2027, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 480 | Percentage of long stay residents with new or worsened bowel or bladder incontinence | Long Stay | higher_is_worse | percentage | V16/V18 specification and risk-adjustment transition | descriptive_only | specification_and_risk_adjustment_segment_required, scheduled_risk_adjustment_update_2027, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| MDS | 481 | Percentage of long stay residents who received an antipsychotic medication | Long Stay | higher_is_worse | percentage | Legacy-to-hybrid break effective 2026-01-01 | suppressed | legacy_to_hybrid_series_break |
| CLAIMS | 521 | Percentage of short stay residents who were rehospitalized after a nursing home admission | Short Stay | higher_is_worse | percentage | June 2025 technical specification; model lineage retained | descriptive_only | overlapping_claims_periods_not_independent, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| CLAIMS | 522 | Percentage of short stay residents who had an outpatient emergency department visit | Short Stay | higher_is_worse | percentage | June 2025 technical specification; ED measure lineage retained | descriptive_only | overlapping_claims_periods_not_independent, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| CLAIMS | 551 | Number of hospitalizations per 1000 long-stay resident days | Long Stay | higher_is_worse | rate_per_1000_long_stay_resident_days | June 2025 technical specification; negative-binomial model | descriptive_only | overlapping_claims_periods_not_independent, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |
| CLAIMS | 552 | Number of outpatient emergency department visits per 1000 long-stay resident days | Long Stay | higher_is_worse | rate_per_1000_long_stay_resident_days | June 2025 technical specification; ED measure and negative-binomial model | descriptive_only | overlapping_claims_periods_not_independent, direction_owner_review_required, meaningful_change_threshold_unresolved, minimum_history_requirement_unresolved, chronological_validation_incomplete |

All 21 thresholds have a null numeric value and `owner_review_required` status. Percentage measures express the threshold unit as percentage points; claims rate measures 551/552 express it as events per 1,000 long-stay resident days.

All 21 history requirements have a null `minimum_independent_periods` and `owner_review_required` status. The unit is `distinct_comparable_reporting_periods`. The implementation deliberately does not translate three archive vintages, four quarter cells from one rolling period, or overlapping claims windows into an invented independent sample count.

All 21 chronological validation states are `not_started`; the proposed later validation method is walk-forward or expanding-window. The policy records the four shared unresolved gates in every descriptive-only measure's `reason_codes`. Measure-specific boundaries and claims-overlap restrictions are additional reasons.

## 3. Direction interpretation

Direction is applied to the source-reported measure score, not the CMS star rating. A positive oriented change means movement in the adverse direction:

- `higher_is_worse`: current score minus previous score.
- `lower_is_worse`: previous score minus current score.

The implementation uses Python `Decimal`, rejects booleans, invalid strings, NaN and infinities, and does not label the difference statistically significant or clinically meaningful.

CMS Provider Data Catalog quality-measure guidance describes lower values as better for adverse outcome/utilization measures and higher percentages as better for flu and pneumococcal vaccination measures. The mapping in this policy is a proposed interpretation of those source definitions, not a claim that CMS publishes a universal direction field. It still requires owner review before forecast policy is approved.

## 4. Historical and lifecycle evidence

### TASK-0007 bounded archive feasibility

The accepted comparability assessment examined three archive vintages: 2026-06-24, 2026-08-26, and 2026-10-28. Each contained 17 target MDS rows and four target claims rows.

- The only exact repeated MDS reporting period across the three vintages was `2024Q3-2025Q2`, for PDC codes 454 and 472 in the June and August archives. Score, footnote, description, and Five-Star inclusion were unchanged; Processing Date changed.
- The repeated 454/472 period is one annual revision comparison, not a multi-period trajectory.
- No exact MDS reporting keys were shared in comparisons involving the October vintage.
- Claims reporting periods were `20241001-20250930`, `20250101-20251231`, and `20250401-20260331`. No exact same reporting key repeated. The windows overlap in calendar time and are not independent samples.
- CMS collection intervals are distinct from published MDS Measure Periods and claims reporting periods. Collection dates were not substituted for reporting periods.

### TASK-0014 accepted history derivative

The accepted TASK-0014 trend derivative contains 243 source-occurrence versions and 151 canonical observations across measures and different observation grains. These totals are not 151 independent observations for every measure. The derivative reports 90 canonical MDS quarter observations, 45 four-quarter-window observations, four annual observations, and 12 claims-period observations. All 12 claims observations have overlapping-period references. Publication versions remain provenance, not extra independent samples.

### Material measure boundaries

- **PDC 409 and 472:** scheduled for removal from the NHQI measure set effective 2027-01-01. Keep historical records descriptive; suppress future NHQI forecasts after removal.
- **PDC 410:** legacy assessment-only falls measure changes to hybrid Falls with Major Injury effective 2027-01-01. Do not carry the legacy series forward; CMS public reporting for the hybrid measure is scheduled to begin in October 2027.
- **PDC 481:** legacy MDS-only antipsychotic series transitions to the hybrid measure effective 2026-01-01. Do not backcast the hybrid definition into the legacy series.
- **PDC 401:** preserve the documented V16→V18 specification boundary.
- **PDC 406, 451, 479, and 480:** preserve documented V19 risk-adjustment recalibration boundaries effective 2027-01-01. PDC 406 retains N026.03; the V19 update does not establish a measure-definition change.
- **PDC 454:** annual long-stay influenza measure; it remains distinct from the vaccine component measure. The one repeated annual reporting period in the sample is not enough for a forecast trajectory.
- **Claims 521/522/551/552:** preserve the June 2025 claims technical-specification lineage; claims family remains separate from MDS. The sample's rolling reporting windows overlap.

### CMS V19 Appendix verification — PDC 406

The owner inspected the CMS V19-associated-manuals ZIP in Codespaces without extracting or modifying the archive. Its SHA-256 was verified in the terminal as:

`9331e89ea8bc7014e2384adc902800ddc6a6cdcb794434827a7eb1eba0721b2a`

- Archive member: `risk_adjustment_appendix_file_mds_v19_effective_1_1_27.xlsx`.
- Worksheet: `Schedule for Risk-Adjustment`, LS Catheter rows 2–6. Update ID 4 is associated with manual specification 18.0 and the January 2026 update; Update ID 5 is associated with specification 19.0, effective January 2027, with calculation application dates `01/01/2027 - Present`.
- CMS states that Update ID 5 uses assessment data received for `2024Q4 - 2025Q3`. This is CMS model-development input metadata, not additional Bethel facility observations and not an independent-history count.
- Worksheet `LS Catheter` shows coefficient changes from Update ID 4 to Update ID 5: intercept `-4.4683 → -4.6472`; Bowel Incontinence `0.3637 → 0.3582`; Pressure Ulcer `2.0323 → 1.9955`.
- The project crosswalk's measure reference remains `N026.03`. The historical `specification_version` remains `V16/V18` because it describes the accepted historical source period and must continue to match the crosswalk. The V19 recalibration is represented separately with the existing `specification_and_risk_adjustment_segment_required` and `scheduled_risk_adjustment_update_2027` reason markers in PDC 406's `reason_codes` and `series_notes`.
- No PDC 406 entry is added to `config/measure_specification_boundaries.json`: the inspected evidence establishes a risk-adjustment update, not a new N026.03 measure-definition boundary. The dashboard audit's scheduled-risk-adjustment timeline mechanism already derives this event from the policy marker.
- The ZIP remains outside the repository. No raw archive or workbook was committed; no accepted DuckDB/source data was read or modified.

This evidence resolves the technical mapping discrepancy only. It does not approve the proposed direction, meaningful-change threshold, minimum independent-period requirement, forecast eligibility, or TASK-0021.

## 5. Implementation and validation

### Files added or modified

- `config/measure_deterioration_policy.json`: 21 explicit policies and stable reasons.
- `src/snf_quality_intelligence/measure_eligibility.py`: crosswalk/policy validation, exact Decimal direction arithmetic, fail-closed eligibility evaluation.
- `tests/unit/test_measure_eligibility.py`: complete crosswalk coverage, directions, threshold/history null policy, lifecycle boundaries, Decimal direction tests, invalid numeric handling, exact source identity/version, reason-code completeness, and fail-closed cases.
- `docs/superpowers/specs/2026-12-12-task-0020-measure-eligibility-design.md`.
- `docs/superpowers/plans/2026-12-12-task-0020-measure-eligibility.md`.
- Project governance/roadmap synchronization: `README.md`, `AGENTS.md`, `tasks/plan.md`, `tasks/todo.md`, and `docs/architecture.md`.

### TDD and CI record

Test-first development produced recorded RED results before the fixes. The code/policy change was verified by [run 49073243507](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49073243507), on commit `dd08aad36e768a713aeb6d772d986b230442ce22`. After consolidating the feature branch into two logical commits and synchronizing the README review link, [run 49073741398](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49073741398) passed on final branch head `ed277eeb4ab4844c1fa8fca1ac17de65d056411e`:

- Python 3.12.16
- `uv sync --dev`: passed
- `uv run pytest`: **308 passed in 12.13 seconds**
- `uv run ruff check .`: **All checks passed**

The only changes after that code/test head are design/evidence/governance documentation. No code changed after the verified run. CI ran full project tests and Ruff; a separate focused-only test invocation and local `git diff --check` were not run by this GitHub-connector execution. The actual test and lint logs are the evidence for the pass claim.

### Data and dependency integrity

- No raw CMS archive was fetched or altered.
- The accepted TASK-0014 DuckDB derivative was not mounted, queried, written, or rehashed by TASK-0020.
- No data-store schema, source registry, P0/P1 contract, dependency, or lockfile changed.
- No LLM/plugin service received project data.
- No merge, release, deployment, or `main` branch change occurred.

## 6. Statistical method guidance for later tasks

TASK-0020 does not train models. The design document records the downstream modeling ladder and validation requirements:

1. Last-observation naive baseline first.
2. Drift/simple trend only when independent comparable periods support it.
3. Seasonal-naive/exponential smoothing only for regular, non-overlapping series with enough complete seasonal cycles.
4. ARIMA/state-space only after stable frequency, sufficient history, chronological holdouts and diagnostics.
5. Binomial/other GLMs only when response denominator/exposure and likelihood are available.
6. Negative-binomial count models only when count and exposure data exist; the published 551/552 risk-standardized rates are not raw counts.
7. Hierarchical/Bayesian models only after a justified multi-facility cohort and an owner-approved pooling design exist.

Forecast comparison must use chronological rolling-origin/expanding-window evaluation. Time-series split utilities that assume equally spaced samples must not be used directly on overlapping claims windows or irregular/annual series. Metrics and prediction intervals must match the measure scale and forecast horizon; calibrated probabilities are withheld until calibration can actually be evaluated.

## 7. Owner decisions that remain open

- TASK-0007's bounded three-vintage historical-comparability assessment was owner-accepted 2026-12-13 within its documented scope and limitations. That acceptance does not approve TASK-0020 policy or authorize TASK-0021.
- Direction assignments in the policy remain proposed and require owner review before model use.
- Numeric meaningful-change thresholds remain null until a defensible measure-specific method and evidence are approved.
- Minimum independent reporting-period requirements remain unresolved; no universal minimum has been invented.
- Chronological validation has not started because no measure currently meets the full set of approved gates.
- TASK-0011 owner-acceptance/evidence integration remains separately unresolved.
- TASK-0021 and all later modeling remain gated; do not treat this technical implementation as approval to fit a model.

## 8. Sources

- Project feasibility evidence: `docs/CMS_MEASURE_COMPARABILITY.md`.
- Accepted history evidence: `docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md`.
- CMS MDS Quality Measures and User's Manuals / V19 announcements: https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures
- CMS Provider Data Catalog quality-measure definitions: https://data.cms.gov/provider-data/topics/nursing-homes/quality-measures
- Forecasting: Principles and Practice — rolling-origin evaluation and short-series limitations: https://otexts.com/fpp3/toolbox.html and https://otexts.com/fpp3/practical.html
- scikit-learn `TimeSeriesSplit` equal-spacing assumption: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html
- statsmodels GLM families: https://www.statsmodels.org/stable/glm.html
- SciPy statistical tests and resampling: https://docs.scipy.org/doc/scipy/reference/stats.html

**Conclusion:** TASK-0020 is technically implemented and CI-verified on its feature branch. It establishes a transparent per-measure policy and prevents forecasts when evidence gates are open. TASK-0007's bounded historical-comparability review was owner-accepted on 2026-12-13, but all TASK-0020 policy decisions remain open. It does not approve model fitting, resolve thresholds/history by assumption, or replace the repository owner's explicit review. See the [owner policy review matrix](../reviews/2026-12-13-task-0020-owner-policy-review-matrix.md).
