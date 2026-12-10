# TASK-0006 — CMS Historical Archive and Publication-Vintage Inventory

**Research date:** 2026-12-09  
**Target facility:** Bethel Home — Miravida Living, CCN `525554`  
**Status:** CMS topic-level archive catalog and published measure-definition history inventoried. Individual ZIP contents/manifests and historical target-facility rows have not yet been inspected. This is a catalog-level feasibility finding, not a completed longitudinal data audit.

## Executive findings

1. CMS publishes a dedicated archive page for the **Nursing homes including rehab services** topic. The currently indexed archive listing spans **2019-01-17 through 2026-10-28** and contains dated update archives plus annual collections.
2. CMS describes the archive retention policy as the most recent seven years of topic data. The oldest currently indexed archive date is 2019-01-17; retain the exact date as an observed catalog value rather than inferring a guaranteed rolling cutoff.
3. Archive semantics changed on **2026-07-01**:
   - Earlier archive snapshots contain all datasets in the topic, whether or not a file changed. CMS says these snapshots were created monthly, even where datasets updated more frequently.
   - Newer archives contain only files changed in that update and include a manifest describing the included files.
4. CMS states that current datasets are available through the API, while archived datasets are supplied as ZIP files. Do not expect the current PDC dataset query endpoint to retrieve an arbitrary historical archive vintage.
5. The CMS consolidated nursing-home data dictionary documents meaningful measure and table changes as far back as 2016. Archive publication dates therefore cannot be treated as proof that a measure definition stayed constant.
6. The archive catalog does **not** by itself prove which historical vintages contain a row for CCN `525554`, nor how many distinct comparable reporting periods exist for any measure. Those are separate checks for TASK-0007.

## Archive inventory

Archive catalog: https://data.cms.gov/provider-data/archived-data/nursing-homes

| Attribute | CMS-published behavior / observed listing |
|---|---|
| Archive scope | Topic-level: Nursing homes including rehab services |
| Observed listing span | 2019-01-17 to 2026-10-28 |
| Retention statement | CMS says the most recent seven years are available for download |
| Archive format | ZIP |
| Earlier archive model | Monthly topic-wide snapshots; all topic datasets included whether changed or not |
| Newer archive model | Change-only ZIPs with a manifest describing included files |
| Model transition | 2026-07-01 |
| Annual collections | CMS also lists annual collections for the entire year |
| Historical API access | CMS says archived datasets are available via ZIP files; current API access is for current datasets |

**Important interpretation:** a post-2026-07-01 archive that does not contain an MDS or claims CSV is not evidence that the dataset has no historical data. The file may simply not have changed in that update. Its last prior snapshot or manifest-listed archive must be located. For pre-transition snapshots, the same dataset may appear repeatedly even when its reporting-period values did not change.

The archive page's search-indexed listing shows dated entries across 2019–2026. The listing should be rechecked at acquisition time because CMS can add new archives and the retention window can move.

## P0 dataset inventory

| P0 dataset | CMS ID | Role | Temporal fields / known vintage behavior | TASK-0006 conclusion |
|---|---|---|---|---|
| MDS Quality Measures | `djen-97ju` | Primary MDS measure family | Measure Period is a four-quarter range; Q1–Q4 scores, four-quarter average, footnotes, Processing Date. Dictionary filename pattern: `NH_QualityMsr_MDS_MonYYYY.csv`. | Historical archive route exists at topic level. Need inspect ZIPs/manifests and extract CCN rows by archive vintage. |
| Medicare Claims Quality Measures | `ijh5-nb2v` | Separate claims-based measure family | Measure Period is a date range; adjusted, observed, expected scores, footnote, Processing Date. Dictionary filename pattern: `NH_QualityMsr_Claims_MonYYYY.csv`. | Historical archive route exists at topic level. Keep separate from MDS; inspect ZIPs/manifests and target rows. |
| Nursing Home Data Collection Intervals | `qmdc-9999` | Temporal reference | Measure code/description, collection from/to dates, measure date range, Processing Date. Not facility-level. | Archive vintages may show changes to period definitions; do not CCN-filter. |
| Provider Information | `4pq5-n9py` | Current facility profile | One row per currently active nursing home. Not a longitudinal measure series. | Historical snapshots may help identify past profile states, but must not be mistaken for a measure time series or proof that a provider row exists in every vintage. |

