# TASK-0007 Owner Review and TASK-0020 Policy Gate Brief

**Prepared:** 2026-12-13 (America/Chicago)  
**Repository:** `ZeroMorphine/snf-quality-intelligence`  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)  
**Status:** TASK-0007's bounded three-vintage historical-feasibility assessment was owner-accepted on 2026-12-13. The owner subsequently approved TASK-0020's exact source-score direction mapping for all 21 measures on 2026-12-13. Numeric thresholds, minimum independent-period requirements, chronological validation, and TASK-0021 authorization remain gated. See the [direction approval evidence](../evidence/2026-12-13-task-0020-owner-direction-approval.md).

## Purpose and decision order

TASK-0007's bounded historical-feasibility review is complete and accepted within its three-vintage scope and limitations. The owner has separately approved the exact TASK-0020 source-score direction mapping for all 21 measures. The remaining TASK-0020 governance work is evidence-supported numeric thresholds and minimum independent-period requirements; chronological validation and TASK-0021 authorization are subsequent gates.

TASK-0007 and TASK-0020 are separate decisions:

1. **TASK-0007:** Is the historical-comparability assessment accurate and complete for the stated three-vintage sample?
2. **TASK-0020:** The adverse-direction mapping is approved. Are the evidence-supported meaningful-change thresholds and minimum independent-period rules supportable and approvable?
3. **TASK-0021:** Baseline forecasting may be designed only after the required owner decisions, enough comparable independent history, and a measure-specific chronological evaluation plan exist.

Accepting TASK-0007 did not itself approve TASK-0020 policy. The separate source-score direction approval is recorded in the owner decision evidence. Neither acceptance nor direction approval establishes forecast eligibility or authorizes TASK-0021.

## Gate 1 — TASK-0007 bounded comparability review

### Evidence reviewed

The completed comparator used three owner-held CMS Nursing Home archive ZIPs:

| Archive publication date | Bethel MDS rows | Bethel claims rows | Duplicate target keys |
|---|---:|---:|---:|
| 2026-06-24 | 17 | 4 | 0 |
| 2026-08-26 | 17 | 4 | 0 |
| 2026-10-28 | 17 | 4 | 0 |

The same 17 MDS codes and four claims codes were present in all three sampled archives. The samples passed ZIP integrity and SHA-256 verification. They are three observed publication vintages, not a complete census of every archive update or proof of continuous monthly coverage.

### What exact-period comparison established

- The only exact repeated MDS reporting period found across the sampled vintages was `2024Q3-2025Q2`, shared between June and August 2026.
- Only two exact MDS keys were shared for that period: PDC codes **454** and **472**. Score, footnote, description, and Five-Star inclusion fields were unchanged; Processing Date advanced from 2026-06-01 to 2026-08-01.
- No exact MDS keys were shared in comparisons involving the October 2026 archive. The other 15 MDS keys in the June/August comparison had different measure periods.
- Claims periods were `20241001-20250930`, `20250101-20251231`, and `20250401-20260331`. The date ranges overlap in calendar time, but none is an exact repeated reporting key. The sample therefore does not establish same-period claims revisions.

**Interpretation:** the repeated 454/472 records are one same-period publication-revision check, not a multi-period trend history. The claims windows cannot be treated as independent quarters. Repeated archive releases are publication versions, not additional reporting-period observations.

### Missingness, footnotes, and collection dates

- In each archive, MDS quarterly score fields contained two missing values; the four-quarter average field contained none.
- MDS codes 454 and 472 carry quarterly footnote 28. Their current quality-measure output is annual-only; do not manufacture quarterly scores from that footnote.
- Claims adjusted, observed, and expected score fields had no missing values in the sampled rows; no nonblank claims score footnotes were observed.
- Each archive had 47 Data Collection Interval source rows, of which 21 matched the 21 target measure codes. This is code-level metadata matching only. CMS collection intervals are not substitutes for the published MDS Measure Period or claims reporting period.
- Missing and blank values remain missing; they are not zero.

### Definition, lifecycle, and risk-adjustment boundaries

The per-measure crosswalk in [CMS_MEASURE_COMPARABILITY.md](../../CMS_MEASURE_COMPARABILITY.md) remains authoritative. The material examples are:

| PDC codes | Boundary or status | Required interpretation |
|---|---|---|
| 401, 451, 479, 480 | V16-to-V18 specification changes effective 2026-01-01 | Preserve specification-specific segments; do not assume an uninterrupted like-for-like series. |
| 481 | Legacy MDS-only N031.04 to hybrid N047.01 effective 2026-01-01 | Keep legacy and hybrid histories separate; the hybrid definition includes claims/encounter information. |
| 409, 472 | Scheduled removal from the Nursing Home Quality Initiative effective 2027-01-01 | Retain historical observations, but do not project the retired measure as a future current-program outcome. |
| 410 | Legacy falls measure N013.02 to hybrid N048.01 effective 2027-01-01 | Treat as a series break; do not carry the legacy history into the hybrid definition. |
| 406, 451, 479, 480 | V19 risk-adjustment recalibration effective 2027-01-01 | Preserve pre-/post-update model boundaries; coefficient recalibration is material even where covariate labels remain stable. |
| 454, 472 | Annual influenza measures | Keep annual periods annual. PDC 454 remains a current main measure; PDC 472 is scheduled for removal. |

For the vaccine measures, the crosswalk distinguishes the retained “assessed and appropriately given” measures from separate component measures removed by CMS. Do not infer lifecycle from a superficially similar code or label.

