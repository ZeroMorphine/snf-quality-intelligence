# TASK-0020 — Measure-Specific Deterioration and Forecast Eligibility Design

**Date:** 2026-12-12  
**Status:** Approach accepted; technical implementation and CI verification complete; per-measure policy approval and owner acceptance pending  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)

## Intent

Define an auditable, measure-specific direction of deterioration, meaningful-change threshold state, and forecast-eligibility disposition for the 21 MDS and Medicare claims measure codes represented in the accepted TASK-0014 history.

The purpose is to establish a defensible boundary between descriptive signals and measures that may later enter TASK-0021 baseline forecasting. This task does not train models or claim that the available sample is forecast-ready.

## Goals

- Define the adverse direction of each source score from the measure's numerator/outcome meaning.
- Preserve source family, measure code, resident population, score unit, CMS specification lineage, and lifecycle boundaries.
- Make the meaningful-change threshold explicit for each measure, including its unit and evidence status.
- Evaluate forecast eligibility conservatively and explain every suppression or descriptive-only decision with stable reason codes.
- Keep the decisions machine-readable, independently testable, and linked to source evidence.

## Non-goals and anti-goals

- No prediction, model fitting, model selection, causal inference, compliance conclusion, clinical recommendation, aggregate facility risk score, or automated operational action.
- No facility/resident-level data beyond the existing public facility-level CMS measures.
- No new CMS acquisition, no accepted DuckDB mutation, no new schema in accepted data stores, and no external data transmission.
- No arbitrary universal threshold, fabricated minimum history count, or claim that publication snapshots are independent observations.
- No statistical package or runtime dependency added in TASK-0020.

## Approaches considered

1. **Hard-code directions and thresholds in Python.** Rejected because policy changes would be harder to review and test independently from implementation.
2. **Versioned policy configuration plus small pure-Python validation/orientation helpers.** Selected. It matches existing repository crosswalk/configuration patterns, keeps decisions reviewable, and requires no new dependency.
3. **Defer all direction decisions until model training.** Rejected because the meaning and sign of each measure can be documented now without training or forecast claims.

## Measure direction contract

Direction is defined on the source-reported measure score, not on the CMS star rating:

- `higher_is_worse`: an increase in the reported adverse-event or utilization rate represents deterioration.
- `lower_is_worse`: a decrease in the reported protective-care rate represents deterioration.
- `unresolved`: the measure definition does not yet support a defensible direction.

A direction-oriented change is positive when the measure moves in the adverse direction. For a score pair (previous, current):

- `higher_is_worse`: oriented change = current − previous.
- `lower_is_worse`: oriented change = previous − current.

The calculation must use decimal arithmetic and preserve the source unit. It is descriptive arithmetic only; it does not establish statistical significance or meaningful change.

## Meaningful-change threshold contract

Each measure receives its own threshold record. At this stage, every numeric threshold remains null and marked `owner_review_required`. The configuration records the appropriate unit (percentage points or rate per 1,000 long-stay resident days) and why a threshold is not yet approved.

A defensible threshold requires an explicit method and evidence, such as validated measurement uncertainty, source-provided confidence limits, a defensible minimum important difference, or adequate within-measure historical process variation. The current source sample does not justify selecting a universal percentage-point or rate threshold. Thresholds must not be inferred from peer benchmarks, CMS star cut-points, or a convenient round number.

## Eligibility contract

The policy uses three operational dispositions:

- `eligible`: all approved direction, threshold, history, comparability, and chronological evaluation gates pass.
- `descriptive_only`: the series can be displayed descriptively, but one or more prerequisites for a forecast remain unresolved or incomplete.
- `suppressed`: a specific lifecycle or specification break prevents a forecast for the target series until a new, valid series is established.

No measure is eligible at this stage. TASK-0007's three-vintage assessment found only one annual reporting period repeated in MDS codes 454 and 472, no exact repeated claims reporting keys, and no multi-period evidence sufficient to approve forecasting. TASK-0014 preserved 243 source-occurrence versions and 151 canonical observations; those counts are across measures and reporting periods, not a per-measure independent sample size.

Additional rules:

- MDS quarterly values must be segmented by applicable specification/risk-adjustment version; no forecast trajectory may cross a documented break.
- Annual vaccine measures remain annual and must not be converted to quarterly observations.
- Claims periods remain exact date ranges; overlapping windows are not treated as independent observations or as regular quarterly samples.
- Missing, blank, unavailable, duplicate, and conflicting values remain distinct states.
- Minimum distinct-period requirements and chronological validation design remain explicit unresolved gates until evidence supports a policy. Random train/test splits are prohibited for longitudinal series.
- Retired measures are historical/descriptive only for future target prediction. New hybrid/respecified measures require a new post-effective-date comparable history.

