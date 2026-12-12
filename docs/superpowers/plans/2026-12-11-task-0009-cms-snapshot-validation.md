# TASK-0009 CMS Snapshot Validation Implementation Plan

**Status:** Completed and technically accepted on 2026-12-12 after owner-run Codespaces verification.

**Goal:** Independently validate the four approved CMS P0 snapshots for structural integrity, source-specific schema, facility identity, temporal semantics, and data-quality defects before normalization.

**Architecture:** Add a read-only validator that consumes an existing snapshot directory and its manifest, validates raw metadata and page files, and emits a machine-readable report. Acquisition remains unchanged; validation is offline, deterministic, rerunnable, and never rewrites raw files.

**Constraints:** Public facility-level data only; CCN \`525554\`; only \`djen-97ju\`, \`ijh5-nb2v\`, \`qmdc-9999\`, and \`4pq5-n9py\`. P1/P2 excluded. No dependencies, normalization, type coercion, DuckDB, dashboards, or predictive changes. Keep MDS and claims separate. Preserve blanks as blanks.

## Implementation

- [x] Add \`cms_validation.py\` with \`validate_snapshot(snapshot_dir, expected_ccn="525554")\` and CLI.
- [x] Add fixture-based tests for valid data, missing/extra fields, malformed periods/dates/scores, CCN mismatch, duplicate natural keys, hash mismatch, missing pages, path traversal, offset mismatch, and blank scores.
- [x] Run focused tests and verify all cases — 17 passed.
- [x] Run validator against the owner-provided Codespaces snapshot and save JSON report outside Git.
- [x] Verify manifest and page hashes are unchanged after validation — before/after SHA-256 files had no differences.
- [x] Run full test suite and Ruff — 43 tests passed; Ruff passed.
- [x] Review diff for scope and dependency creep; no new dependency or scope expansion was introduced.

## Acceptance criteria

All four approved P0 sources validate against live API field names. Structural, identity, temporal, numeric, duplicate-key, and integrity errors fail validation. Extra fields are visible warnings. No raw data is changed, no network is accessed, and no new dependency is introduced.

## Handoff

**Execution evidence — 2026-12-12 Codespaces owner run**

- Branch: `phase-0/task-0008-immutable-ingestion`
- Final implementation/lint-fix commit: `4c7f4d7f7e2fff682c087b9707d7f0c454c21b54` (pushed to origin).
- Snapshot: `../snf-quality-intelligence-data/cms-p0/20261212T015737.505576Z` (outside Git).
- Focused tests: `PYTHONPATH=src uv run pytest tests/unit/test_cms_validation.py -q` — 17 passed.
- Full suite: `PYTHONPATH=src uv run pytest -q` — 43 passed.
- Lint: `uv run ruff check .` — all checks passed after a formatting-only cleanup.
- Diff hygiene: `git diff --check` — passed.
- Snapshot validator: all four approved source IDs checked for CCN `525554`; status `passed_with_warnings`, with zero errors.
- Warnings: extra CMS fields were observed in MDS, claims, and provider records. They were retained as warnings, not treated as validation failures or silently discarded.
- Immutability: SHA-256 inventories generated before and after validation compared with `diff -u`; no differences.
- Working tree: clean after commit; commit pushed successfully.

**Disposition:** TASK-0009 is technically accepted and closed. The validator remains offline/read-only; raw snapshots remain unchanged and outside Git. TASK-0010 normalization is a separate task and is not authorized by this closeout. Predictive development remains gated by owner review of historical feasibility. PR #1 remains draft and unmerged.
