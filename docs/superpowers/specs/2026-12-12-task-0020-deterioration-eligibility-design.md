# TASK-0020 — Measure-specific deterioration definitions and eligibility

**Status:** Draft for owner review  
**Authorization:** Owner accepted the bounded TASK-0007 findings and authorized TASK-0020 only on 2026-12-12.  
**Target:** Bethel Home — Miravida Living, CCN `525554`  
**Scope:** Define the unit, directional meaning, specification boundaries, threshold policy, history screening floors, and current suppression status for each of the 21 observed CMS quality-measure codes.

## Decision summary

TASK-0007 does not establish a multi-period forecast-ready history for any of the 21 observed measures. The only exact repeated MDS reporting period is `2024Q3-2025Q2`, shared by codes 454 and 472 in two archive releases. Those repeated records were unchanged in the compared measure fields; this is one publication-revision check, not a second independent annual observation. The claims windows advance and overlap, with no exact repeated reporting key or non-overlapping sequence demonstrated in the bounded sample.

The TASK-0020 configuration therefore records **zero currently forecast-eligible measures**. It defines the direction of deterioration by measure construct but sets no numeric meaningful-change thresholds. All measures remain suppressed pending sufficient independent history, compatible specification segments, measure-specific threshold evidence, and later chronological validation.

## Scope and non-goals

In scope:
- exact inventory of the 17 observed MDS and four claims codes;
- per-measure worsening direction, population, metric unit, source family, observation grain, and canonical value field;
- specification, risk-adjustment, hybridization, and lifecycle boundaries;
- conservative minimum-history screening floors and chronological holdout requirements;
- explicit forecast suppression and numeric-threshold policy;
- machine-readable configuration and contract tests.

Out of scope:
- training, baseline forecasts, candidate models, feature engineering, calibration, probability estimates, alert UI, automatic deterioration labels, or recommendations;
- new CMS source acquisition or archive download;
- modification of the accepted TASK-0014 database or any raw/source artifact;
- changes to dashboard UX, operational workflow, or resident-level inference.

## Direction definitions

The direction is a construct-based interpretation of the public measure description. It is not presented as a CMS alert rule, a causal claim, a compliance determination, or a judgment about an individual resident.

- A higher adverse-event, functional-decline, medication-use, hospitalization, or emergency-department measure value is directionally adverse.
- A lower assessed-and-appropriately-vaccinated coverage value is directionally adverse.
- MDS codes 415, 430, 454, and 472 are therefore `decrease_is_deterioration`; all other observed codes are `increase_is_deterioration`.
- Codes 551 and 552 are rates per 1,000 long-stay resident days, not percentages. Other listed measures use percentages.
- Claims forecasts, should a future task authorize them, target `canonical_adjusted_score`; observed and expected scores remain context fields, not separate forecast targets.

This direction field alone must not trigger a label, alert, or decision. A numeric meaningful-change threshold is deliberately unset for every code.

## History screening floors

These are conservative **TASK-0020 screening proposals**, not CMS requirements, not guarantees of model suitability, and not authorization to forecast. TASK-0022 must re-evaluate them against actual data density and chronological performance.

| Measure grain | Minimum distinct periods | Minimum training periods | Chronological holdout | Additional requirement |
|---|---:|---:|---:|---|
| Quarterly MDS | 12 | 8 | 4 | Consecutive calendar quarters within one compatible specification/calibration segment. |
| Annual/seasonal MDS | 8 | 5 | 3 | Same annual or seasonal definition; no quarterly inference from footnote 28. |
| Claims reporting period | 5 | 3 | 2 | Full 12-month periods that do not overlap, within one compatible claims specification/reference-year segment. |

Counting rules:
1. Count distinct, resolved numeric reporting periods, not publication snapshots or source-version rows.
2. Preserve source family, measure code, resident population, observation grain, exact period bounds, and specification segment as part of observation identity.
3. Do not count `mds_four_quarter_window` in addition to its quarterly values.
4. Do not infer quarter values for annual MDS codes 454 and 472. CMS footnote 28 is the annual-only indicator in this evidence.
5. Do not convert claims rolling 12-month windows into quarters, use overlapping windows as independent samples, or treat observed/expected scores as separate prediction targets.
6. Conflicted, unresolved, duplicate, missing, blank, footnoted-unavailable, or semantically incompatible observations cannot silently satisfy the history floor.
7. A floor passing only makes a measure eligible for later review; it does not make the measure forecast-eligible automatically.

The three sampled archive releases span a bounded date range, but that does not prove every measure has 12 consecutive quarterly observations. A per-measure/per-segment database audit is required before any later eligibility promotion.

