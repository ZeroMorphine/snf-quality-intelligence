# TASK-0005 — Live CMS API Contract Discovery

**Research date:** 2026-12-09  
**Implementation status:** discovery client and mocked tests committed; live API execution remains pending because this execution environment cannot resolve external CMS hosts.  
**Target CCN:** `525554` (string; never cast to integer).

## CMS API contract verified from current official documentation

These nursing-home dataset IDs belong to the CMS Provider Data Catalog (PDC), so the client uses its dataset-ID endpoints:

- Metadata: `/provider-data/api/1/metastore/schemas/dataset/items/{dataset_id}?show-reference-ids`
- Data: `/provider-data/api/1/datastore/query/{dataset_id}/0`

CMS documents dataset IDs as stable across refreshes and distribution index `0` for current PDC resources. API access does not require an API key. Query conditions use `conditions[n][property]`, `conditions[n][value]`, and `conditions[n][operator]`.

The PDC FAQ is inconsistent about page size: one passage says 1,500 maximum, another describes 2,000. The client conservatively caps requests at 1,500 and paginates with offsets.

Sources: [PDC API documentation](https://data.cms.gov/provider-data/docs) · [PDC API FAQ](https://data.cms.gov/provider-data/about)

## Dataset-specific findings

| Dataset | ID | Facility filter status | Evidence |
|---|---|---|---|
| MDS Quality Measures | `djen-97ju` | Expected property `cms_certification_number_ccn`; live confirmation pending | CMS page confirms 249,662 rows and 23 columns; API response not reached |
| Medicare Claims Quality Measures | `ijh5-nb2v` | CCN is a displayed field; API property key pending live confirmation | CMS page preview shows CCN; API response not reached |
| Nursing Home Data Collection Intervals | `qmdc-9999` | Not applicable: reference table, not facility-level | CMS page shows 47 rows and six columns: measure code/description, collection from/to, measure date range, processing date |
| Provider Information | `4pq5-n9py` | CMS documents API property `cms_certification_number_ccn` | CMS FAQ uses this property in its Provider Information filter example; live response not reached |

The Data Collection Intervals dataset must not be forced through a facility CCN filter. It supplies temporal definitions to interpret measure records by measure code and period.

## Implemented client

File: `src/snf_quality_intelligence/cms_discovery.py`

- Fetch metadata by stable PDC dataset ID.
- Query with bounded limit/offset and CMS condition parameters.
- Normalize list and common object response envelopes.
- Expose property names from a one-row schema probe.
- Paginate, capped at 1,500 records per page.
- Validate dataset IDs, CCN shape, sample limits, and query arguments.
- Wrap transport, HTTP, decoding, and response-shape failures in `CMSAPIError`.
- Inspect the four P0 sources; run at most five CCN-filtered rows per facility-level source.
- Mark Data Collection Intervals as not applicable for CCN filtering.

A dedicated [GitHub Actions workflow](../actions/workflows/cms-live-discovery.yml) also runs this bounded probe when the discovery client/workflow changes on the feature branch, and can be triggered manually with a selected CCN and sample size. It uploads a 14-day JSON artifact. This workflow does not ingest or retain a full CMS dataset.

Run locally after `uv sync --dev`:

```bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.cms_discovery --ccn 525554 --sample-size 5
```

The command prints JSON to stdout and does not persist raw data. It makes one-row schema probes and at most five filtered records per facility-level source.

## Tests

`tests/unit/test_cms_discovery.py` covers metadata parsing, CCN filter encoding, paging parameters, response-envelope parsing, offset pagination, invalid dataset IDs, and transport errors. These tests mock HTTP and do not prove the live CMS response shape or facility presence.

## Live verification results — 2026-12-09

The owner ran the bounded discovery command from the Codespaces environment on branch `phase-0/repository-foundation`. The live API requests succeeded.

| Dataset | ID | CCN-filtered rows returned | API-reported total | Target CCN |
|---|---|---:|---:|---|
| MDS Quality Measures | `djen-97ju` | 5-row sample; full pagination retrieved 17 | 17 | All returned rows were `525554` |
| Medicare Claims Quality Measures | `ijh5-nb2v` | 4 | 4 | `525554` |
| Nursing Home Data Collection Intervals | `qmdc-9999` | 1 unfiltered sample | Not applicable | Non-facility dataset |
| Provider Information | `4pq5-n9py` | 1 | 1 | `525554` |

The actual CCN API property confirmed for the three facility-level sources is `cms_certification_number_ccn`.

### Live pagination acceptance

The owner executed `CMSProviderDataClient.iter_records` for `djen-97ju` with `page_size=5` and CCN `525554`. The terminal output reported:

- `Records retrieved: 17`
- `Unique CCNs: ['525554']`
- Measure codes: `401, 404, 406, 407, 408, 409, 410, 415, 430, 434, 451, 452, 454, 472, 479, 480, 481`

This confirms the live pagination path returned all 17 records and that every retrieved row belonged to the target CCN. The MDS API-reported total and retrieved count agree.

The earlier local DNS failure and GitHub-hosted-runner HTTP 403 were environment-specific blockers; they were resolved for this task by running from the owner's Codespaces session. They are not current acceptance blockers.

### Interpretation and remaining boundary

TASK-0005 live discovery and pagination acceptance is complete. This confirms current-release facility presence and current API behavior only. It does not establish historical archive depth, distinct reporting-period counts, or measure-level comparability.

Do not interpret the 17 current MDS rows as 17 historical observations. Do not proceed to bulk ingestion or predictive modeling from this discovery result alone; owner review of the source registry and historical feasibility gates remain required.