## Initial direction assessment

The initial direction mapping is derived from the CMS-published measure descriptions and the reviewed specification crosswalk:

- MDS adverse outcome/utilization measures (401, 404, 406, 407, 408, 409, 410, 434, 451, 452, 479, 480, 481): `higher_is_worse`.
- MDS protective vaccination measures (415, 430, 454, 472): `lower_is_worse`.
- Claims rehospitalization, emergency-department use, and hospitalization-rate measures (521, 522, 551, 552): `higher_is_worse`.

These are direction interpretations of the measure outcome, not assertions that CMS publishes an explicit “higher/lower is worse” field for every row. CMS’s Provider Data Catalog quality-measures guidance explicitly describes lower percentages as better for adverse outcomes/utilization and higher percentages as better for flu/pneumonia vaccination measures. The policy maps those published interpretations to score direction: an adverse-rate increase is deterioration; a vaccination-rate decrease is deterioration. The mapping remains proposed and requires owner review before modeling. The CMS PDC page also explains that published facility-level quality measures describe aggregate facility performance, not individual resident experience.

## Important lifecycle boundaries

- PDC 409 and 472 are scheduled for removal from the NHQI measure set effective 2027-01-01; CMS states removed measures will be removed from Medicare.gov/PDC beginning with the January 2027 refresh while historical public archive data remains available. Retain historical descriptions; do not forecast future NHQI outcomes after removal.
- PDC 410 changes from the legacy assessment-only falls measure to the hybrid Falls with Major Injury measure effective 2027-01-01. Do not carry the legacy baseline across the transition.
- PDC 481 has a legacy-to-hybrid break effective 2026-01-01. Do not backcast the hybrid definition or join the two series.
- PDC 401, 451, 479, and 480 have documented MDS specification/risk-adjustment boundaries. Keep each version segment separate; the V19 risk-adjustment updates for applicable measures take effect 2027-01-01.
- Claims remain a separate family with June 2025 technical-specification lineage; do not apply MDS version rules to claims.

CMS announced the MDS v19.0 manual on 2026-12-01 with an effective date of 2027-01-01, including the hybrid measure changes, risk-adjustment updates, and removal of 14 NHQI measures. The project must use the effective date—not the publication date—to segment measure history.

## Implementation choices

- Store all 21 policies in `config/measure_deterioration_policy.json`.
- Add a small `measure_eligibility.py` module for configuration validation, Decimal-based direction orientation, and deterministic eligibility disposition.
- Tests independently pin the complete measure set and key lifecycle/threshold invariants.
- Generate an evidence report from the accepted TASK-0007/TASK-0014 evidence; do not fabricate a live database re-read. [Technical evidence](../evidence/2026-12-12-task-0020-measure-eligibility.md).

## Acceptance criteria

- Exactly 21 unique measure policies match the current TASK-0014 measure crosswalk.
- Every policy includes source family, code, resident type, unit, direction rationale, threshold state/unit, lifecycle/series notes, eligibility disposition, and reason codes.
- No numeric meaningful-change threshold or minimum history count is introduced without approved evidence.
- Direction-oriented change is correct for both direction classes and uses Decimal arithmetic.
- Retired and hybrid-transition measures cannot be marked eligible.
- No forecast is marked eligible while the threshold, minimum history, or chronological validation gates are unresolved.
- Focused and full tests plus Ruff pass; no data, dependency, or source acquisition changes occur.

## Official and project evidence

- CMS MDS Quality Measures and User's Manuals: https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures
- CMS NHQI announcements: https://www.cms.gov/medicare/quality/nursing-home-improvement/announcements
- CMS claims technical specifications (June 2025 update): linked from the CMS Quality Measures page.
- Project historical comparability: `docs/CMS_MEASURE_COMPARABILITY.md`
- Accepted historical trend evidence: `docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md`

## Owner boundary

This task defines policy and eligibility only. TASK-0007's bounded three-vintage assessment was owner-accepted on 2026-12-13 within its documented scope and limitations. That acceptance does not approve any TASK-0020 policy item. This task does not authorize TASK-0021 model training, additional data acquisition, data-store schema changes, external statistical services, deployment, or merging to `main`; TASK-0021 remains separately gated on owner-approved policy, sufficient comparable independent history, chronological evaluation design, and explicit authorization. See the [owner policy review matrix](../reviews/2026-12-13-task-0020-owner-policy-review-matrix.md).


## Statistical modeling readiness and method selection for downstream tasks

TASK-0020 establishes policy boundaries; it does not select or fit a forecast model. The following method-selection rules guide TASK-0021–0023 and prevent using an estimator simply because a Python package exposes it.

### 1. Respect the statistical unit and published score

