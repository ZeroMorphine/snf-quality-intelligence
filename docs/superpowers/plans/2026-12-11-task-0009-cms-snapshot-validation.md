# TASK-0009 CMS Snapshot Validation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Independently validate the four approved CMS P0 snapshots for structural integrity, source-specific schema, facility identity, temporal semantics, and data-quality defects before normalization.

**Architecture:** Add a read-only validator that consumes an existing snapshot directory and its manifest, validates raw metadata and page files, and emits a machine-readable report. Keep acquisition unchanged; validation must be rerunnable without network access and must never rewrite raw files.

**Tech Stack:** Python standard library, existing pytest/uv/Ruff toolchain. No new runtime dependency.

**Spec:** [CMS source registry](../../CMS_SOURCE_REGISTRY.md), [immutable ingestion contract](../../CMS_INGESTION.md), and [project architecture](../../architecture.md).

## Global Constraints

- Public facility-level CMS data only; target CCN remains the six-character string `525554`.
- Validate only the four owner-approved P0 datasets: `djen-97ju`, `ijh5-nb2v`, `qmdc-9999`, and `4pq5-n9py`.
- P1/P2 sources remain excluded.
- Raw snapshots are immutable and remain outside Git.
- Keep MDS and claims measure families separate.
- Preserve reporting period, publication/release metadata, processing date, and retrieval timestamp as distinct concepts.
- Do not normalize records, coerce score values into analytical types, infer zero from blanks, or create Silver/Gold tables.
- Do not introduce pandas, Pandera, or other dependencies for this task; use the standard library.
- Do not change forecast eligibility, thresholds, directionality, or modeling scope.

## Review Focus

- A missing or renamed required field must fail validation without silently adapting the schema.
- A malformed or incomplete manifest, missing page, incorrect hash/size, or unsafe relative file path must fail validation.
- CCN mismatch, invalid measure-period/date syntax, or invalid nonblank score values must be reported as errors.
- Exact duplicate rows and duplicate MDS/claims natural keys must be detected; blanks remain distinct from numeric zero.
- Extra fields and benign source-schema additions must be visible as warnings rather than silently discarded.

## Proposed approach

Two practical choices were considered:

1. **Validate only during acquisition.** This couples validation to network retrieval and makes old snapshots difficult to re-check.
2. **Independent offline snapshot validator (recommended).** It validates the exact bytes already captured, can be rerun against prior snapshots, and leaves acquisition and raw data untouched.

The independent validator is the smallest approach that supports repeatable evidence and a clear Bronze-to-Silver gate. The plan uses this approach; implementation awaits owner approval.

## File structure

- Create: `src/snf_quality_intelligence/cms_validation.py` — snapshot validation rules, report structure, and CLI.
- Create: `tests/unit/test_cms_validation.py` — fixture-based tests for passing and failing source/manifest cases.
- Modify: `tasks/todo.md`, `tasks/plan.md`, and `docs/CMS_INGESTION.md` only to record implementation evidence after acceptance.

No edits to `cms_ingest.py`, source acquisition behavior, dependency files, raw snapshots, or analytical layers are planned.

## Validation contract

Expose:

```python
def validate_snapshot(
    snapshot_dir: str | Path,
    *,
    expected_ccn: str = "525554",
) -> dict[str, object]:
    ...
```

The report contains an overall `status` (`passed`, `passed_with_warnings`, or `failed`), the resolved snapshot path, checked source IDs, and structured `errors` and `warnings` with source/file/record context where available. The CLI accepts `--snapshot` and optional `--ccn`, prints JSON, and exits nonzero only when validation fails.

Validate:

1. Manifest version, target CCN, retrieval timestamp, source count, and exact presence of each approved source ID once.
2. Source metadata JSON, dataset identifier, required metadata identity, recorded byte size, and SHA-256.
3. Each page's safe relative path, JSON structure, row count, offset sequence, byte size, and SHA-256; reconcile total rows to manifest and CMS-reported totals when present.
4. Source-specific required API field names based on the live-verified payloads; report additional fields as warnings, not failures.
5. CCN as a six-character string, exact source filter metadata, and record-level facility identity for the three facility sources. The interval reference dataset must remain unfiltered.
6. MDS and claims natural-key uniqueness using `(CCN, measure_code, resident_type, measure_period)`; provider row uniqueness by CCN; exact duplicate rows for all sources. Do not invent a unique interval key.
7. MDS quarter/measure-period structure, claims date-range measure periods, interval start/end dates and ordering, and processing-date syntax. Accept the observed CMS formats without rewriting them.
8. Nonblank score fields must be numeric. Do not impose a generic 0–100 bound across different measure families and do not convert blank scores to zero.

## Implementation task

### Task 1: Implement the offline validator

**Files:**
- Create: `src/snf_quality_intelligence/cms_validation.py`
- Test: `tests/unit/test_cms_validation.py`

**Interfaces:**
- Consumes: completed immutable snapshot directory created by `CMSP0Acquirer.acquire`.
- Produces: `validate_snapshot(snapshot_dir, expected_ccn="525554")` and module CLI `python -m snf_quality_intelligence.cms_validation --snapshot PATH --ccn 525554`.

- [ ] Write passing-fixture and failure-case tests first, including missing fields, extra fields, malformed periods/dates/scores, CCN mismatch, duplicate keys, missing files, hash/size mismatch, offset/row-count mismatch, and path traversal.
- [ ] Run focused tests and confirm new failure tests fail before implementation.
- [ ] Implement only the validator and CLI using standard-library modules.
- [ ] Run focused tests; confirm valid fixtures pass, invalid fixtures fail, and extra schema fields produce warnings.
- [ ] Run validator against the owner-provided snapshot path in Codespaces; preserve the JSON report outside Git with the snapshot.
- [ ] Confirm validator made no changes to the raw snapshot by comparing pre/post manifest and page hashes.
- [ ] Run full tests and Ruff; inspect diff for scope and dependency creep.
- [ ] Commit only the validator module, its tests, and the minimal task/evidence documentation.

## Acceptance criteria

- All four approved P0 sources validate against their actual live API field names.
- Any structural, identity, period, numeric, duplicate-key, or integrity error produces a failed report and nonzero CLI exit.
- Additional fields produce visible warnings; they are never dropped or silently accepted as the expected contract.
- The validator is offline, deterministic, rerunnable, and read-only.
- All raw file hashes remain unchanged after validation.
- Focused tests, full test suite, and Ruff pass.
- No new dependency; no P1/P2 data; no normalization, DuckDB, dashboard, or prediction work.

## Handoff

This is a planning artifact only. Do not implement until the owner approves this plan and authorizes execution.
