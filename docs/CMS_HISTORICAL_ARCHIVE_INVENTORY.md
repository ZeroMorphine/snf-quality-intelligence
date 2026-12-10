# TASK-0006 — CMS Historical Archive and Publication-Vintage Inventory

**Research date:** 2026-12-09  
**Target facility:** Bethel Home — Miravida Living, CCN \`525554\`  
**Disposition:** bounded archive inventory and target-row verification complete for three sampled vintages. This does not establish continuous archive coverage or forecast eligibility.

## Findings

CMS maintains a topic archive for [Nursing homes including rehab services](https://data.cms.gov/provider-data/archived-data/nursing-homes). The archive model changed on **2026-07-01**:

- Earlier archives are monthly, topic-wide snapshots and include datasets even when a file did not change.
- Later archives are change-only ZIPs. Their \`manifest.json\` identifies the resources included in that update.
- A dataset missing from one post-transition ZIP must not be treated as an empty dataset. Its last prior published resource must be located.
- Current Provider Data Catalog (PDC) queries and historical ZIP archives are separate acquisition paths.

The three sampled archives below include actual Bethel rows in both MDS and Medicare claims quality-measure files. The same 17 MDS codes and four claims codes appear in all three samples.

## Verified archive samples

The owner downloaded the ZIPs into Codespaces and calculated SHA-256 locally. ZIPs and extracted rows remain outside Git; no raw CMS data was committed.

| Archive vintage | SHA-256 | Manifest | MDS file size | Claims file size | Provider file size | Intervals file size |
|---|---|---|---:|---:|---:|---:|
| 2026-06-24 | \`6f937b9daf74815b02e234d3e9043b09f975e9cfc633e3bbd3811af41c46b0ef\` | Not present in ZIP listing | 75,038,954 | 16,571,175 | 9,142,207 | 6,105 |
| 2026-08-26 | \`cd828b01bb1958701a9c244d1473cb6ae9f55c825017ae01a67462c50f3b4935\` | Present; 5,984 bytes | 75,049,382 | 16,570,133 | 9,151,628 | 6,105 |
| 2026-10-28 | \`b456ceebba420790142cd833988bbf93e17b7610791a2ba3af6217b6d2b6df28\` | Present | 75,046,066 | 16,555,350 | 9,218,563 | 6,105 |

The archived CSVs have the following names:

| Vintage | MDS | Claims | Provider | Data collection intervals |
|---|---|---|---|---|
| 2026-06-24 | \`NH_QualityMsr_MDS_Jun2026.csv\` | \`NH_QualityMsr_Claims_Jun2026.csv\` | \`NH_ProviderInfo_Jun2026.csv\` | \`NH_DataCollectionIntervals_Jun2026.csv\` |
| 2026-08-26 | \`djen-97ju_2026-08-01_NH_QualityMsr_MDS_Aug2026.csv\` | \`ijh5-nb2v_2026-08-01_NH_QualityMsr_Claims_Aug2026.csv\` | \`4pq5-n9py_2026-08-01_NH_ProviderInfo_Aug2026.csv\` | \`qmdc-9999_2026-08-01_NH_DataCollectionIntervals_Aug2026.csv\` |
| 2026-10-28 | \`djen-97ju_2026-10-01_NH_QualityMsr_MDS_Oct2026.csv\` | \`ijh5-nb2v_2026-10-01_NH_QualityMsr_Claims_Oct2026.csv\` | \`4pq5-n9py_2026-10-01_NH_ProviderInfo_Oct2026.csv\` | \`qmdc-9999_2026-10-01_NH_DataCollectionIntervals_Oct2026.csv\` |

The August and October manifests identify the four P0 resources as public, individual CSV resources. The June archive is a pre-transition full snapshot; August and October are post-transition change-only samples. These are three observed vintages, not a census of every archive update.

## Bethel target-row verification

The owner streamed the MDS and claims CSVs directly from each ZIP, filtered on the exact CSV header \`CMS Certification Number (CCN)\`, and matched CCN \`525554\`.

| Archive vintage | Dataset | Bethel rows | Measure codes | Measure period(s) |
|---|---|---:|---|---|
| 2026-06-24 | MDS | 17 | 401, 404, 406, 407, 408, 409, 410, 415, 430, 434, 451, 452, 454, 472, 479, 480, 481 | \`2024Q3-2025Q2\`; \`2025Q1-2025Q4\` |
| 2026-06-24 | Claims | 4 | 521, 522, 551, 552 | \`20241001-20250930\` |
| 2026-08-26 | MDS | 17 | Same 17 codes | \`2024Q3-2025Q2\`; \`2025Q2-2026Q1\` |
| 2026-08-26 | Claims | 4 | Same 4 codes | \`20250101-20251231\` |
| 2026-10-28 | MDS | 17 | Same 17 codes | \`2025Q3-2026Q2\` |
| 2026-10-28 | Claims | 4 | Same 4 codes | \`20250401-20260331\` |

The exact source period strings are retained above; do not normalize away the source representation.

## Interpretation and limits

1. **Target presence is established for these samples.** Every sampled archive contains 17 Bethel MDS rows and four Bethel claims rows.
2. **Code-set presence is stable in these samples only.** Equal code sets do not prove unchanged measure definitions, calculation methods, risk adjustment, or eligibility.
3. **MDS has one repeated reporting cohort.** The period \`2024Q3-2025Q2\` appears in both June and August. June and August also contain different second periods. October contains a later period.
4. **Claims windows advance across all three samples.** They overlap in calendar time, but none of the three period labels is an exact repeat. A same-period archive revision comparison is therefore not demonstrated for claims.
5. **Archive vintage is not an observation.** Repeated snapshots and overlapping rolling periods are not independent time-series samples. A later publication may also revise an earlier period.
6. **No missing or suppressed score is zero by default.** Preserve every CMS footnote and blank score as reported.
7. **The sample does not establish continuous archive coverage.** Do not infer that a measure appeared unchanged in every intermediate monthly or change-only update.

The CMS Nursing Home Consolidated Data Dictionary describes the MDS file as including individual quarter scores and a four-quarter average, while claims exposes adjusted, observed, and expected scores. It also documents past code/table changes, including MDS code changes in 2019 and claims measure 552 being added in 2019. Footnote 28, added in 2025-04, identifies MDS measures reported annually without individual quarterly calculation (currently flu vaccination measures). These changes require measure-specific specification review.

**Upcoming specification boundary:** CMS announced MDS 3.0 Quality Measures User’s Manual v19.0 on 2026-12-01, effective 2027-01-01, and stated that 14 measures would be removed from the Nursing Home Quality Initiative. This does not identify which of the 17 observed PDC codes are affected. Task 7 must establish the code-to-specification mapping before extending a series across that effective date.

## Metadata endpoint access observation

On 2026-12-09, the owner tested both the PDC metadata collection route and individual dataset metadata routes for MDS (\`djen-97ju\`) and claims (\`ijh5-nb2v\`) from Codespaces. All returned HTTP 403 Access Denied pages from the CMS/Akamai edge, including requests without the optional \`show-reference-ids\` parameter.

This is an observed access limitation for those requests from that environment. It is **not** evidence that the datasets or metadata do not exist, and it does not invalidate the successful datastore queries or archive ZIP/manifest evidence. For historical release discovery, use the CMS archive catalog and manifests rather than repeatedly retrying the blocked metadata route.

## TASK-0006 disposition

**Complete within the bounded sampling scope.** Verified:
- CMS archive model and the 2026-07-01 transition;
- ZIP structure and manifest behavior in three vintages;
- exact SHA-256 values and P0 resource presence;
- Bethel target rows, measure codes, and reporting periods for MDS and claims.

Not established:
- every available archive update or continuous presence of each P0 file;
- exact score/footnote equality for the repeated MDS reporting period;
- the full CMS specification lineage for each measure code;
- forecast eligibility for any measure.

These limitations are handed to TASK-0007. Do not begin bulk ingestion or predictive modeling based on this inventory alone.

## Official references

- [CMS Nursing Home topic archives](https://data.cms.gov/provider-data/archived-data/nursing-homes)
- [CMS Provider Data Catalog FAQ](https://data.cms.gov/provider-data/about)
- [CMS consolidated Nursing Home Data Dictionary](https://data.cms.gov/provider-data/sites/default/files/data_dictionaries/nursing_home/NH_Data_Dictionary.pdf)
- [CMS Quality Measures — MDS 3.0 QM User’s Manual v19.0 announcement](https://www.cms.gov/medicare/quality/nursing-home-improvement/quality-measures)
- [MDS Quality Measures dataset](https://data.cms.gov/provider-data/dataset/djen-97ju)
- [Medicare Claims Quality Measures dataset](https://data.cms.gov/provider-data/dataset/ijh5-nb2v)
- [Nursing Home Data Collection Intervals dataset](https://data.cms.gov/provider-data/dataset/qmdc-9999)
- [Provider Information dataset](https://data.cms.gov/provider-data/dataset/4pq5-n9py)
