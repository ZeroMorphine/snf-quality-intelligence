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

TASK-0008 acceptance required:

1. Exactly four approved source IDs in the manifest.
2. Facility-level sources filtered to CCN `525554`; the interval reference source unfiltered.
3. Page and metadata byte sizes and SHA-256 hashes verified against raw files.
4. Acquired row counts reconciled to CMS-reported totals where available.
5. Processing dates captured where supplied.
6. Raw snapshots stored outside Git, with warnings and duplicates reviewed.

## Execution evidence — 2026-12-11 owner review

Owner review date: 2026-12-11 (local). The Codespaces snapshot retrieval timestamp below is UTC.

- Branch: `phase-0/task-0008-immutable-ingestion`
- Accepted code HEAD: `723ba184c3589604fe7902c76df05fc483187b5b`
- Snapshot: `../snf-quality-intelligence-data/cms-p0/20261212T015737.505576Z` (outside the repository)
- Source rows: MDS 17; claims 4; collection intervals 47; provider information 1 (69 total).
- CCN matches: MDS 17/17; claims 4/4; provider 1/1; intervals correctly unfiltered.
- Processing dates: MDS, claims, and provider `2026-11-01`; collection intervals `20261101`. The source formats are preserved as published.
- All four source checks passed; metadata/page hashes and byte sizes passed; no duplicate rows or schema warnings were reported in the earlier snapshot review.
- Focused tests: `PYTHONPATH=src uv run pytest tests/unit/test_cms_ingest.py -q` — 6 passed.
- Full suite: `PYTHONPATH=src uv run pytest -q` — 26 passed.
- Working tree: clean; raw snapshot not committed.

The first live snapshot exposed a processing-date field-name mismatch in the manifest extractor. The source payload uses `processing_date`; the implementation was corrected and regression-tested before the accepted snapshot was acquired. The original snapshot was retained unchanged.

**Disposition:** TASK-0008 acquisition, manifest, and integrity acceptance criteria are met. No P1/P2 source, normalization, analytical database, or predictive work was included. The PR remains draft and unmerged pending separate owner review.

**Disposition:** TASK-0008 acquisition, manifest, and integrity acceptance criteria are met. No P1/P2 source, normalization, analytical database, or predictive work was included. The PR remains draft and unmerged pending separate owner review.

## TASK-0009 — Offline snapshot validation (completed)

The read-only validator is implemented in `src/snf_quality_intelligence/cms_validation.py`. It validates the four approved P0 sources, source-specific required fields, CCN filtering, periods and processing dates, nonblank numeric scores, duplicate natural keys, page offsets/counts, safe paths, metadata/page byte sizes, SHA-256 hashes, and manifest reconciliation. Additional fields are surfaced as warnings. The CLI performs no network requests and does not write to the snapshot.

**Owner-run execution evidence — 2026-12-12**

- Branch: `phase-0/task-0008-immutable-ingestion`
- Final pushed commit: `4c7f4d7f7e2fff682c087b9707d7f0c454c21b54`
- Snapshot: `../snf-quality-intelligence-data/cms-p0/20261212T015737.505576Z` (outside Git).
- Focused validator tests: 17 passed.
- Full test suite: 43 passed.
- Ruff: all checks passed.
- `git diff --check`: passed.
- Snapshot report: `passed_with_warnings`; zero errors across all four approved source IDs for CCN `525554`.
- Extra CMS record fields were retained as explicit warnings.
- Before/after SHA-256 inventories compared with no differences, confirming the validator did not modify snapshot files.
- Working tree clean after the lint-only commit; commit pushed to origin.

**Disposition:** TASK-0009 is technically accepted and closed. TASK-0010 normalization remains a separate, unauthorized task. Predictive development remains gated by owner review of historical feasibility. PR #1 remains draft and unmerged.


## TASK-0009 — Offline snapshot validation (owner-authorized)

The read-only validator is implemented in `src/snf_quality_intelligence/cms_validation.py`. It validates the four approved P0 sources, source-specific required fields, CCN filtering, periods and processing dates, nonblank numeric scores, duplicate natural keys, page offsets/counts, safe paths, metadata/page byte sizes, SHA-256 hashes, and manifest reconciliation. Additional fields are surfaced as warnings. The CLI performs no network requests and does not write to the snapshot.

Run against the retained owner snapshot from the repository root:

```bash
PYTHONPATH=src uv run python -m snf_quality_intelligence.cms_validation --snapshot ../snf-quality-intelligence-data/cms-p0/20261212T015737.505576Z --ccn 525554
```

Run the validator tests and repository gates:

```bash
PYTHONPATH=src uv run pytest tests/unit/test_cms_validation.py -q
PYTHONPATH=src uv run pytest -q
uv run ruff check .
```

Save the validator report outside Git (for example, redirect stdout to a JSON file in the snapshot's parent directory). Before and after validation, compare the manifest and every page's SHA-256 to demonstrate that raw inputs were not modified. Do not mark TASK-0009 complete until the owner returns successful command output and hash evidence. TASK-0010 remains unauthorized.