Claims measures 521/522/551/552 have a separate June 2025 technical-specification lineage. The reviewed update changed reference-year/coefficient tables; Section GG changes are relevant to ED measures 522 and 552, not a blanket change to all claims measures. Claims specification and risk-adjustment histories must not be replaced by MDS manual versions.

### What TASK-0007 supports—and does not support

**Supports:** retaining exact source periods, publication dates, score/footnote states, measure identities, family, resident type, specification versions, lifecycle events, risk-adjustment boundaries, and per-measure descriptive comparability dispositions.

**Does not support:** a forecast-eligibility conclusion, a facility deterioration label, a universal numeric threshold, a minimum history count, statistical significance, or a multi-period predictive trend for the 21-measure set. For most measures, the sampled vintages do not provide exact repeated-period pairs; definition continuity alone is not a substitute for observed independent history.

### Separate TASK-0014A analytical derivative

The later read-only TASK-0014A audit used the accepted external DuckDB derivative and reconciled 151 canonical observations across 90 MDS quarter points, 45 rolling four-quarter windows, four annual observations, and 12 claims reporting periods. It also retained 243 publication/source-occurrence versions. The 45 rolling windows and 12 claims periods overlap; the 243 source versions are lineage, not independent periods. This separate descriptive coverage audit does not change TASK-0007's three-vintage findings or make the 151 records 151 independent time-series samples. Its database hash was unchanged before/after audit and the later Measure Readiness page review.

## Owner decision requested for Gate 1

Please review the bounded scope and the findings above against [CMS_MEASURE_COMPARABILITY.md](../../CMS_MEASURE_COMPARABILITY.md) and [CMS_HISTORICAL_ARCHIVE_INVENTORY.md](../../CMS_HISTORICAL_ARCHIVE_INVENTORY.md).

**Owner decision recorded (2026-12-13): APPROVED.** The owner accepted TASK-0007's findings as accurate and complete for the bounded three-vintage historical-comparability assessment only, with the stated limitations intact. See [TASK-0007 owner-acceptance evidence](../evidence/2026-12-13-task-0007-owner-acceptance.md).

An acceptance would mean:
- the archive comparison and measure-level crosswalk are accepted as an accurate report of the evidence actually sampled;
- the documented limitations remain part of the conclusion;
- TASK-0007 does not approve forecasts, thresholds, or model eligibility;
- TASK-0020 remains a separate pending policy decision.

This closes the TASK-0007 owner-review checkpoint for the documented evidence scope. It does not approve or imply any TASK-0020 policy choices, forecast eligibility, model work, new data acquisition, or ingestion.

## Gate 2 — TASK-0020 per-measure policy review and subsequent owner decision

The canonical source is [config/measure_deterioration_policy.json](../../config/measure_deterioration_policy.json), not this summary.

Current technical state:

| Policy dimension | Current state |
|---|---|
| Measure policies | 21: 17 `descriptive_only`, 4 `suppressed` |
| Owner-approved adverse direction | 17 `higher_is_worse`; 4 `lower_is_worse` |
| Direction approval | All 21 approved by the owner on 2026-12-13; see [decision evidence](../evidence/2026-12-13-task-0020-owner-direction-approval.md) |
| Meaningful-change thresholds | 0 numeric thresholds approved; all remain unresolved |
| Minimum independent history | 0 requirements approved; all remain unresolved |
| Chronological validation | `not_started` for all |
| Forecast eligibility | 0 measures |

Owner-approved source-score direction mapping (2026-12-13):

- **Higher is worse:** MDS 401, 404, 406, 407, 408, 409, 410, 434, 451, 452, 479, 480, 481; claims 521, 522, 551, 552.
- **Lower is worse:** MDS vaccination measures 415, 430, 454, 472.

The mapping is an owner-approved source-score interpretation, including for lifecycle-suppressed measures. It is not a forecast approval or a statement about an individual resident.

The owner review should consider these items separately:

1. **Direction (complete):** the owner approved the exact grouped mapping enumerated above against the source measure definitions and resident populations. No code revisions were requested.
2. **Meaningful change:** determine an evidence-based, measure-specific method and threshold in the correct unit. Percentage measures use percentage points; claims 551 and 552 use events per 1,000 long-stay resident days. Do not insert arbitrary values solely to make a model eligible.
3. **Minimum history:** define a minimum number of *distinct, comparable reporting periods* tied to forecast horizon and intended use. Do not count archive vintages, overlapping rolling windows, or multiple quarter cells derived from one four-quarter period as independent periods.
4. **Chronological validation:** approve a walk-forward or expanding-window design with a measure-appropriate baseline and chronological holdouts before fitting or evaluating any candidate.
5. **Lifecycle suppression:** retain the explicit retirements and legacy-to-hybrid series breaks. A suppressed disposition is not overridden by a favorable history count.

The evidence currently does not justify filling the unresolved threshold values or minimum-history counts. A defensible owner decision may therefore leave measures descriptive-only or suppressed until the required data and evaluation evidence exist.

## TASK-0021 entry criteria

TASK-0021 must remain blocked until all applicable conditions are evidenced:

- TASK-0007 owner acceptance is recorded for the bounded historical-feasibility scope only.
- TASK-0020 direction, threshold method/values, and minimum independent-period requirements are approved per measure.
- The actual retained history contains enough independent, comparable reporting periods after applicable specification, lifecycle, and risk-adjustment boundaries.
- A leakage-resistant, measure-specific chronological evaluation plan and baseline are defined.
- The implementation has a testable fail-closed path for measures that do not satisfy those requirements.

No model training, forecast generation, policy changes, source acquisition, accepted-database writes, merge, or deployment are authorized by this review brief.
