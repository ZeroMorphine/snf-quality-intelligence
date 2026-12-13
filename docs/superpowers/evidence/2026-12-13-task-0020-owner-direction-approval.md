# TASK-0020 — Owner Approval of Source-Score Direction Mapping

**Decision status:** Approved  
**Decision date:** 2026-12-13 (America/Chicago)  
**Decision authority:** Repository owner  
**Repository:** ZeroMorphine/snf-quality-intelligence  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN 525554)  
**Canonical branch:** `phase-0/task-0020-measure-eligibility`  
**Canonical policy:** `config/measure_deterioration_policy.json`  
**Review matrix:** [TASK-0020 owner policy review matrix](../reviews/2026-12-13-task-0020-owner-policy-review-matrix.md)

## Owner decision

The repository owner explicitly approved the exact source-score adverse-direction mapping presented for decision in the TASK-0020 handoff, without revisions to any measure code.

- **Higher score is adverse:** MDS 401, 404, 406, 407, 408, 409, 410, 434, 451, 452, 479, 480, 481; claims 521, 522, 551, 552.
- **Lower score is adverse:** MDS 415, 430, 454, 472.

The approval applies to the direction interpretation of the source-reported measure score, not the CMS Five-Star rating. It covers all 21 enumerated policy records, including the direction label for measures that remain suppressed. For percentage measures, direction refers to the published percentage; for claims 551 and 552, it refers to the published rate per 1,000 long-stay resident days.

This approval is recorded from the owner's explicit response, “approved,” to the exact mapping enumerated in the preceding TASK-0020 handoff conversation on 2026-12-13. The policy JSON records every measure's `direction_status` as `approved` and links this evidence at `owner_decision_record.direction_mapping.evidence_path`.

## Decisions not included

This is a direction-only policy approval. It does **not** approve:

- Any numeric meaningful-change threshold or threshold-selection method. All 21 threshold values remain `null` and statuses remain `owner_review_required`.
- Any minimum independent reporting-period count or universal history heuristic. All 21 minimums remain `null` and statuses remain `owner_review_required`.
- Chronological validation. All 21 validation states remain `not_started`.
- A change to any lifecycle/specification disposition. Measures 409, 410, 472, and 481 remain `suppressed`; the other 17 remain `descriptive_only`.
- Forecast eligibility, model fitting, TASK-0021 commencement, data acquisition, external data transmission, operational use, pull-request merge, promotion to `main`, deployment, or release.

## Continuing eligibility requirements

A measure remains ineligible until the complete fail-closed gates in the canonical policy are satisfied: approved direction (now complete), an approved evidence-supported numeric meaningful-change threshold, an owner-approved minimum of distinct independent comparable reporting periods, sufficient actual history after applicable definition/lifecycle/risk-adjustment boundaries, and completed measure-specific chronological validation. Suppressed measures remain excluded until their lifecycle/series boundary is separately resolved and approved.

## Verification expectations

The policy and regression tests must demonstrate that all 21 directions are approved exactly as enumerated, unresolved threshold/history/validation reason codes remain, all 17/4 descriptive/suppressed dispositions are preserved, and no measure becomes forecast-eligible as a side effect of direction approval.
