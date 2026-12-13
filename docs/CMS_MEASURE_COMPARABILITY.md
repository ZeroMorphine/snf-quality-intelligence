# TASK-0007 — CMS Measure-Level Comparability Assessment

**Status:** TASK-0007 evidence assessment complete within the bounded three-vintage scope; owner review remains required before predictive development. The comparator and synthetic tests are implemented, and the three-vintage comparison and measure-level specification review were completed on 2026-12-11. This assessment does not establish forecast eligibility or authorize ingestion.

**Research date:** December 9, 2026  
**Target facility:** Bethel Home — Miravida Living, CCN \`525554\`

## Purpose and boundary

Assess whether individual CMS measures can be compared longitudinally. This task does not define deterioration direction, thresholds, forecast eligibility, or models. Those decisions belong to TASK-0020 and require owner review.

MDS Quality Measures and Medicare Claims Quality Measures remain separate families. Keep publication vintage, measure period, resident type, collection interval, processing date, score, and footnote distinct.

## Three-vintage evidence already verified

The owner streamed Bethel target-facility rows from the June 24, August 26, and October 28, 2026 archive ZIPs. Each contained 17 MDS rows and four claims rows, with the same 17 MDS codes (401, 404, 406, 407, 408, 409, 410, 415, 430, 434, 451, 452, 454, 472, 479, 480, 481) and four claims codes (521, 522, 551, 552).

| Archive vintage | MDS reporting period(s) | Claims reporting period |
|---|---|---|
| 2026-06-24 | \`2024Q3-2025Q2\`; \`2025Q1-2025Q4\` | \`20241001-20250930\` |
| 2026-08-26 | \`2024Q3-2025Q2\`; \`2025Q2-2026Q1\` | \`20250101-20251231\` |
| 2026-10-28 | \`2025Q3-2026Q2\` | \`20250401-20260331\` |

The only exact MDS reporting-period overlap demonstrated in these samples is 2024Q3-2025Q2, shared by June and August. The executed comparator found two shared unique MDS keys in this period: codes 454 and 472. Both were unchanged across the compared score, footnote, description, and Five-Star inclusion fields. Their Processing Date changed from 2026-06-01 to 2026-08-01. The other 15 MDS keys in each of those vintages had different reporting periods. No exact MDS keys were shared in comparisons involving October. Claims periods advance across all three samples, with no exact repeated claims key. These are publication vintages, not three independent time-series observations.

Archive hashes and file inventory are in [CMS_HISTORICAL_ARCHIVE_INVENTORY.md](CMS_HISTORICAL_ARCHIVE_INVENTORY.md).

## Reproducible comparator

The standard-library module \`snf_quality_intelligence.archive_comparability\`:

- streams MDS and claims CSV members from each ZIP;
- filters target-facility rows using the exact CSV CCN column and six-character string;
- matches on \`Measure Code + Resident type + Measure Period\` within the target facility;
- reports duplicate keys and excludes ambiguous keys from pairwise comparisons;
- compares MDS quarterly scores, four-quarter average, footnotes, description, and Five-Star inclusion;
- compares claims adjusted, observed, expected scores, score footnote, description, and Five-Star inclusion;
- reports Processing Date changes separately from measure-score/footnote revisions;
- reports score missingness and footnote states per measure, resident type, and reporting period;
- calculates SHA-256 for each local ZIP;
- distinguishes an omitted dataset in a change-only ZIP from an available dataset with zero target rows.

Score and footnote values remain source strings. Blank scores are not converted to zero. MDS and claims results are not combined, and score direction is not interpreted.

## Executed comparison results (2026-12-11)

All three archive ZIPs passed ZIP integrity checks and SHA-256 verification.
The comparator completed for target CCN `525554`.

| Archive vintage | SHA-256 | MDS rows | MDS duplicate keys | Claims rows | Claims duplicate keys | Interval source rows | Matched interval rows |
|---|---|---:|---:|---:|---:|---:|---:|
| 2026-06-24 | `6f937b9daf74815b02e234d3e9043b09f975e9cfc633e3bbd3811af41c46b0ef` | 17 | 0 | 4 | 0 | 47 | 21 |
| 2026-08-26 | `cd828b01bb1958701a9c244d1473cb6ae9f55c825017ae01a67462c50f3b4935` | 17 | 0 | 4 | 0 | 47 | 21 |
| 2026-10-28 | `b456ceebba420790142cd833988bbf93e17b7610791a2ba3af6217b6d2b6df28` | 17 | 0 | 4 | 0 | 47 | 21 |

### MDS pairwise findings

- June to August: two shared exact keys, codes `454` and `472`, both for period `2024Q3-2025Q2`.
- Both records were unchanged across score, footnote, description, and Five-Star inclusion fields.
- Processing Date changed from `2026-06-01` to `2026-08-01` for both records.
- There were 15 before-only and 15 after-only records because their reporting periods differed.
- June to October and August to October had zero shared exact MDS keys.

### Claims pairwise findings

No exact reporting keys were shared between any archive pair. The claims reporting windows were:

- `20241001-20250930`
- `20250101-20251231`
- `20250401-20260331`

The windows overlap in calendar time but are not exact reporting-period repeats. This sample does not establish same-period claims revisions.

### Missing scores and footnotes

In each archive:

- MDS quarterly score fields each had two missing values.
- MDS Four Quarter Average Score had zero missing values.
- MDS codes `454` and `472` carried quarterly footnote `28`.
- Claims Adjusted Score, Observed Score, and Expected Score had zero missing values.
- No nonblank claims score footnotes were observed.

Missing values remain missing; they are not interpreted as zero.

### Data Collection Intervals

Each archive contained 47 source interval rows and 21 matched interval rows. All 21 observed target measure codes (17 MDS and four claims) were matched; no target codes were unmatched.

This is code-level metadata matching. It does not establish that every collection date range is equivalent to its corresponding published measure period.

### Evidence retention

The original ZIP archives are retained outside Git under `/workspaces/snf-quality-intelligence-data/cms-archives/`. The owner re-ran the interval review from those retained archives after the Codespace restart. The comparator's aggregate findings and archive hashes are recorded above; the detailed comparison JSON is stored outside Git at `/workspaces/snf-quality-intelligence-data/cms-archive-comparison.json`. Raw archives and generated JSON are intentionally excluded from the repository. The report records aggregate results rather than duplicating raw source rows.

### Data Collection Interval date-range review

The interval file contains 47 source rows in each archive; 21 rows match the 21 target measure codes. The matched collection windows are:

| Archive vintage | Long-stay MDS (13 codes) | Short-stay MDS (430, 434) | Annual flu MDS (454, 472) | Claims (521, 522, 551, 552) |
|---|---|---|---|---|
| 2026-06-24 | 2025-01-01–2025-12-31 | 2024-10-01–2025-12-31 | 2024-07-01–2025-06-30 | 2024-10-01–2025-09-30 |
| 2026-08-26 | 2025-04-01–2026-03-31 | 2025-01-01–2026-03-31 | 2024-07-01–2025-06-30 | 2025-01-01–2025-12-31 |
| 2026-10-28 | 2025-07-01–2026-06-30 | 2025-04-01–2026-06-30 | 2025-07-01–2026-06-30 | 2025-04-01–2026-03-31 |

The Measure Date Range field was blank in the displayed matched rows. These are CMS data-collection intervals, not substitutes for the published MDS Measure Period or claims reporting period. The short-stay MDS windows are longer than one year; annual flu windows are season-based. The long-stay MDS and claims windows advance by quarter across these vintages. No inference about quarterly score coverage should be made from collection intervals alone.

### Data Collection Intervals

The CMS [Nursing Home Data Collection Intervals](https://data.cms.gov/provider-data/dataset/qmdc-9999) table is not facility-level. The comparator reads it without a CCN filter and matches by \`Measure Code\` to codes present in the target facility's MDS or claims rows. It preserves these CMS fields:

- \`Measure Code\`
- \`Measure Description\`
- \`Data Collection Period From Date\`
- \`Data Collection Period Through Date\`
- \`Measure Date Range\`
- \`Processing Date\`

Multiple interval rows per code are retained. Unmatched target codes are reported; an absent interval CSV is reported as absent, not as zero rows. CMS notes that some short-stay measure collection periods differ from MDS measure periods because of look-back periods. Keep collection period, measure date range, published Measure Period, processing date, and archive vintage separate.

### Run in the owner's Codespace

Store ZIPs outside Git in `/workspaces/snf-quality-intelligence-data/cms-archives/`. This is separate from the repository and avoids using `/tmp` for artifacts that should survive ordinary Codespace restarts. Do not commit raw CMS ZIPs. Run from the repository root:

\`\`\`bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.archive_comparability \\
  --archive 2026-06-24=/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-06-24.zip \\
  --archive 2026-08-26=/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-08-26.zip \\
  --archive 2026-10-28=/workspaces/snf-quality-intelligence-data/cms-archives/nursing-homes_2026-10-28.zip \\
  --ccn 525554 > /workspaces/snf-quality-intelligence-data/cms-archive-comparison.json
\`\`\`

Review:
1. Each archive's MDS/claims row counts, code sets, duplicate keys, per-period missingness, footnote distributions, and ZIP hashes.
2. The June–August MDS comparison for shared \`2024Q3-2025Q2\` records and any changed score, footnote, description, or Five-Star fields.
3. Processing Date changes separately.
4. Data Collection Intervals matched/unmatched code lists, collection periods, measure date ranges, and multiple rows per code.
5. Other vintage pairs only for exact same reporting keys; different periods are not revisions.

The report contains aggregate facility-level results and relevant measure rows, not the source CSVs. Review before committing any generated report.

## Specification chronology

CMS's [Quality Measures page](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures) lists these MDS specification changes:

| Effective date | CMS publication/change | Comparability impact |
|---|---|---|
| 2025-01-01 | MDS QM User's Manual v17.0 | Review measure-level change notes before using as a baseline. |
| 2026-01-01 | MDS QM User's Manual v18.0; Long-Stay Antipsychotic respecification and function-measure risk-adjustment change | Same code does not guarantee identical calculation across this boundary. |
| 2026-03-30 | v18.0 Long-Stay Antipsychotic errata published | Apply errata and updated supplemental code files where relevant. |
| 2026-12-01 | MDS QM User's Manual v19.0 published, effective 2027-01-01 | Includes newly respecified hybrid Falls with Major Injury and Long-Stay Antipsychotic chapters and removes 14 measures from the NHQI program. Map the PDC codes to the manual and removal list; do not infer affected codes from code presence alone. |
| 2025-06 | Claims-based Quality Measure Technical Specifications update | Claims technical lineage is separate; MDS v19.0 does not define the claims family. |

CMS's consolidated Nursing Home Data Dictionary also records historical table and measure changes: the old combined quality table split into MDS and claims, MDS quarterly fields were introduced, claims code 551 was added, claims code 552 and MDS code changes followed, and MDS pain measure codes were later retired. Code-string continuity alone is not enough to establish semantic continuity.

**Code-to-manual mapping is documented below.** The crosswalk uses the MDS V16–V19 manuals and claims technical-specification updates reviewed for this assessment. Where a source-to-code mapping or temporal comparison is not sufficiently evidenced, the disposition explicitly remains provisional or insufficient; code presence alone is not treated as proof of definition continuity.


## Measure-level specification and comparability disposition

The crosswalk below separates definition continuity from observed temporal evidence. A stable CMS ID or PDC code does not by itself prove that two published values are directly comparable. “Insufficient temporal evidence” means the sampled archives do not supply repeated exact reporting keys adequate for a longitudinal trend; it does not mean the measure is unusable descriptively.

### MDS measures

| PDC code | CMS specification mapping | Lifecycle / material boundary | Descriptive disposition from this sample |
|---:|---|---|---|
| 401 | N028.04 (V18; prior N028.03 V16) | Versioned specification lineage; retain manual/version metadata. | Definition lineage documented; insufficient repeated exact periods to validate a trend. |
| 404 | N029.03 (V16/V18) | Reviewed numerator and exclusions are materially consistent across the manuals examined. | Conditionally comparable by specification; insufficient repeated exact periods in this sample. |
| 406 | N026.03 | No material measure-definition/code transition identified. V19 risk-adjustment Update ID 5 supersedes V18 Update ID 4 effective 2027-01-01. | Definition continuity provisionally supported; retain separate pre/post recalibration segments; insufficient repeated exact periods. |
| 407 | N024.02 | No material code transition identified in the reviewed V16–V19 materials. | Definition continuity provisionally supported; insufficient repeated exact periods. |
| 408 | N030.03 | No material code transition identified in the reviewed V16–V19 materials. | Definition continuity provisionally supported; insufficient repeated exact periods. |
| 409 | N027.02 | Removed from NHQI effective 2027-01-01. | Historical-only; do not extend as a current NHQI measure after removal. |
| 410 | N013.02 (legacy assessment-only) → N048.01 (hybrid) | Hybrid falls measure effective 2027-01-01; claims/encounter evidence joins MDS, and numerator logic expands. Public reporting begins October 2027. | Break in series; do not stitch the legacy and hybrid measures. |
| 415 | N020.02 | Long-stay pneumococcal main measure remains in NHQI. N021.02 is a distinct component measure and is not this PDC code. | Definition continuity provisionally supported; insufficient repeated exact periods. |
| 430 | N007.02 | Short-stay pneumococcal assessed/appropriately-given main measure remains in NHQI. N008.02 is the distinct “received” component measure and is removed; do not conflate them. | Definition continuity provisionally supported; insufficient repeated exact periods. |
| 434 | N011.03 | No material lifecycle break identified in the reviewed V16–V19 materials. | Definition continuity provisionally supported; insufficient repeated exact periods. |
| 451 | N035.04 (V16) → N035.06 (V18) | V16 re-specification followed Section G removal; V18 documents the MDS v1.20.1 sex-item risk-adjustment transition. V19 Function risk-adjustment coefficients are recalibrated effective 2027-01-01. | Specification / risk-adjustment boundaries must be retained; do not treat the entire series as homogeneous. |
| 452 | N036.03 | No material code transition identified in the reviewed V16–V19 materials. | Definition continuity provisionally supported; insufficient repeated exact periods. |
| 454 | N016.03 | Annual long-stay flu measure remains in NHQI; it is not the distinct N017.03 component measure removed in V19. | Annual-only. One exact annual period repeated June→August was unchanged across compared fields; this is one revision check, not a sufficient trend history. |
| 472 | N003.03 | Annual short-stay flu measure; removed from NHQI effective 2027-01-01. | Annual-only and historical-only after removal. One exact annual period repeated June→August was unchanged across compared fields. |
| 479 | N045.01 (V16) → N045.02 (V18) | Pressure-ulcer specification version changed; V19 risk-adjustment update is effective 2027-01-01. | Preserve specification and risk-adjustment boundaries; insufficient repeated exact periods. |
| 480 | N046.01 (V16) → N046.02 (V18) | Bowel/bladder specification version changed; V19 risk-adjustment update is effective 2027-01-01. | Preserve specification and risk-adjustment boundaries; insufficient repeated exact periods. |
| 481 | N031.04 (legacy MDS-only) → N047.01 (hybrid) | Hybrid antipsychotic measure effective 2026-01-01; incorporates Medicare/Medicaid claims and encounter data in addition to MDS. V19 carries the hybrid specification forward. | Break in series at 2026-01-01; do not backcast the hybrid definition onto the legacy series. |

**Important vaccine-code distinction:** CMS V19 removes component measures, not the main “assessed and appropriately given” measures. PDC 430 maps to N007.02 and remains; N008.02 is a different component measure. PDC 415 maps to N020.02 and remains; N021.02 is a different component measure. PDC 454 maps to N016.03 and remains; N017.03 is a different component measure. PDC 472 maps to N003.03 and is removed. CMS describes the removals and retained main vaccination measures in its [V19 announcement](https://www.cms.gov/medicare/quality/nursing-home-improvement/announcements). The V16 manual identifies N007.02 as the short-stay assessed-and-appropriately-given measure ([CMS V17 manual, Table 2-6](https://www.cms.gov/files/document/mds-3-0-qm-users-manual-v17-0.pdf)).

### Claims measures

| PDC code | Measure family | Specification evidence reviewed | Descriptive disposition from this sample |
|---:|---|---|---|
| 521 | Short-stay rehospitalization | Claims technical specifications: 2024 update vs June 2025 update; logistic model. Reference year and coefficient tables changed. | Insufficient temporal evidence: no exact repeated reporting period in the three archives. Preserve technical-specification and risk-adjustment versions. |
| 522 | Short-stay emergency department use | Same claims-specification vintages; logistic model. Section GG transition is relevant to the ED measure specification review. | Insufficient temporal evidence: no exact repeated reporting period. Preserve specification and coefficient boundaries. |
| 551 | Long-stay hospitalization | Same claims-specification vintages; negative-binomial model. Reference year and coefficient tables changed. | Insufficient temporal evidence: no exact repeated reporting period. Preserve technical-specification and risk-adjustment versions. |
| 552 | Long-stay emergency department use | Same claims-specification vintages; negative-binomial model. Section GG transition is relevant to the ED measure specification review. | Insufficient temporal evidence: no exact repeated reporting period. Preserve specification and coefficient boundaries. |

The claims appendix comparison found changes to coefficient/reference-year tables between the 2024 and June 2025 technical-specification updates. Section GG changes were identified for ED measures 522 and 552; do not generalize that finding to 521 or 551. Claims periods overlap in calendar time but are not exact repeats, so this archive sample cannot separate reporting-period movement from publication revision.

### Risk-adjustment update evidence

The V18→V19 risk-adjustment schedule updates four reviewed MDS models effective 2027-01-01: long-stay catheter (PDC 406), function (451), pressure ulcer (479), and bowel/bladder (480). For LS Catheter, the schedule records Update ID 4 under manual specification 18.0 for 2026 and Update ID 5 under specification 19.0 effective 2027-01-01, using assessment data 2024Q4–2025Q3. The LS Catheter coefficient sheet shows changed intercept and covariate coefficients between those update IDs. N026.03 remains the measure reference; this is a risk-adjustment recalibration boundary, not evidence of a changed measure definition. The same covariate labels are retained in the reviewed models, but intercepts and coefficients are recalibrated. This is a version boundary, not evidence that other measures use these models. The workbook's four model sheets do not establish risk adjustment for hybrid measures N047.01 or N048.01.

### Overall TASK-0007 disposition

- **Exact repeated-period revision evidence:** only MDS codes 454 and 472, one annual reporting period repeated June→August; compared fields were unchanged, while Processing Date advanced.
- **MDS descriptive series:** preserve code-specific specification versions, annual/quarterly frequency, lifecycle, and resident type. The three-vintage sample is not enough to demonstrate a multi-period forecast-ready history.
- **Claims descriptive series:** insufficient same-period revision evidence; do not interpolate rolling windows into quarterly observations.
- **Forecast eligibility:** not assessed and not approved. TASK-0020 owns direction, thresholds, minimum history, chronological validation, and per-measure eligibility.


## Preliminary evidence disposition

| Evidence dimension | Current conclusion |
|---|---|
| MDS same-period revision evidence | One annual period repeated for codes 454 and 472; compared fields unchanged. Not enough to establish a multi-period trend. |
| MDS definition continuity | Varies by code; see the measure-level crosswalk and retain all specification, risk-adjustment, frequency, and lifecycle boundaries. |
| Claims same-period revision evidence | Insufficient: no exact repeated reporting period across the three archive vintages. |
| Forecast eligibility | Not assessed or approved; requires TASK-0020 and owner review. |

This summary does not replace the per-measure crosswalk above. Do not treat rolling reporting windows or publication snapshots as independent observations.

## Completion criteria

- [x] Three-vintage comparator run, archive integrity/hash review, and aggregate findings documented.
- [x] Exact repeated MDS key comparison and Processing Date distinction documented.
- [x] Data Collection Interval date ranges reviewed and explicitly separated from published reporting periods.
- [x] All 21 observed PDC codes crosswalked to the reviewed MDS/claims specifications and material lifecycle/version boundaries.
- [x] Per-measure descriptive evidence disposition recorded, including insufficient-evidence and series-break states.

**TASK-0007 is complete for the bounded three-vintage feasibility assessment.** It does not approve any forecast, establish adequate history for modeling, authorize bulk ingestion, or approve the source registry. The owner must review the findings before predictive development. TASK-0008 remains gated on owner approval of the P0 source registry.

## Official references

- [CMS Nursing Home archive catalog](https://data.cms.gov/provider-data/archived-data/nursing-homes)
- [CMS consolidated Nursing Home Data Dictionary](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf)
- [CMS MDS Quality Measures and User's Manuals / v19.0 announcement](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures)
- [MDS Quality Measures dataset](https://data.cms.gov/provider-data/dataset/djen-97ju)
- [Medicare Claims Quality Measures dataset](https://data.cms.gov/provider-data/dataset/ijh5-nb2v)
- [Nursing Home Data Collection Intervals dataset](https://data.cms.gov/provider-data/dataset/qmdc-9999)