Current live P0 verification from TASK-0005 established the following latest-publication target counts: MDS 17 rows, claims 4 rows, provider information 1 row; the collection-interval table is non-facility-level. These are current-release counts only, not historical archive counts.

## Known measure-definition and table revisions

The CMS consolidated Nursing Home Data Dictionary (updated October 2026), Table 16, records the following changes relevant to longitudinal interpretation:

| Effective month | Dataset/table | Documented change | Implication |
|---|---|---|---|
| 201604 | MDS and Medicare Claims Quality Measures | A single Quality Measures table was replaced by separate MDS and claims tables. | Do not assume a single uninterrupted pre/post-2016 table contract. |
| 201607 | MDS Quality Measures | Q4 variables were added. | Earlier MDS rows may not have the same quarterly field coverage. |
| 201810 | Medicare Claims Quality Measures | Long-stay hospitalization measure code 551 was added. | Measure availability differs by code and start date. |
| 201904 | MDS Quality Measures | Time period represented in one Measure Period column; measure codes changed for several measures. | Normalize reporting periods and map measure-code changes explicitly. |
| 201904 | Medicare Claims Quality Measures | Long-stay ED visit measure 552 added; long-stay hospitalization became a Five-Star measure. | Claims measure set and rating inclusion changed. |
| 201910 | MDS Quality Measures | Pain measures 402 and 424 dropped; QRP pressure-ulcer measure 002 added. | A measure's absence can reflect specification/table changes, not facility deterioration or missing data. |

This is not a complete measure-specification change log. The data dictionary's revision table and the applicable MDS/claims technical manuals must be reviewed in TASK-0007 before declaring any code comparable across the full archive window.

## Publication vintage versus reporting period

These time dimensions must remain separate:

- **Archive vintage:** the dated CMS ZIP snapshot/update from which a file was obtained.
- **Dataset publication metadata:** release date, modified date, planned update date, where exposed.
- **Processing date:** the source file's processing/retrieval date.
- **Reporting/measure period:** the period the quality score describes.
- **Collection interval:** the source-specific dates during which underlying data were collected.

Repeated archive snapshots may contain the same reporting period and same scores. Conversely, a later archive may revise a previously published reporting period. Therefore:
- Never count archive ZIPs as independent model observations.
- Preserve every acquired source snapshot and its hash for lineage.
- Build analytical histories from distinct, source-defined reporting periods after checking for revisions.
- Compare same-period records across archive vintages to detect revisions.
- Keep MDS and claims measure families separate.
- Keep measure code, resident type, measure period, and footnotes in the analytical key/context.
- Do not convert missing or suppressed scores to zero.

## Remaining verification required

The following are intentionally not claimed as complete:

1. Download and inspect a bounded set of archive ZIPs, including at least one pre-2026-07-01 full snapshot and the 2026-10-28 post-transition archive.
2. For post-transition ZIPs, inspect the manifest and establish which archive first/last contains each P0 file.
3. Verify exact file names, file sizes, media types, checksums, and schemas from the actual ZIP contents.
4. Extract only the rows for CCN `525554` from selected MDS and claims archive vintages; do not commit raw ZIPs or extracted datasets.
5. Record the observed archive-vintage coverage and any missing vintages without interpolating.
6. Hand the resulting archive index to TASK-0007 for distinct reporting-period counts, code persistence, specification changes, and per-measure comparability.

No bulk ingestion, database work, forecast eligibility decision, or predictive modeling is authorized by this inventory.

## Official sources

- CMS Nursing Home topic archives: https://data.cms.gov/provider-data/archived-data/nursing-homes
- CMS Provider Data Catalog FAQ (archive versus snapshot behavior and access): https://data.cms.gov/provider-data/about
- MDS Quality Measures: https://data.cms.gov/provider-data/dataset/djen-97ju
- Medicare Claims Quality Measures: https://data.cms.gov/provider-data/dataset/ijh5-nb2v
- Nursing Home Data Collection Intervals: https://data.cms.gov/provider-data/dataset/qmdc-9999
- Provider Information: https://data.cms.gov/provider-data/dataset/4pq5-n9py
- CMS Nursing Home Consolidated Data Dictionary (October 2026): https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf

## Disposition

**Catalog-level archive inventory: complete. Archive-content verification: outstanding.** TASK-0006 remains open until the P0 files and manifests are inspected in actual archive ZIPs and historical target-facility rows are verified. TASK-0007 remains gated on that evidence.
