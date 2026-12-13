# TASK-0004 — CMS Source Registry

**Registry date:** 2026-12-09  
**Status:** owner-approved for TASK-0008 acquisition of P0 sources only (2026-12-11).  
**Target:** Bethel Home — Miravida Living, CCN \`525554\`.

## Outcome

The machine-readable source inventory is maintained in [\`config/source_registry.yaml\`](../config/source_registry.yaml). It records selected CMS dataset identifiers, stable catalog/API URL patterns, observed publication metadata, row grain, visible field contracts, and ingestion lineage requirements.

The project also maintains a separate [GitHub Reference Repository Catalog](GITHUB_REFERENCE_CATALOG.md). External repositories are references only unless explicitly reviewed and promoted. \`snf-acuity-tools\` remains independent.

## Owner approval

On 2026-12-11, the repository owner approved TASK-0008 acquisition of the four P0 sources listed below: MDS Quality Measures (`djen-97ju`), Medicare Claims Quality Measures (`ijh5-nb2v`), Nursing Home Data Collection Intervals (`qmdc-9999`), and Provider Information (`4pq5-n9py`). That approval is limited to immutable raw snapshots and acquisition manifests; it does not generally approve P1 or P2 sources. A separate, narrow owner exception on 2026-12-12 authorized CMS State US Averages (`xcdc-v8bm`) for TASK-0013 only. This is not a general registry promotion and does not authorize Survey Summary, Health Deficiencies, Penalties, Ownership, or any other P1/P2 source. It does not change the P0 ingestion/Silver contracts or authorize forecasting.

## Source selection

- **P0:** MDS Quality Measures, Medicare Claims Quality Measures, Nursing Home Data Collection Intervals, Provider Information.
- **P1:** State US Averages, Survey Summary, Health Deficiencies, Penalties.
- **P2:** Ownership, deferred unless a defined analysis needs it.

The registry intentionally does not include every dataset in the CMS topic. Each source has a distinct grain and analytical role. In particular, MDS measures, claims-based measures, inspection-cycle summaries, citation-level records, and provider profile rows must not be joined without explicit grain-aware transformations.

## API contract and implementation cautions

The CMS Provider Data Catalog documents a stable dataset-ID query pattern:

\`https://data.cms.gov/provider-data/api/1/datastore/query/{dataset_id}/0\`

The matching metadata endpoint is:

\`https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/{dataset_id}?show-reference-ids\`

CMS states that dataset IDs persist across refreshes while distribution IDs can change. The registry therefore uses dataset IDs and distribution index \`0\`, not a hard-coded distribution identifier. The official Provider Data Catalog FAQ gives inconsistent maximum page sizes in different passages (1,500 and 2,000); use a conservative initial page size and verify live pagination behavior before implementing a hard maximum.

**Important API boundary:** CMS also documents a newer \`data.cms.gov/data-api/v1/dataset/{uuid}/data\` API. Do not assume its UUID-based endpoint applies to the Provider Data Catalog's nursing-home dataset identifiers. The nursing-home dataset pages link to the Provider Data Catalog API documented above. Keep the endpoint strategy isolated so it can be changed if CMS migrates these datasets.

TASK-0005 live verification on 2026-12-09 confirmed the normalized CCN property \`cms_certification_number_ccn\` for MDS Quality Measures, Medicare Claims Quality Measures, and Provider Information. Current-release results for Bethel Home (CCN \`525554\`) were 17 MDS rows, four claims rows, and one provider row; live MDS pagination retrieved all 17 records with no CCN mismatch. Data Collection Intervals remains non-facility-level. See [CMS_LIVE_DISCOVERY.md](CMS_LIVE_DISCOVERY.md).

TASK-0006 subsequently verified Bethel rows directly in three historical ZIP vintages. The archive sample counts and reporting periods are documented in [CMS_HISTORICAL_ARCHIVE_INVENTORY.md](CMS_HISTORICAL_ARCHIVE_INVENTORY.md). These samples do not establish continuous archive coverage or measure-level forecast eligibility.

## Temporal semantics

Preserve these dates independently:
- measure period;
- collection period start/end;
- measure date range, including gaps;
- publication/release date;
- modified date;
- processing date;
- retrieval timestamp in UTC.

Short-stay MDS collection windows may differ from measure periods because of look-back periods. Four-quarter averages overlap and must not be treated as independent quarterly observations.

## Facility validation

The CMS qualifying-facility list supports the target identity. TASK-0005 verified the current-release target row in each facility-level P0 dataset: MDS 17, claims four, Provider Information one. TASK-0006 verified 17 MDS and four claims rows for CCN \`525554\` in each of the three sampled historical ZIPs. The Data Collection Intervals table is not facility-level and must not be CCN-filtered. Record explicit zero-row results for future selected vintages and keep the CCN as a six-character string.

## Provenance contract

Every retrieved source artifact must retain:
- CMS dataset title and ID;
- exact catalog and API resource URLs;
- release/modified/planned-update metadata where available;
- processing date where present;
- UTC retrieval timestamp;
- filename, media type, and byte size;
- SHA-256;
- row count and column names/schema;
- CCN filter and returned row count;
- validation result and warnings;
- immutable raw-artifact reference.

A new publication is a new snapshot; never overwrite the prior raw artifact.

## Not completed by TASK-0004

- No bulk source data downloaded or ingested into the project.
- No full archive-catalog census or proof of continuous P0 file availability.
- TASK-0004 did not perform same-period score/footnote comparison; TASK-0007 subsequently completed the bounded three-vintage comparison documented in [CMS_MEASURE_COMPARABILITY.md](CMS_MEASURE_COMPARABILITY.md).
- No forecast eligibility or predictive model approved.
- No new runtime dependencies or ingestion code added by TASK-0004.

## Official CMS references

- [Provider Data Catalog API documentation](https://data.cms.gov/provider-data/docs)
- [Provider Data Catalog API FAQ](https://data.cms.gov/provider-data/about)
- [MDS Quality Measures](https://data.cms.gov/provider-data/dataset/djen-97ju)
- [Medicare Claims Quality Measures](https://data.cms.gov/provider-data/dataset/ijh5-nb2v)
- [Nursing Home Data Collection Intervals](https://data.cms.gov/provider-data/dataset/qmdc-9999)
- [Provider Information](https://data.cms.gov/provider-data/dataset/4pq5-n9py)
- [State US Averages](https://data.cms.gov/provider-data/dataset/xcdc-v8bm)
- [Survey Summary](https://data.cms.gov/provider-data/dataset/tbry-pc2d)
- [Health Deficiencies](https://data.cms.gov/provider-data/dataset/r5ix-sfxw)
- [Penalties](https://data.cms.gov/provider-data/dataset/g6vv-u9sr)
- [Ownership](https://data.cms.gov/provider-data/dataset/y2hd-n93e)
- [Consolidated Nursing Home Data Dictionary, October 2026](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf)
