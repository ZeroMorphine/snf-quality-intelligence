# TASK-0009 CMS Snapshot Validation Implementation Plan

**Status:** Owner-approved for implementation on 2026-12-12.

**Goal:** Independently validate the four approved CMS P0 snapshots for structural integrity, source-specific schema, facility identity, temporal semantics, and data-quality defects before normalization.

**Architecture:** Add a read-only validator that consumes an existing snapshot directory and its manifest, validates raw metadata and page files, and emits a machine-readable report. Acquisition remains unchanged; validation is offline, deterministic, rerunnable, and never rewrites raw files.

**Constraints:** Public facility-level data only; CCN \`525554\`; only \`djen-97ju\`, \`ijh5-nb2v\`, \`qmdc-9999\`, and \`4pq5-n9py\`. P1/P2 excluded. No dependencies, normalization, type coercion, DuckDB, dashboards, or predictive changes. Keep MDS and claims separate. Preserve blanks as blanks.

## Implementation

- [x] Add \`cms_validation.py\` with \`validate_snapshot(snapshot_dir, expected_ccn="525554")\` and CLI.
- [x] Add fixture-based tests for valid data, missing/extra fields, malformed periods/dates/scores, CCN mismatch, duplicate natural keys, hash mismatch, missing pages, path traversal, offset mismatch, and blank scores.
- [ ] Run focused tests and verify all cases.
- [ ] Run validator against the owner-provided Codespaces snapshot and save JSON report outside Git.
- [ ] Verify manifest and page hashes are unchanged after validation.
- [ ] Run full test suite and Ruff.
- [ ] Review diff for scope and dependency creep; record evidence.

## Acceptance criteria

All four approved P0 sources validate against live API field names. Structural, identity, temporal, numeric, duplicate-key, and integrity errors fail validation. Extra fields are visible warnings. No raw data is changed, no network is accessed, and no new dependency is introduced.

## Handoff

TASK-0009 remains open until owner-run verification evidence is reviewed. TASK-0010 normalization remains unauthorized until TASK-0009 is accepted.
