# TASK-0007 — CMS Measure-Level Comparability Assessment

**Status:** in progress. The comparator and synthetic tests are implemented, and the three-vintage comparator was executed and aggregate findings reviewed on 2026-12-11. Exact code-to-specification mapping and per-measure descriptive disposition remain open. The detailed JSON and ZIP files were not persisted after the Codespace restart.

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

### Evidence retention limitation

The detailed comparator JSON and ZIP files were held under `/tmp` and were unavailable after the Codespace restart. The aggregate findings above were transcribed from the reviewed terminal summary supplied by the owner. Exact numeric score values are not reproduced here. Re-run the comparator from retained source archives before undertaking any further score-level audit.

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

**Code-to-manual mapping remains open.** CMS's v19.0 announcement confirms the package and high-level changes, but does not identify how each of Bethel's observed PDC codes maps to the changes/removals. No observed code is assumed affected solely because the 2026 PDC row exists.

## Preliminary evidence disposition

| Family | Evidence | Preliminary disposition |
|---|---|---|
| MDS | Three archive vintages; overlapping four-quarter periods; one exact repeated reporting period; quarterly fields and interval metadata. | **Conditionally comparable** for exact repeated keys, pending actual score/footnote comparison and measure-specific spec review. Do not treat rolling periods or snapshots as independent quarters. |
| Claims | Three different rolling date-range periods; adjusted/observed/expected fields; no exact repeated period in the sample. | **Insufficient** for same-period revision assessment in this sample; do not interpolate annualized rolling windows into quarterly values. |
| Individual forecasts | No approved per-code specification crosswalk, deterioration direction/threshold, adequate distinct history, or chronological evaluation. | **Not assessed / not approved.** |

These are family-level preliminary dispositions, not approval for every individual measure. Per-measure classification may differ by code and resident type after the comparison output and technical specifications are reviewed.

## Completion criteria

Keep TASK-0007 open until:

1. [x] The comparator is run on all three ZIPs and aggregate findings are reviewed.
2. [x] The June-August same-period MDS comparison is recorded, including unchanged compared fields and Processing Date changes.
3. [ ] Data Collection Interval date ranges are reviewed against the published reporting periods. Code-level matching is complete; period alignment remains open.
4. [ ] Each observed PDC code is mapped to the applicable MDS manual or claims specifications and effective-date changes.
5. [ ] Descriptive comparability is classified per measure with evidence.

Forecast direction, thresholds, and eligibility remain outside TASK-0007. No bulk ingestion or predictive modeling is authorized by this assessment; source-registry and feasibility owner review remain gates.

## Official references

- [CMS Nursing Home archive catalog](https://data.cms.gov/provider-data/archived-data/nursing-homes)
- [CMS consolidated Nursing Home Data Dictionary](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf)
- [CMS MDS Quality Measures and User's Manuals / v19.0 announcement](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures)
- [MDS Quality Measures dataset](https://data.cms.gov/provider-data/dataset/djen-97ju)
- [Medicare Claims Quality Measures dataset](https://data.cms.gov/provider-data/dataset/ijh5-nb2v)
- [Nursing Home Data Collection Intervals dataset](https://data.cms.gov/provider-data/dataset/qmdc-9999)
