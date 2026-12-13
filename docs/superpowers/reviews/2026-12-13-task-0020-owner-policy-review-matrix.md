# TASK-0020 — Owner Policy Review Matrix

**Review status:** Source-score direction mapping approved by the owner on 2026-12-13; thresholds, minimum-history requirements, and chronological validation remain pending.  
**Date prepared:** 2026-12-13 (America/Chicago)  
**Repository:** ZeroMorphine/snf-quality-intelligence  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN 525554)  
**Canonical implementation:** phase-0/task-0020-measure-eligibility  
**Canonical policy:** config/measure_deterioration_policy.json  
**Related review:** [TASK-0020 pull request #20](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/20)

## 1. Decision boundary

TASK-0007's bounded three-vintage comparability assessment was owner-accepted on 2026-12-13 within that assessment's stated scope and limitations. That acceptance satisfies the historical-assessment review checkpoint; it does not approve any TASK-0020 direction, threshold, minimum-history rule, forecast disposition, model, or validation result.

This matrix now records the owner's direction decision and the remaining open policy gates. The canonical JSON and this matrix are synchronized to that decision:

- All 21 source-score directions are owner-approved (`direction_status: approved`).
- All 21 numeric meaningful-change thresholds remain null and owner_review_required.
- All 21 minimum independent reporting-period requirements remain null and owner_review_required.
- All 21 chronological validation states remain not_started.
- Current disposition remains 17 descriptive_only, four suppressed, zero forecast-eligible.

## 2. Per-measure direction and comparability review

“Higher score = adverse” and “Lower score = adverse” describe the approved interpretation of the source-reported score, not the CMS star rating. The owner approved the exact 21-code mapping on 2026-12-13.

| Measure | CMS measure | Resident group | Approved adverse direction | Score unit / threshold unit | Current disposition | Definition, lifecycle, or history note | Owner direction decision |
|---|---|---|---|---|---|---|---|
| MDS 401 | Percentage of long stay residents whose need for help with daily activities has increased | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | V16→V18 specification segment; do not join across boundary without explicit comparability evidence. | Approved by grouped owner decision (2026-12-13) |
| MDS 404 | Percentage of long stay residents who lose too much weight | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | V16/V18 lineage; reviewed numerator/exclusions were materially consistent, but repeated-period history remains inadequate. | Approved by grouped owner decision (2026-12-13) |
| MDS 406 | Percentage of long stay residents with a catheter inserted and left in their bladder | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | CMS V19 Appendix confirms catheter risk-adjustment Update ID 5 (specification 19.0), effective 2027-01-01; N026.03 remains unchanged. This is a risk-adjustment boundary, not a measure-definition transition. Historical crosswalk version remains V16/V18. | Approved by grouped owner decision (2026-12-13) |
| MDS 407 | Percentage of long stay residents with a urinary tract infection | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | No material lifecycle boundary identified in the reviewed project crosswalk; source-history evidence remains insufficient. | Approved by grouped owner decision (2026-12-13) |
| MDS 408 | Percentage of long stay residents who have depressive symptoms | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | No material lifecycle boundary identified in the reviewed project crosswalk; source-history evidence remains insufficient. | Approved by grouped owner decision (2026-12-13) |
| MDS 409 | Percentage of long stay residents who were physically restrained | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Suppressed | Scheduled NHQI removal effective 2027-01-01; historical-only after removal. | Approved by grouped owner decision (2026-12-13) |
| MDS 410 | Percentage of long stay residents experiencing one or more falls with major injury | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Suppressed | Legacy assessment-only measure transitions to hybrid Falls with Major Injury effective 2027-01-01; do not stitch legacy and hybrid series. Public reporting expected October 2027. | Approved by grouped owner decision (2026-12-13) |
| MDS 415 | Percentage of long stay residents assessed and appropriately given the pneumococcal vaccine | Long Stay | Lower score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | Long-stay pneumococcal main measure; do not confuse with the distinct vaccine component measure. | Approved by grouped owner decision (2026-12-13) |
| MDS 430 | Percentage of short stay residents assessed and appropriately given the pneumococcal vaccine | Short Stay | Lower score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | Short-stay pneumococcal main measure; do not confuse with the distinct component measure. | Approved by grouped owner decision (2026-12-13) |
| MDS 434 | Percentage of short stay residents who newly received an antipsychotic medication | Short Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | Short-stay newly received antipsychotic medication; no material lifecycle break identified in reviewed crosswalk. | Approved by grouped owner decision (2026-12-13) |
| MDS 451 | Percentage of long stay residents whose ability to walk independently worsened | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | V16→V18 specification/risk-adjustment segment; V19 recalibration effective 2027-01-01. | Approved by grouped owner decision (2026-12-13) |
| MDS 452 | Percentage of long stay residents who received an antianxiety or hypnotic medication | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | Long-stay antianxiety/hypnotic medication; no material lifecycle break identified in reviewed crosswalk. | Approved by grouped owner decision (2026-12-13) |
| MDS 454 | Percentage of long stay residents assessed and appropriately given the seasonal influenza vaccine | Long Stay | Lower score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | Annual seasonal long-stay influenza measure. Keep annual; one repeated annual reporting-period check is not a trend history. | Approved by grouped owner decision (2026-12-13) |
| MDS 472 | Percentage of short stay residents who were assessed and appropriately given the seasonal influenza vaccine | Short Stay | Lower score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Suppressed | Annual seasonal short-stay influenza measure; scheduled NHQI removal effective 2027-01-01; keep historical-only. | Approved by grouped owner decision (2026-12-13) |
| MDS 479 | Percentage of long stay residents with pressure ulcers | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | V16→V18 specification/risk-adjustment segment; V19 recalibration effective 2027-01-01. | Approved by grouped owner decision (2026-12-13) |
| MDS 480 | Percentage of long stay residents with new or worsened bowel or bladder incontinence | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | V16→V18 specification/risk-adjustment segment; V19 recalibration effective 2027-01-01. | Approved by grouped owner decision (2026-12-13) |
| MDS 481 | Percentage of long stay residents who received an antipsychotic medication | Long Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Suppressed | Legacy MDS-only to hybrid series boundary effective 2026-01-01; do not backcast or stitch the series. | Approved by grouped owner decision (2026-12-13) |
| CLAIMS 521 | Percentage of short stay residents who were rehospitalized after a nursing home admission | Short Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | Claims family; reporting windows overlap and are not independent periods. Retain June 2025 claims specification lineage. | Approved by grouped owner decision (2026-12-13) |
| CLAIMS 522 | Percentage of short stay residents who had an outpatient emergency department visit | Short Stay | Higher score = adverse *(approved 2026-12-13)* | percentage / percentage_points | Descriptive only | Claims family; reporting windows overlap and are not independent periods. Retain June 2025 ED-measure specification lineage. | Approved by grouped owner decision (2026-12-13) |
| CLAIMS 551 | Number of hospitalizations per 1000 long-stay resident days | Long Stay | Higher score = adverse *(approved 2026-12-13)* | rate_per_1000_long_stay_resident_days / events_per_1000_long_stay_resident_days | Descriptive only | Claims rate per 1,000 long-stay resident days; overlapping windows are not independent. Published risk-standardized rate is not a raw count/exposure pair. | Approved by grouped owner decision (2026-12-13) |
| CLAIMS 552 | Number of outpatient emergency department visits per 1000 long-stay resident days | Long Stay | Higher score = adverse *(approved 2026-12-13)* | rate_per_1000_long_stay_resident_days / events_per_1000_long_stay_resident_days | Descriptive only | Claims rate per 1,000 long-stay resident days; overlapping windows are not independent. Published risk-standardized rate is not a raw count/exposure pair. | Approved by grouped owner decision (2026-12-13) |

## 3. Decisions requested from the owner

### A. Adverse direction

The source-score direction review is complete. The owner approved the exact grouped mapping below for all 21 listed measure codes on 2026-12-13; the canonical policy records every `direction_status` as `approved`. The source measure definitions support these interpretations, but CMS does not publish a universal direction field for this project-specific forecasting policy.

**Owner-approved interpretation groups (2026-12-13):**

- Higher score is adverse: MDS 401, 404, 406, 407, 408, 409, 410, 434, 451, 452, 479, 480, 481; claims 521, 522, 551, 552.
- Lower score is adverse: MDS 415, 430, 454, 472.

CMS states that Nursing Home quality measures describe facility-level averages and are not benchmarks, thresholds, guidelines, or standards of care. Therefore, CMS star cut-points and peer benchmarks must not be repurposed as the within-facility deterioration threshold. See the [CMS Provider Data Catalog quality-measures guidance](https://data.cms.gov/provider-data/topics/nursing-homes/quality-measures).

### B. Meaningful-change threshold

No numeric value is proposed in this review. The owner decision should first select an acceptable evidence method for each measure (or justified measure class), then approve a number only when that method is supported by the required source data.

A defensible method may use, in order of evidence availability:

1. A measure-specific, externally established clinically meaningful difference, only when valid for the exact CMS measure definition, population, and published score.
2. Source-published precision/uncertainty information, where available and interpretable for the facility-level score.
3. Empirical within-measure process variation, only after a sufficiently long, stable, comparable history exists and all specification/risk-adjustment boundaries are segmented.

These are candidate evidence methods for later review, not methods selected or endorsed by this document. The currently accepted three-vintage sample does not establish such a threshold. Do not use a universal percentage-point value, round-number convenience, CMS star threshold, or cross-sectional peer difference as a substitute.

**Units are fixed by the measure contract, not a numeric threshold:**

- Percentage measures: percentage points (percentage_points).
- Claims measures 551 and 552: events per 1,000 long-stay resident days (events_per_1000_long_stay_resident_days).

### C. Minimum independent reporting periods

No minimum count is proposed here. The decision must be tied to the intended forecast horizon, measure frequency, stability of the current specification segment, and number of valid chronological evaluation origins—not a universal sample-count heuristic.

Count only distinct, non-overlapping, comparable source reporting periods for the same source family, measure code, resident population, and specification/risk-adjustment segment. Specifically:

- A publication vintage is provenance, not an independent reporting period.
- Q1–Q4 component fields within one MDS four-quarter Measure Period are not four independent observations.
- Overlapping MDS rolling four-quarter windows must not be treated as independent.
- Annual influenza measures 454 and 472 remain annual.
- Claims reporting date ranges remain exact source intervals; overlapping ranges are dependent windows, not regular quarterly observations.
- A new or changed specification starts a separate series segment; pre-boundary history cannot be used to inflate post-boundary sample size.

The accepted TASK-0007 sample found only one exact repeated annual MDS period for codes 454 and 472 between two archive vintages and no exact repeated claims reporting key. This is not sufficient to establish a multi-period forecast history.

### D. Lifecycle and specification suppression

Maintain the existing conservative dispositions unless new, version-specific evidence justifies a separately approved change:

- **409 and 472:** NHQI removal effective 2027-01-01. Preserve historical descriptions; do not forecast a future NHQI target after retirement.
- **410:** legacy assessment-only Falls with Major Injury changes to a hybrid specification effective 2027-01-01. Do not carry the legacy series forward or bridge it into the hybrid series.
- **481:** legacy MDS-only antipsychotic series transitions to a hybrid MDS/claims measure effective 2026-01-01. Do not backcast the hybrid definition or join it to the legacy series.
- **401, 451, 479, 480:** preserve version/specification segments. Do not treat version changes as homogeneous continuity.
- **406 evidence reconciliation completed 2026-12-13:** the CMS MDS V19.0 Risk Adjustment Appendix lists LS Catheter Update ID 5 under specification 19.0, effective 2027-01-01, using assessment data 2024Q4–2025Q3. The preceding Update ID 4 is the V18 model; the catheter coefficients change between the two IDs. N026.03 remains the measure reference, so this is a risk-adjustment recalibration rather than a measure-definition transition. The canonical policy now records the existing scheduled-risk-adjustment event markers. The specification-boundary registry remains unchanged because it records definition/specification transitions, not risk-adjustment schedule events.

CMS announced MDS V19.0 on 2026-12-01 with an effective date of 2027-01-01. The effective date—not announcement date—controls segmentation. See the [CMS Quality Measures page](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures) and [NHQI announcements](https://www.cms.gov/medicare/quality/nursing-home-improvement/announcements).

## 4. Recommended review sequence

1. **Complete:** the owner approved the exact adverse-direction mapping for all 21 measures on 2026-12-13.
2. Resolve the PDC 406 V19 risk-adjustment mapping against CMS source documentation and synchronize the policy, boundary registry, tests, and evidence as needed.
3. Keep numeric thresholds and minimum independent-period counts unresolved until their evidence method and validation design are demonstrably supportable.
4. Retain 409, 410, 472, and 481 suppression/series separation unless authoritative lifecycle evidence changes.
5. The direction decision is complete, but thresholds and minimum independent-period requirements remain unresolved. A measure-specific chronological validation plan and separate TASK-0021 authorization are still required before any forecast work.

## 4A. Independent reviewer synthesis (2026-12-13)

This subsection preserves the technical reviewer's recommendation; the subsequent owner decision is recorded in Section 5 and the linked acceptance evidence.

### Direction mapping

The owner-approved direction mapping is consistent with the current CMS Provider Data Catalog descriptions reviewed for this handoff:

- **Higher score is adverse (approved):** MDS 401, 404, 406, 407, 408, 409, 410, 434, 451, 452, 479, 480, 481; claims 521, 522, 551, 552.
- **Lower score is adverse (approved):** MDS 415, 430, 454, 472.

CMS provides measure-specific interpretive text. The technical review supports the source-score direction interpretation. The owner has separately approved only the enumerated directions; this is not a quality rating, clinical standard, or forecast authorization. See the [CMS Nursing Home Quality Measures PDC guidance](https://data.cms.gov/provider-data/topics/nursing-homes/quality-measures).

**Owner decision (2026-12-13):** approved the exact enumerated mapping above without code revisions. All 21 canonical `direction_status` values are now `approved`; see the linked owner acceptance evidence.

### Threshold method and values

**Recommendation:** approve no numeric threshold in this review. Do not use Five-Star cut points, cross-sectional peer differences, or a convenient common percentage-point value as a within-facility deterioration threshold. CMS states that Nursing Home quality measures are facility-level descriptive measures, not benchmarks, guidelines, thresholds, or standards of care. No measure-specific clinically meaningful difference or reliable facility-level precision bound was established by the bounded source history.

Candidate methods remain a discussion aid, not a selected method: (1) a validated external clinically meaningful difference that exactly matches the measure; (2) interpretable CMS-published precision/uncertainty; (3) empirical within-measure variation after sufficient stable, comparable observations exist. No numeric values are recommended. Keep all 21 threshold values null and owner_review_required.

### Minimum independent history and evaluation

**Recommendation:** approve no universal period count. The required count must be designed from the forecast horizon, reporting frequency, measure segment, intended training window, and chronological holdout origins needed to evaluate performance. Count only distinct comparable measure periods for the same family/code/resident population and same definition/risk-adjustment era. Do not count publication vintages, overlapping rolling windows, component score cells from one reporting period, or overlapping claims ranges as independent periods.

The bounded TASK-0007 archive comparison found one exact repeated annual MDS reporting period for codes 454 and 472 (unchanged across compared fields) and no exact repeated claims reporting periods. TASK-0014 contains descriptive MDS quarter points, rolling four-quarter averages, annual observations, and overlapping claims ranges. The audit totals span different grains and are not a per-measure independent sample size. Five MDS series have documented definition/lifecycle segmentation; four also have scheduled V19 risk-adjustment updates effective 2027-01-01. No current measure has documented sufficient history and chronological validation evidence to clear the forecast gates.

**Recommendation:** leave all 21 minimum independent-period values null and owner_review_required; leave all chronological validation not_started. Do not authorize TASK-0021 fitting.

### Lifecycle and current CMS changes

CMS announced MDS V19.0 on 2026-12-01, effective 2027-01-01. The manual includes hybrid respecifications for Falls with Major Injury and Long-Stay Antipsychotic, removes 14 measures from NHQI, and updates risk-adjustment coefficients where applicable. CMS identifies two currently public main measure codes being removed (physical restraints and short-stay seasonal influenza) and clarifies that the main pneumococcal measures and long-stay seasonal influenza measure remain; do not suppress retained main vaccine measures because component measures are removed. Existing project dispositions remain:

- **409 and 472:** suppressed for NHQI removal effective 2027-01-01.
- **410:** suppressed across the legacy-to-hybrid Falls with Major Injury transition effective 2027-01-01.
- **481:** suppressed across the legacy-to-hybrid Long-Stay Antipsychotic transition effective 2026-01-01.
- **406, 451, 479, 480:** retain pre/post V19 risk-adjustment segments; do not relabel coefficient recalibration as a measure-definition change.

See the [CMS V19.0 announcement](https://www.cms.gov/medicare/quality/nursing-home-improvement/announcements) and [CMS Quality Measures manual page](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures). Preserve exact source period, grain, and lineage; collection intervals are not interchangeable with reporting periods.

### Handoff disposition

The technical reviewer found the direction mapping supportable. The owner has now approved that mapping, but no evidence supports a numeric threshold, universal minimum independent-period count, or forecast eligibility. The canonical policy records 21 approved directions, 17 descriptive_only, four suppressed, and zero eligible. TASK-0021 remains unauthorized.
## 5. Owner decision record and remaining gates

| Decision | Owner disposition | Date / evidence |
|---|---|---|
| Source-score adverse direction mapping | **Approved** — exact grouped mapping accepted without revisions | 2026-12-13 · [owner acceptance evidence](../evidence/2026-12-13-task-0020-owner-direction-approval.md) |
| PDC 406 V19 risk-adjustment discrepancy | Evidence verified and reconciled 2026-12-13; the source-score direction was separately owner-approved. The reconciliation itself does not approve thresholds, history requirements, or forecast eligibility | CMS V19 Risk Adjustment Appendix; archive SHA-256 recorded in TASK-0020 evidence |
| Meaningful-change threshold method(s) | Pending — no threshold values approved | |
| Numeric meaningful-change thresholds | Pending — all 21 remain null | |
| Minimum independent-period requirements | Pending — all 21 remain null | |
| Lifecycle and specification suppression | Pending — four remain suppressed | |
| Forecast eligibility | Not approved — zero eligible | |
| TASK-0021 baseline forecast authorization | Not authorized by this review | |

## 6. Evidence and governance

- [TASK-0007 accepted comparability assessment](../../CMS_MEASURE_COMPARABILITY.md).
- [TASK-0007 owner acceptance evidence](../evidence/2026-12-13-task-0007-owner-acceptance.md).
- [TASK-0020 canonical policy](../../../config/measure_deterioration_policy.json).
- [TASK-0020 technical evidence](../evidence/2026-12-12-task-0020-measure-eligibility.md).
- [CMS quality measure definitions](https://data.cms.gov/provider-data/topics/nursing-homes/quality-measures).
- [CMS MDS Quality Measures and User Manuals](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures).

This document records the owner's source-score direction decision only. It does not alter source data or accepted DuckDB artifacts, or approve thresholds, history requirements, forecast eligibility, TASK-0021, data acquisition, external transmission, merge, promotion, deployment, or release.