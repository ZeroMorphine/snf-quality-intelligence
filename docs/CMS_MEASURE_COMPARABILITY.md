# TASK-0007 — CMS Measure-Level Comparability Assessment

**Status:** in progress. The archive comparator and synthetic tests are implemented. Running the utility against the owner's three local CMS ZIPs and reviewing the output remain outstanding. Exact code-to-specification mapping also remains open.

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

The only exact reporting-period overlap demonstrated in these samples is MDS \`2024Q3-2025Q2\` in June and August. That supports a same-period revision check, but prior target-row summaries did not include score and footnote values. Claims periods advance across each sample; there is no exact repeated claims period. These are publication vintages, not three independent time-series observations.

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

The ZIPs are local to the Codespace and are intentionally not committed. Run from the repository root:

\`\`\`bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.archive_comparability \\
  --archive 2026-06-24=/tmp/cms-archives/nursing-homes_2026-06-24.zip \\
  --archive 2026-08-26=/tmp/cms-archives/nursing-homes_2026-08-26.zip \\
  --archive 2026-10-28=/tmp/cms-archives/nursing-homes_2026-10-28.zip \\
  --ccn 525554 > /tmp/cms-archive-comparison.json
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
1. The comparator is run on all three ZIPs and the JSON is reviewed.
2. The June–August same-period MDS comparison is recorded, including unchanged values and score/footnote differences.
3. Data Collection Intervals are reconciled against the observed MDS/claims measure codes and reporting windows.
4. Each observed PDC code is mapped to the applicable MDS manual or claims specifications and effective-date changes.
5. Descriptive comparability is classified per measure with evidence.

Forecast direction, thresholds, and eligibility remain outside TASK-0007. No bulk ingestion or predictive modeling is authorized by this assessment; source-registry and feasibility owner review remain gates.

## Official references

- [CMS Nursing Home archive catalog](https://data.cms.gov/provider-data/archived-data/nursing-homes)
- [CMS consolidated Nursing Home Data Dictionary](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf)
- [CMS MDS Quality Measures and User's Manuals / v19.0 announcement](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures)
- [MDS Quality Measures dataset](https://data.cms.gov/provider-data/dataset/djen-97ju)
- [Medicare Claims Quality Measures dataset](https://data.cms.gov/provider-data/dataset/ijh5-nb2v)
- [Nursing Home Data Collection Intervals dataset](https://data.cms.gov/provider-data/dataset/qmdc-9999)