- The unit is one facility, one measure code, one resident population, one comparable specification segment, and one distinct reporting period.
- A published percentage is not the same thing as a numerator/denominator pair. Do not fit a binomial likelihood, derive a standard error, or create a confidence interval from a percentage alone when the underlying denominator is unavailable.
- PDC 551/552 are risk-standardized rates per 1,000 long-stay resident days. The CMS claims methodology uses a negative-binomial risk-adjustment model on event counts and resident-day exposure. A published facility risk-standardized rate is not a raw count/exposure pair; do not refit a negative-binomial model from the displayed rate alone.
- MDS quality-measure values are published measure outputs, often rolling four-quarter values. Do not treat Q1–Q4 component fields or repeated four-quarter averages as independent rows. Keep annual-only measures annual.
- Claims reporting periods are exact date ranges. Overlapping date ranges are dependent windows, not equally spaced independent quarters.

### 2. Model ladder (only after eligibility is approved)

1. **Naive persistence baseline:** last observed comparable value. This should be the first baseline for a short facility-specific series.
2. **Drift / simple trend baseline:** only when a measure has enough distinct comparable periods to estimate and validate a slope without crossing specification changes.
3. **Seasonal-naive / exponential smoothing:** only for genuinely regular, non-overlapping series with enough repeated seasonal cycles. Do not seasonally model annual flu measures with only one repeated period.
4. **ARIMA / state-space candidates:** only after a stable frequency, adequate distinct history, and chronological holdouts are demonstrated. Parameter count and noise determine the data needs; there is no universal "30 observations" rule.
5. **Binomial / beta-family or other GLM:** only when the response scale, denominator/exposure, and risk-adjustment method support that likelihood. The public aggregate rate alone may not be sufficient.
6. **Negative-binomial count model:** only when event counts and exposure are available and the count process is the intended estimand. Do not substitute a published risk-standardized score for raw count data.
7. **Hierarchical / Bayesian models:** defer until there is an approved, defensible multi-facility comparison cohort and a clear pooling strategy. One facility and a handful of time points do not justify a complex hierarchical structure.

Any candidate must beat the simple baseline on chronological out-of-sample forecasts. A more complex model is not justified by in-sample fit alone.

### 3. Validation and uncertainty

- Use expanding-window or rolling-origin evaluation. Every training window must precede its test period. Never shuffle observations.
- Standard `TimeSeriesSplit` assumes equally spaced samples for comparable test-fold durations; claims windows and annual series that do not meet that condition require custom period-aware splits or remain suppressed.
- Report each measure/horizon separately: MAE and RMSE for absolute error, MASE only when its scaling baseline is well-defined, and signed bias to detect systematic over- or under-forecasting. Avoid MAPE where values can be zero or close to zero.
- Evaluate prediction-interval coverage and width when probabilistic forecasts are considered. Do not report calibrated probabilities or interval coverage without enough distinct holdouts.
- Model residuals and prediction intervals must respect bounded percentages and rate scales; default Gaussian intervals are not automatically appropriate for bounded outcomes.
- Statistical significance, a numeric meaningful-change threshold, clinical importance, and forecast accuracy are different concepts. None substitutes for another.

### 4. Tooling decision

No dedicated ChatGPT symbolic-mathematics or statistical-modeling plugin was identified in the plugin-directory search. Data is a general data-analysis app and Scite is a literature/citation app; they may assist exploratory work or method research if connected, but neither is part of the computation path.

The project should keep exact direction arithmetic in the standard library (`Decimal`). In later, scoped tasks:
- **SciPy** is a candidate for validated statistical tests and resampling/bootstrapping when their assumptions and sample size are appropriate.
- **statsmodels** is a candidate for classical time-series and generalized linear models, including state-space/exponential-smoothing and supported GLM families.
- **scikit-learn** may be used for simple estimators and time-series splitting only where its assumptions fit the actual period spacing.
- **NumPy/pandas** may support numerical arrays and data preparation, but no package should be added merely to make the project appear more sophisticated.

No statistical dependency is required for TASK-0020. Any future dependency requires its own task-level justification, license/maintenance review, lockfile change, and CI verification.

### References for downstream method design

- Forecast evaluation and rolling-origin cross-validation: https://otexts.com/fpp3/toolbox.html
- Short-series limits and why there is no universal minimum sample count: https://otexts.com/fpp3/practical.html
- scikit-learn time-series split assumptions about equal spacing: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html
- statsmodels GLM families, including binomial and negative-binomial variance structures: https://www.statsmodels.org/stable/glm.html
- SciPy hypothesis tests and resampling methods: https://docs.scipy.org/doc/scipy/reference/stats.html
- CMS claims-based technical specifications and model lineage: https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures
