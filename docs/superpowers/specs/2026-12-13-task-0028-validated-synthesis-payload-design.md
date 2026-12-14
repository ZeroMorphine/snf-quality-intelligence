# TASK-0028 — Validated Synthesis Payload Design

**Status:** Proposed for owner design approval  
**Date:** 2026-12-13  
**Selected approach:** A — thin, deterministic Python payload adapter  
**Implementation branch:** `phase-0/task-0028-synthesis-payload`  
**Base:** `phase-0/task-0032-descriptive-interpretation`

## 1. Intent

TASK-0028 defines a strictly validated, JSON-serializable, in-memory synthesis payload for the Bethel Home — Miravida Living facility-level quality analytics prototype (CCN `525554`). The payload will provide a later briefing workflow with traceable descriptive facts: measure identity, native reporting periods, displayed source values, source lineage, coverage/missingness, specification context, comparability status, and explicit limitations.

The payload is a bounded handoff between the existing deterministic analytics and a future optional synthesis layer. It is not itself a briefing, a prediction, a facility rating, or a decision.

## 2. Goals

- Reuse the existing validated, read-only TASK-0014 audit and measure-explorer outputs.
- Reuse the canonical TASK-0020 measure policy and TASK-0032 descriptive interpretation.
- Include only verified, non-suppressed measure content.
- Preserve native MDS quarterly, MDS annual, MDS four-quarter-window, and claims reporting-period grains without combining them.
- Retain sufficient source lineage to trace each included observation to source vintages, archive hashes, source files, row numbers, and source-version identifiers.
- Represent missingness, resolution, duplicate/conflict, footnote, and specification-boundary states explicitly.
- Carry source processing time and stable source snapshot identity without introducing a wall-clock timestamp that makes identical inputs produce different payloads.
- Fail closed when input contracts disagree or required validation evidence is absent.
- Produce a JSON-compatible object using standard-library types and no new dependency.

## 3. Non-goals and anti-goals

- No forecast, prediction, risk score, rank, alert, traffic-light status, severity category, clinical recommendation, causal statement, or compliance determination.
- No aggregate facility score and no cross-measure composite.
- No threshold inference, threshold approval, minimum-history selection, forecast eligibility change, or chronological model evaluation.
- No new CMS acquisition, data refresh, DuckDB query path, schema, migration, write, or persistence.
- No LLM/provider/model call, prompt creation, upload, data transmission, publication, or automatic distribution.
- No changes to the dashboard or end-user briefing. Those are separate roadmap tasks.
- No representative DON/QAPI comprehension exercise in this task. The owner has chosen to defer that exercise; it remains unperformed and is not represented as complete.

## 4. Approaches considered

### A. Thin payload adapter — selected

Add one pure Python module that accepts the outputs of the existing read-only coverage audit, explorer loader, and canonical policy loader, validates their agreement, then projects only allowed fields into a stable payload. It calls the existing TASK-0032 interpretation function for each observed native grain that supports interpretation. It performs no SQL or file I/O.

**Trade-off:** The adapter must carefully validate and project overlapping loader outputs. In return, source querying, schema validation, and interpretation logic remain owned by their current modules.

### B. Extend the coverage audit to emit the payload

This would keep the number of modules low, but it would mix the audit's responsibility (coverage and integrity reporting) with a second consumer-specific output contract. It also increases the chance that the full audit report—including internal paths and policy records that must not reach synthesis—will be passed through accidentally.

### C. Add a separate DuckDB query/loader

This would give the payload a purpose-built query contract, but would duplicate schema, metadata, integrity, and lineage extraction already performed by the two validated readers. It creates another source of truth and a drift risk.

**Decision:** Approach A is approved by the owner. It is the smallest change that preserves current responsibility boundaries and avoids duplicated SQL.

## 5. Existing contracts to compose

The implementation must build on these existing modules without changing their behavior:

- `measure_coverage_audit.audit_measure_coverage(database_path, config_dir=None)` validates the accepted TASK-0014 derivative in read-only mode, verifies its SHA-256 is unchanged during the audit, checks the run metadata and source invariance, checks row counts, and returns per-measure coverage summaries. Its report also contains an absolute database path, a wall-clock audit timestamp, and records for every configured measure, including measures that must not enter the payload. **The report must never be passed through wholesale.**
- `measure_explorer_data.load_measure_explorer(database_path, ccn=TARGET_CCN)` validates the expected trend tables and run metadata, opens DuckDB read-only, and returns canonical observations with period, specification, status, value, overlap, and source-lineage fields.
- `measure_eligibility.load_measure_deterioration_policy()` validates the canonical measure policy against the source crosswalk. The builder receives this already-loaded policy document; it does not read configuration files.
- `measure_interpretation.build_descriptive_interpretation(observations, policy, observation_grain)` provides TASK-0032's existing fail-closed interpretation for MDS quarter and annual periods, while returning context-only status for rolling-window and claims grains.

The caller loads the three existing inputs and passes them to the new pure builder. TASK-0028 does not create a second database reader.

## 6. Public interface

Create:

`src/snf_quality_intelligence/synthesis_payload.py`

with one public entry point:

```python
def build_synthesis_payload(
    audit_report: Mapping[str, Any],
    explorer_data: Mapping[str, Any],
    policy_document: Mapping[str, Any],
) -> dict[str, Any]:
    ...
```

Raise `ValueError` when any required contract or cross-input check fails. The function is pure with respect to external state: it performs no filesystem access, SQL, network operation, clock read, logging side effect, or file write. It returns a newly constructed dictionary and does not mutate any input.

Use standard-library typing, `Decimal`, and JSON-compatible primitives. Do not add Pydantic models or another dependency for this contract.

## 7. Input validation and fail-closed rules

Before constructing any output:

1. Require `audit_status == "passed"`, `audit_mode == "read_only"`, the exact target CCN, `database.read_only is True`, `database.unchanged is True`, and equal non-empty `database.sha256_before` / `database.sha256_after` values.
2. Require the source-run validation status to be `passed`, `source_tables_unchanged is True`, and matching non-empty upstream source hashes before and after.
3. Require explorer run metadata to match the audit's run ID, processing timestamp, validation status, target CCN, upstream source hashes, source-table invariance, and target-facility observation count. Require the count of explorer observations to match the audit source-run observation count.
4. Require the policy and audit measure sets to match exactly, with no duplicate canonical keys. A key is the exact tuple `(source_family, measure_code, resident_type)`.
5. Require the audit's unmapped-observation-key list to be empty. Any unrecognized observation key is a hard error; it is not silently discarded.
6. Require every explorer observation to match one exact policy key and the target CCN. Reject unsupported source-family/grain combinations.
7. Require each audit measure's disposition and key to match the canonical policy entry. Only `descriptive_only` and `suppressed` are currently recognized input dispositions. Reject `eligible`, unknown, or malformed dispositions until a separately reviewed contract explicitly handles them.
8. For each included measure, cross-check the audit observation total, grain counts, resolution counts, and value-state counts against counts recomputed from that measure's explorer observations. Any mismatch fails closed.
9. Require included measure identity (label, resident type, source family, code, and unit) to agree with the policy/crosswalk metadata. Do not infer missing identity or silently substitute values.
10. Validate numeric source values as finite decimals and reject booleans, NaN, infinity, malformed values, or unsupported numeric types. Preserve valid numeric values and arithmetic as canonical decimal strings in the payload. Normalize period dates to ISO-8601 dates and require the source processing timestamp to be timezone-aware before normalizing it to UTC.
11. Validate lineage arrays as JSON-compatible values of the expected shape. Preserve source identifiers exactly; do not invent missing archive hashes, source files, row numbers, or source versions.

The builder may inspect the full policy/audit key sets to establish consistency, but it must construct output only from non-suppressed policy entries. Suppressed measure codes, labels, reasons, values, source lineage, and counts must not be copied, summarized, or emitted. Do not emit a suppressed-measure count or an aggregate that includes suppressed observations.

## 8. Payload contract

The output is a JSON-compatible object with schema version `1.0`. The shape below is normative; optional source values may be `null` where the underlying source explicitly lacks them.

```json
{
  "schema_version": "1.0",
  "payload_type": "facility_measure_synthesis",
  "facility": {
    "ccn": "525554",
    "name": "Bethel Home — Miravida Living"
  },
  "source_snapshot": {
    "task_0014_run_id": "<validated run id>",
    "processed_at_utc": "<source run created_at_utc>",
    "validation_status": "passed",
    "read_only": true,
    "source_tables_unchanged": true,
    "accepted_derivative_sha256": "<verified DuckDB file SHA-256>",
    "upstream_source_sha256": "<validated upstream source hash>"
  },
  "included_measure_count": 17,
  "included_observation_count": 0,
  "measures": [
    {
      "identity": {
        "source_family": "mds",
        "measure_code": "401",
        "label": "<canonical policy label>",
        "resident_type": "Long Stay",
        "value_unit": "percentage",
        "specification_reference": "<canonical reference>",
        "specification_version": "<canonical version>"
      },
      "source_score_direction": {
        "status": "approved",
        "value": "higher_is_worse",
        "basis": "<owner-approved source-score rationale>"
      },
      "coverage": {
        "state": "observations_present",
        "observation_count": 0,
        "by_grain": {},
        "by_resolution_status": {},
        "by_value_state": {}
      },
      "observations": [],
      "comparisons": [],
      "limitations": [
        "Descriptive source-score movement is not a meaningful-change determination, forecast, or clinical conclusion."
      ]
    }
  ]
}
```

The numeric counts and measure rows above illustrate field types and shape; implementation values come only from validated inputs. `included_observation_count` is computed from included non-suppressed observations only. It must not use the full source-run count because that may include measures excluded from the payload.

### 8.1 Observation projection

Each observation is projected to the following fields and no unrestricted source row is copied:

- `grain`
- `period`: source period label, start date, and end date
- `specification`: reference, version, segment, and boundary status
- `quality`: resolution status, value state, occurrence count, within-publication-duplicate flag, cross-publication-conflict flag, and source footnote
- `value`: display status, canonical decimal string or `null`, unit, and value basis
- `source_lineage`: source-version identifiers, source vintages, archive hashes, source filenames, and source row numbers
- `overlapping_period_labels`: exact overlap references where present

For MDS, the displayed source value is `canonical_score`. For claims, it is `canonical_adjusted_score`, explicitly labeled as a risk-adjusted source score. Do not substitute observed/expected components or combine different fields. Keep a finite value visible when its source row is resolved and present even if it is footnoted, but preserve the footnote and ensure TASK-0032 comparison logic withholds a footnoted comparison. A value is not displayable when its row is unresolved, not present, or does not contain a finite numeric score.

### 8.2 Coverage and missingness

For each included measure, derive coverage from its explorer rows and cross-check against the audit's per-measure summary. Preserve native-grain counts, resolution-state counts, and value-state counts. Include per-grain counts with these exact keys: `observation_count`, `resolved_count`, `displayable_value_count`, `footnoted_observation_count`, and `specification_boundary_crossing_count`. `coverage.state` is exactly `observations_present` or `no_observations`.

A measure with no observations remains present in the payload with `coverage.state == "no_observations"`, zero included observations, and empty observation/comparison arrays. Do not express unavailable, blank, unresolved, zero, or absent states as one another.

### 8.3 Comparability and interpretation

For each native grain with observations, invoke TASK-0032's existing `build_descriptive_interpretation` and project its result to this exact shape:

```json
{
  "grain": "mds_quarter",
  "status": "comparison_available",
  "message": "<helper message>",
  "previous_period": "2026Q1",
  "current_period": "2026Q2",
  "previous_score": "11.8",
  "current_score": "12.3",
  "source_change": "0.5",
  "change_unit": "percentage_points",
  "direction_basis": "<owner-approved direction rationale>",
  "limitation": "<helper limitation>"
}
```

The allowed status values are `comparison_available`, `comparison_withheld`, and `context_only`. MDS quarterly and annual grains may return `comparison_available` or `comparison_withheld`. MDS rolling four-quarter windows and claims reporting periods remain `context_only`; do not calculate deltas, quarterize claims periods, or treat overlapping claims windows as independent. Preserve previous/current period labels, finite source scores, arithmetic source change, difference unit, owner-approved source-score direction basis, status, message, and limitation only when returned by the existing helper. Convert all Decimal values to canonical decimal strings. A withheld or context-only result must contain no numeric change or fabricated current/previous pair.

A positive or negative source-score movement is descriptive arithmetic, not statistical significance or proof of clinically meaningful deterioration. No numeric threshold is currently approved. The payload must not include threshold or forecast-eligibility fields.

### 8.4 Snapshot metadata and determinism

Include the stable TASK-0014 run ID, source-run `created_at_utc` as `processed_at_utc`, verified accepted-derivative file SHA-256, upstream source hash, read-only status, and invariance status.

Exclude:
- the absolute DuckDB path;
- the audit report's `created_at_utc` wall-clock timestamp;
- current time, random identifiers, or environment-specific values;
- full raw audit reports, policy records, or database rows.

Sort measures by canonical policy key and observations by native grain, period start, period end, and period label. Sort set-like lineage arrays deterministically while preserving exact source values. Reject absolute source-file paths and parent-directory traversal in lineage filenames; the payload may contain safe source filenames or relative source paths, but never local machine paths. Identical validated inputs must produce equal payload dictionaries. The object must serialize with `json.dumps(..., sort_keys=True, allow_nan=False)` without custom encoders.

## 9. Limitations carried in every measure

The payload must state, at minimum, that:

- values and comparisons are descriptive public facility-level source data;
- source-score direction is the owner-approved mapping, not a CMS star-rating interpretation;
- movement is not a clinical threshold or statistically meaningful change;
- context-only grains do not support period-to-period change;
- no forecast, causal explanation, clinical prescription, compliance determination, or operational action is produced.

Do not claim that the facility is compliant, noncompliant, improving, deteriorating overall, high-risk, or low-risk.

## 10. Files and boundaries

Expected TASK-0028 implementation files:

- Create `src/snf_quality_intelligence/synthesis_payload.py` — pure validator/projector.
- Create `tests/unit/test_synthesis_payload.py` — synthetic input contract and leakage tests.
- Create an implementation plan after this design is approved.

No changes are planned to the accepted DuckDB, loader SQL, source archives, policy configuration, dashboard, `pyproject.toml`, lockfile, app pages, or external services. No output file is written by the builder. Documentation updates to the task checklist/roadmap and task evidence occur only after implementation and verification.

## 11. Verification and acceptance criteria

The task is acceptable when:

1. A valid synthetic input set produces the documented JSON-compatible payload and is deterministic across repeated calls.
2. Only non-suppressed measure keys and observations appear in the payload, including after serialization; tests assert that known suppressed identifiers and their lineage do not appear.
3. Input disagreements, duplicate/missing keys, unmapped observations, invalid disposition, failed audit, non-read-only state, hash mismatch, metadata mismatch, count mismatch, unsupported grain, malformed lineage, and non-finite numeric values fail closed.
4. No-observation measures are explicit and do not produce invented zero values.
5. Each native grain remains separate; claims and rolling windows remain context-only; MDS comparison rules are delegated to TASK-0032.
6. Footnotes, duplicate/conflict status, missingness, specification boundaries, overlap labels, and source lineage survive projection.
7. The output contains no absolute database path, audit wall-clock timestamp, suppressed-measure metadata, forecasts, thresholds, recommendations, or compliance/causal claims.
8. Payload serialization succeeds with `json.dumps(..., sort_keys=True, allow_nan=False)`; it contains no `Decimal`, `datetime`, NaN, infinity, or other non-JSON values.
9. Unit tests use synthetic fixtures and do not modify the accepted DuckDB. Full repository tests and Ruff pass; `uv lock --check` and `git diff --check` are run and reported.
10. No external call, LLM, database write, acquisition, persistence, transmission, publication, deployment, merge, or release occurs.

The separate representative DON/QAPI comprehension exercise remains deferred by owner decision and must not be reported as complete.

## 12. Builder decisions left open

These are implementation details and may be resolved conservatively without changing the contract:

- exact internal helper names and error-message wording;
- whether date-like database values are already ISO strings or require standard-library normalization;
- canonical decimal formatting implementation, provided it is non-exponent, exact, finite, and deterministic;
- fixture organization, following existing unit-test conventions.

No unresolved owner decision is required to plan or implement this design.
