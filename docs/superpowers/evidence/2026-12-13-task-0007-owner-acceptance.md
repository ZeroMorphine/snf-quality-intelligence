# TASK-0007 Owner Acceptance Evidence

**Decision date:** 2026-12-13 (America/Chicago)  
**Repository:** `ZeroMorphine/snf-quality-intelligence`  
**Branch:** `phase-0/task-0007-measure-comparability`  
**Target facility:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)  
**Decision authority:** Repository owner  
**Decision status:** **Accepted — bounded three-vintage feasibility/comparability assessment only**

## Owner decision

On 2026-12-13, the repository owner explicitly approved the following decision:

> Accept TASK-0007's findings as accurate and complete for the bounded three-vintage historical-comparability assessment only, with all TASK-0020 policy approvals and forecasting gates remaining open.

This acceptance closes the TASK-0007 owner-review checkpoint for the assessment scope documented in [CMS_MEASURE_COMPARABILITY.md](../../CMS_MEASURE_COMPARABILITY.md). It does not broaden the sample, resolve uncertainty beyond the sampled evidence, or waive any of the limitations stated in that report.

## Accepted evidence scope

The accepted assessment covers the three owner-held CMS Nursing Home archive vintages dated:

- 2026-06-24
- 2026-08-26
- 2026-10-28

The assessment documented the target facility's 17 MDS rows and four claims rows per vintage, duplicate-key checks, exact-period comparison, missingness and footnote states, collection-interval metadata, measure-to-specification mapping, lifecycle events, and per-measure descriptive comparability dispositions.

Key bounded findings accepted:

- The only exact repeated MDS reporting period demonstrated across these samples was `2024Q3-2025Q2`, shared between the June and August vintages.
- Only MDS codes 454 and 472 had exact shared keys for that period. Their compared score, footnote, description, and Five-Star inclusion fields were unchanged; Processing Date advanced.
- No exact MDS keys were shared in comparisons involving the October vintage.
- Claims date ranges advanced across the three vintages. Although their windows overlap in calendar time, no exact repeated claims reporting key was found.
- The assessment preserves annual-only measures as annual, overlapping rolling windows and claims periods as non-independent, and documented specification/lifecycle/risk-adjustment boundaries as separate series segments.
- Missing values remain missing and are not interpreted as zero.

The full per-measure crosswalk, archive hashes, methodology, detailed findings, and limitations remain in [CMS_MEASURE_COMPARABILITY.md](../../CMS_MEASURE_COMPARABILITY.md) and the linked archive inventory. This acceptance attests to the bounded assessment documented there; it does not assert that the three vintages constitute a complete archive history or sufficient forecast history.

## Explicit exclusions — no approval implied

The owner decision does **not**:

- Approve or revise any of the 21 proposed TASK-0020 adverse directions.
- Approve numeric meaningful-change thresholds or threshold methods.
- Approve minimum counts of distinct independent comparable reporting periods.
- Approve forecast eligibility for any measure.
- Approve chronological validation results or model performance.
- Authorize TASK-0021 baseline forecasting, candidate model fitting, or forecast generation.
- Authorize new CMS acquisition, bulk ingestion, changes to accepted source artifacts/databases, or external transmission.
- Authorize a pull-request merge, promotion to `main`, deployment, or release.

TASK-0020 remains **technical implementation complete; owner policy review pending**. Current policy remains 17 descriptive-only, four suppressed, zero forecast-eligible; all proposed directions, threshold states, minimum-history requirements, and chronological validation states remain as recorded in the canonical policy.

TASK-0021 remains blocked until the separate TASK-0020 owner policy decisions are made, sufficient independent comparable history is demonstrated after all relevant boundaries, and a measure-specific chronological evaluation design is approved.

TASK-0008's source-registry/P0 approval is also a separate gate and is not altered by this TASK-0007 decision.

## Governance record

This evidence file records the owner's explicit approval and the exact scope approved. The repository task checklist, implementation plan, README, contributor instructions, and assessment status were updated to reflect the same bounded acceptance. The associated changes are committed on the dedicated TASK-0007 feature branch; no merge to `main` is implied or performed.
