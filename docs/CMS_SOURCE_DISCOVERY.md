# TASK-0003 — Live CMS Source Discovery

**Research date:** 2026-12-09  
**Scope:** Live catalog verification and facility identity validation only. No source files downloaded, no data ingested, no historical feasibility conclusions, and no modeling performed.

## Executive findings

The CMS Provider Data Catalog currently exposes the nursing-home topic as **Nursing homes including rehab services**, with 18 datasets. The October 2026 release pages for the core datasets show a release date of **2026-10-28**, a modified date of **2026-10-01**, and a planned update of **2026-12-02**. The catalog also lists archives by update and annual collections.

CMS separately exposes a data-collection-interval dataset. Its documentation explicitly warns that the data-collection periods for some short-stay measures differ from the measure periods shown in the MDS Quality Measure file because of look-back periods. Therefore, measure period, collection period, publication vintage, and processing date must remain separate temporal attributes.

## Target facility identity

The CMS October 2026 qualifying nursing homes list identifies:

| Field | Verified value |
|---|---|
| CMS CCN | `525554` |
| Facility name | Bethel Home |
| Address | 225 N Eagle St, Oshkosh, WI 54902 |
| County | Winnebago |
| Phone | 920-235-4653 |
| Classification | Urban |
| Supporting source | CMS, Nursing for Nursing Homes Oct-2026, Wisconsin listing |

This confirms the facility identity tuple used by the project. Store CCN as a six-character string; do not cast it to an integer.

**Boundary:** this qualifying-nursing-home list verifies the facility identity but is not a substitute for querying each Provider Data Catalog dataset by CCN. TASK-0004/ingestion should independently validate the target record in each selected dataset and record absence/suppression explicitly.

## Candidate source inventory

All row and column counts below are catalog values observed on the research date; they are volatile and must not be treated as permanent dataset contracts.

| Priority | Dataset | CMS identifier | Current catalog dimensions | Temporal / semantic notes | Proposed use |
|---|---|---:|---:|---|---|
| P0 | MDS Quality Measures | `djen-97ju` | 249,662 rows × 23 columns | Per-facility, per-measure, resident type; Q1–Q4 scores, quarter footnotes, four-quarter average, measure period, processing date | Primary measure-level longitudinal source |
| P0 | Medicare Claims Quality Measures | `ijh5-nb2v` | 58,744 rows × 17 columns | Per-measure and resident type; adjusted, observed, expected scores, footnote, measure period, processing date | Separate claims-based measure family |
| P0 | Nursing Home Data Collection Intervals | `qmdc-9999` | Dimensions not captured in search result | Measure code/description, collection from/through dates, measure date range, processing date; short-stay periods can differ from MDS measure period | Temporal interpretation and comparability |
| P0 | Provider Information | `4pq5-n9py` | 14,686 rows × 102 columns | One row per currently active nursing home; beds, quality, staffing and Five-Star-related fields | Facility profile and current staffing context |
| P1 | State US Averages | `xcdc-v8bm` | 54 rows × 51 columns | State/territory and national averages; ratings, staffing, deficiencies, penalties, and quality measures | Wisconsin and national benchmark context |
| P1 | Survey Summary | `tbry-pc2d` | 43,931 rows × 42 columns | One row per provider/inspection cycle summary; three-year survey and citation counts | Inspection context and summary trends |
| P1 | Health Deficiencies | `r5ix-sfxw` | 418,221 rows × 24 columns | One citation per row; inspection date, tag, scope/severity, status and correction date; last three years | Citation-level descriptive analysis |
| P1 | Penalties | `g6vv-u9sr` | 15,007 rows × 14 columns | Penalty records; current catalog page confirms a public CSV | Enforcement context; inspect exact fields before use |
| P2 | Ownership | `y2hd-n93e` | 252,468 rows in catalog preview | Owner/manager roles, owner type/name, percentage, association date | Optional organizational context; defer unless it answers a defined project question |

### Dataset-specific observations

**MDS Quality Measures.** The public table exposes CCN, provider identity/location, measure code and description, resident type, four quarterly scores and their footnotes, four-quarter average and footnote, Five-Star inclusion indicator, measure period, and processing date. The catalog page reports 249,662 rows and 23 columns.

**Medicare Claims Quality Measures.** The public table exposes CCN, provider identity/location, measure code and description, resident type, adjusted/observed/expected scores, score footnote, Five-Star inclusion indicator, measure period, and processing date. These are not interchangeable with MDS scores.

**Provider Information.** One row per currently active nursing home, with 102 columns. It is a current-state profile, not a substitute for archived quarter-by-quarter measure observations.

**State US Averages.** The current release contains 54 rows and 51 columns, with state or nation as the comparison unit. It includes quality measures, staffing, fines, and deficiency averages. It is a benchmark snapshot, not a historical facility time series.

**Survey Summary and Health Deficiencies.** Survey Summary aggregates inspection-cycle information and counts over the last three years. Health Deficiencies is citation-level, one citation per row, and is also limited to the last three years. These files have different grains and must not be joined without explicit aggregation keys.

