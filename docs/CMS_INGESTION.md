# TASK-0008 — Immutable CMS P0 acquisition

## Scope and approval

The owner approved acquisition on 2026-12-11 for these four sources only:

| Source | Dataset ID | Facility filter |
|---|---|---|
| MDS Quality Measures | `djen-97ju` | CCN `525554` |
| Medicare Claims Quality Measures | `ijh5-nb2v` | CCN `525554` |
| Nursing Home Data Collection Intervals | `qmdc-9999` | None; reference dataset |
| Provider Information | `4pq5-n9py` | CCN `525554` |

P1 and P2 sources are excluded. This task does not normalize records, create analytical tables, or authorize prediction.

## Run from Codespaces

From the repository root:

```bash
uv run python -m snf_quality_intelligence.cms_ingest --ccn 525554 --output-dir ../snf-quality-intelligence-data/cms-p0
```

The default output location is outside the Git repository. Do not change it to a tracked repository directory. The command retrieves current metadata and all available data pages for each approved dataset. Facility-level datasets are filtered using the live-verified `cms_certification_number_ccn` property; the interval reference dataset is unfiltered.

## Snapshot layout

Each successful run creates a new UTC-timestamped directory. Existing snapshots are never intentionally overwritten.

- `manifest.json`: run-level source inventory and retrieval timestamp.
- `<source>/metadata.json`: exact metadata response bytes.
- `<source>/pages/000000.json`: exact raw response bytes for each data page.

The manifest records dataset/catalog/API identifiers, release and modified metadata where supplied, retrieval time, request URLs, media type, byte size, SHA-256, page offsets/counts, reported totals, schema fields, processing dates, CCN filter and match count, duplicate-row count, and validation warnings.

A run is published only after all four sources complete. If a source fails validation or retrieval, the staging directory is removed and no completed run directory is published. A later publication creates a separate snapshot; do not replace an earlier one.

## Acceptance and review

TASK-0008 is not complete merely because the code and mocked tests pass. After running the command:

1. Preserve the terminal output showing the completed snapshot path.
2. Verify the manifest has exactly four sources and the expected dataset IDs.
3. Confirm each facility-level source has only CCN `525554`; confirm the interval source has no CCN filter.
4. Confirm each page's recorded byte size and SHA-256 against the raw file.
5. Compare retrieved row counts with CMS-reported totals when available; investigate every warning, duplicate count, or schema variation.
6. Keep the snapshot outside Git. Do not upload raw source data to the repository.

Report access errors, pagination inconsistencies, missing totals, and zero-row results explicitly. Do not interpret zero rows as a zero quality score. After owner review of the acquisition manifest, proceed to TASK-0009 schema validation; do not silently normalize during TASK-0008.