## Numeric threshold policy

All 21 numeric thresholds are `null` with status `not_established`. TASK-0007 contains no evidence that supports an arbitrary percentage-point or rate threshold.

A future threshold proposal must be measure-specific and consider at least:
- source precision and rounding;
- denominator and measurement variability, where documented;
- observation frequency and reporting-period construction;
- risk-adjustment and technical-specification versions;
- the difference between ordinary variation, publication revision, and material deterioration;
- enough independent history to estimate variability without leakage.

No binary deterioration label or alert should be emitted until the threshold is documented and explicitly owner-approved. CMS directionality is not a substitute for threshold evidence.

## Specification and lifecycle safeguards

- **401:** preserve N028.03/V16 versus N028.04/V18 specification segments.
- **451:** preserve N035.04/V16 versus N035.06/V18 and the V19 risk-adjustment recalibration effective 2027-01-01.
- **479:** preserve N045.01/V16 versus N045.02/V18 and the V19 risk-adjustment recalibration effective 2027-01-01.
- **480:** preserve N046.01/V16 versus N046.02/V18 and the V19 risk-adjustment recalibration effective 2027-01-01.
- **481:** legacy MDS-only N031.04 and hybrid N047.01 are separate series; the hybrid definition is effective 2026-01-01. Do not backcast or stitch.
- **410:** legacy MDS-only N013.02 and hybrid N048.01 are separate series; the hybrid definition is effective 2027-01-01, with public reporting beginning October 2027. Do not stitch.
- **409 and 472:** removal from NHQI is effective 2027-01-01. Treat as historical-only after the effective date; do not extend a current forecast beyond retirement.
- **Claims 521/522/551/552:** retain the 2024 and June 2025 technical-specification/reference-year distinction. The exact claims effective-date mapping remains unresolved in the current evidence and must be sourced before segment continuity is asserted. The Section GG change is specific to ED codes 522 and 552; do not apply it to 521 or 551.

A stable PDC code is not proof of semantic continuity. Future model keys must include specification segment and population; an incompatible segment is a separate series unless validated.

## Current eligibility disposition

| Family / measure group | Current status | Reason |
|---|---|---|
| MDS quarterly codes other than 410/481 | Suppressed | Bounded sample does not establish 12 consecutive eligible periods per measure and compatible segment. |
| MDS 410 and 481 | Suppressed | Series breaks plus insufficient history; legacy and hybrid definitions cannot be stitched. |
| MDS annual codes 454 and 472 | Suppressed | Only one distinct annual period is repeated across two snapshots; no eight-period annual history. |
| MDS 409 and 472 after 2027-01-01 | Historical-only | CMS lifecycle removal boundary. |
| Claims 521/522/551/552 | Suppressed | Three overlapping, non-identical windows do not establish five non-overlapping 12-month periods; specification/reference-year boundary mapping also remains open. |

**Current result:** 21 definitions; zero forecast-eligible measures; zero numeric thresholds established.

## Validation contract

The machine-readable contract tests verify:
- exactly the 21 observed codes, in the correct source families;
- direction for the four vaccination coverage measures versus the other measures;
- measure units, observation grain, and canonical target fields;
- no threshold or forecast eligibility silently enabled;
- 12/8/4, 8/5/3, and 5/3/2 screening/holdout floors;
- no annual-to-quarter inference, claims overlap counting, or four-quarter-window double-counting;
- known specification breaks, retirement events, and claims Section GG scope;
- owner authorization does not expand into TASK-0021 or later work.

## Sources and evidence boundary

Project evidence:
- [TASK-0007 comparability assessment](../../CMS_MEASURE_COMPARABILITY.md)
- [TASK-0006 historical archive inventory](../../CMS_HISTORICAL_ARCHIVE_INVENTORY.md)
- [Specification boundaries](../../../config/measure_specification_boundaries.json)
- [Accepted TASK-0014 trend-engine design/evidence](2026-12-12-task-0014-measure-trend-engine-design.md)

CMS source references are listed in the TASK-0007 report, including the Nursing Home Quality Measures page, MDS and claims datasets, and CMS Data Collection Intervals. The current CMS page states that MDS QM User's Manual v19.0 was released 2026-12-01 and is effective 2027-01-01; the new hybrid Falls with Major Injury and Long-Stay Antipsychotic specifications, removal of 14 measures, and risk-adjustment appendix require code-specific lifecycle mapping. [CMS Quality Measures](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures).

This configuration describes the accepted bounded sample; it does not claim continuous archive coverage or replace a future full database audit.