**Data Collection Intervals.** The dictionary states that short-stay QM collection periods begin one quarter before long-stay collection periods; the measure date range can represent a gap. Preserve the CMS-provided dates and do not infer quarter labels from publication dates.

## Publication and archive observations

- The October 2026 release pages for MDS Quality Measures, Claims Quality Measures, Provider Information, State US Averages, Survey Summary, and Data Collection Intervals show last modified **2026-10-01**, released **2026-10-28**, planned update **2026-12-02**.
- Health Deficiencies currently shows last modified **2026-11-01**, released **2026-12-02**, planned update **2027-01-27**. It is on a different publication cycle from the October core release.
- The CMS nursing-home archive page lists archives for each data update and annual collections. This confirms an archive mechanism exists; it does **not** establish the number of distinct, comparable historical reporting periods for any measure.
- Archive inventory, vintage overlap, definition changes, missing quarters, and forecast eligibility remain TASK-0005/TASK-0006.

## Data/API implications

CMS describes a public Provider Data Catalog API with dataset metadata and datastore query endpoints. The catalog pages expose an API documentation entry for each dataset. The project should query the CMS catalog API or download the published CSVs, but must record the exact resource URL and retrieval metadata for each acquisition.

No API response filtered to CCN 525554 was obtained in this discovery pass. Facility identity is verified from the CMS qualifying-nursing-home list; target-row verification within each selected dataset remains an explicit acquisition validation step.

## Recommended source tiers

1. **Core analytical sources:** MDS Quality Measures, Medicare Claims Quality Measures, Nursing Home Data Collection Intervals.
2. **Current profile and benchmark context:** Provider Information, State US Averages.
3. **Survey/enforcement context:** Survey Summary, Health Deficiencies, Penalties.
4. **Optional contextual source:** Ownership.

Do not ingest all 18 catalog datasets by default. Select sources based on a defined analytical question and maintain separate dataset grains.

## Required ingestion metadata

For every source artifact, retain:
- CMS dataset title and identifier;
- exact catalog and download/API resource URLs;
- dataset release/publication date and last-modified date, when exposed;
- planned update date, when exposed;
- source processing date/field, where present;
- retrieval timestamp (UTC);
- raw filename and media type;
- byte size and SHA-256;
- row count and schema/column names;
- CCN filter and returned row count, if filtered;
- schema-validation result and any warnings;
- immutable reference to the raw artifact from every derived table.

Do not overwrite a prior snapshot when CMS publishes a new vintage.

## Open risks and limitations

- Dataset row counts and schema may change between releases.
- Current catalog metadata does not prove the archive depth or longitudinal comparability of any individual measure.
- Rolling four-quarter averages overlap; snapshots cannot be treated as independent observations.
- CMS measure definitions, inclusion rules, risk adjustment, and reporting periods can change.
- A missing target row can mean suppression, eligibility rules, inactive status, or data absence; do not silently impute.
- The 3-year limits on survey and deficiency summaries constrain historical inspection analysis unless older archived vintages are preserved.
- Staffing measures are surfaced in Provider Information and interval metadata; a separate staffing-specific dataset was not established in this pass.
- No claims are made about target facility performance, deterioration, or modelability.

## Sources

- CMS Provider Data Catalog — [Nursing homes including rehab services](https://data.cms.gov/provider-data/topics/nursing-homes/)
- [MDS Quality Measures](https://data.cms.gov/provider-data/dataset/djen-97ju)
- [Medicare Claims Quality Measures](https://data.cms.gov/provider-data/dataset/ijh5-nb2v)
- [Provider Information](https://data.cms.gov/provider-data/dataset/4pq5-n9py)
- [State US Averages](https://data.cms.gov/provider-data/dataset/xcdc-v8bm)
- [Survey Summary](https://data.cms.gov/provider-data/dataset/tbry-pc2d)
- [Health Deficiencies](https://data.cms.gov/provider-data/dataset/r5ix-sfxw)
- [Penalties](https://data.cms.gov/provider-data/dataset/g6vv-u9sr)
- [Nursing Home Data Collection Intervals](https://data.cms.gov/provider-data/dataset/qmdc-9999)
- [Ownership](https://data.cms.gov/provider-data/dataset/y2hd-n93e)
- [Nursing home data archives](https://data.cms.gov/provider-data/archived-data/nursing-homes)
- [CMS consolidated nursing home data dictionary (October 2026)](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf)
- [CMS Nursing for Nursing Homes Oct-2026 qualifying list](https://www.cms.gov/files/document/list-qualifying-nursing-homes.pdf)

## TASK-0003 disposition

**Discovery complete; source selection recommendations documented.** This is not authorization to ingest data or begin modeling. TASK-0004 should formalize the selected source registry and exact acquisition contracts. TASK-0005/TASK-0006 must establish archive depth and per-measure comparability before any prediction work.
