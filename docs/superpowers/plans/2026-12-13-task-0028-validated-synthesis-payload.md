# TASK-0028 — Validated Synthesis Payload Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a deterministic, pure-Python adapter that validates the existing read-only TASK-0014 inputs and emits a JSON-compatible synthesis payload containing only verified, non-suppressed descriptive facts.

**Architecture:** A single `synthesis_payload.py` module composes the already validated coverage audit, measure explorer, canonical policy document, and TASK-0032 interpretation helper. It performs no SQL or I/O, validates cross-input identity and counts, and projects an explicit allowlist of fields rather than forwarding source dictionaries.

**Tech Stack:** Python 3.12+, standard library (`collections.abc`, `datetime`, `decimal`, `json`, `pathlib`, `typing`), pytest, Ruff. No dependency changes.

**Spec:** `docs/superpowers/specs/2026-12-13-task-0028-validated-synthesis-payload-design.md`

## Global Constraints

- Use public facility-level data only; no PHI, resident-level data, private operational records, secrets, or credentials.
- Target CCN is `525554`; repository owner retains all approval authority.
- The accepted TASK-0014 DuckDB is immutable and read-only; tests use synthetic dictionaries and never write to that database.
- The builder performs no filesystem access, SQL, network operation, logging side effect, clock read, or persistence.
- Only `descriptive_only` measures enter the payload; suppressed measures and all their identifiers, values, metadata, lineage, and counts are excluded.
- Preserve native MDS quarter, MDS annual, MDS four-quarter-window, and claims reporting-period grains.
- Claims reporting periods and MDS rolling windows remain context-only; do not quarterize, calculate sequential deltas, or infer independent samples.
- No prediction, forecast, aggregate score, ranking, alert, traffic-light, threshold, clinical recommendation, causal statement, or compliance determination.
- Preserve source lineage and missingness; never infer unavailable values or provenance.
- Use canonical decimal strings; JSON must serialize with `allow_nan=False`.
- No new dependency, data acquisition, database write, external call, LLM, upload, transmission, publication, release, deployment, merge, or main-branch change.
- Defer the separate representative DON/QAPI comprehension exercise; do not claim it is complete.

## Review Focus

- **Suppressed-measure leakage:** suppressed identifiers or lineage must not survive in nested output or serialized JSON. Test: `test_suppressed_measure_data_is_absent_from_payload_and_json`.
- **Cross-input identity drift:** audit and explorer run IDs, source hashes, processing timestamps, CCN, and counts must agree. Test: `test_rejects_audit_explorer_run_identity_mismatch`.
- **Missingness versus zero:** numeric zero, unavailable, blank, unresolved, and absent observations must remain distinct. Test: `test_preserves_zero_and_unavailable_states_without_conflation`.
- **Unsafe lineage values:** absolute paths and parent traversal must not be exposed. Test: `test_rejects_unsafe_source_file_paths`.
- **Non-JSON values and nondeterminism:** Decimal, date/time, NaN, infinity, or a clock-derived timestamp must not make output unstable or non-serializable. Test: `test_payload_is_deterministic_and_serializes_without_nan`.

---

### Task 1: Establish the pure payload builder and top-level contract

**Files:**
- Create: `src/snf_quality_intelligence/synthesis_payload.py`
- Create: `tests/unit/test_synthesis_payload.py`

**Interfaces:**
- Consumes: audit report returned by `audit_measure_coverage`; explorer data returned by `load_measure_explorer`; policy document returned by `load_measure_deterioration_policy`.
- Produces: `build_synthesis_payload(audit_report: Mapping[str, Any], explorer_data: Mapping[str, Any], policy_document: Mapping[str, Any]) -> dict[str, Any]`.
- Raises: `ValueError` for malformed, inconsistent, unsupported, or unverified input contracts.

- [x] **Step 1: Write synthetic fixture helpers and the first valid-contract test**

  Create small, explicit fixtures for one descriptive-only MDS measure and one suppressed measure. Include audit run metadata, explorer run metadata, canonical policy keys, one or more observation rows, and audit measure summaries. Keep fixtures independent of DuckDB and filesystem reads.

  Add `test_builds_payload_envelope_from_verified_inputs` asserting schema version, payload type, facility identity, stable source snapshot metadata, included counts, and that the result is a newly constructed object.

- [x] **Step 2: Run the focused test to verify RED**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py::test_builds_payload_envelope_from_verified_inputs -q`

  Expected: FAIL because `synthesis_payload.py` and `build_synthesis_payload` do not yet exist.

- [x] **Step 3: Implement the public function and top-level validation**

  Add the public function and small private validators for mapping shape, required text, exact CCN, passed read-only audit status, database SHA equality, passed source-run status, upstream SHA equality, and timezone-aware source processing timestamp. Validate explorer metadata against audit run ID, processing timestamp, CCN, validation status, source-table invariance, and source hash.

  Do not add loaders or I/O to the module. Do not emit database path or audit wall-clock timestamp.

- [x] **Step 4: Run the focused test to verify GREEN**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py::test_builds_payload_envelope_from_verified_inputs -q`

  Expected: PASS.

- [x] **Step 5: Commit the task slice**

  ```bash
  git add -- src/snf_quality_intelligence/synthesis_payload.py tests/unit/test_synthesis_payload.py
  git commit -m "feat: add validated synthesis payload envelope"
  ```

### Task 2: Validate policy membership, suppress excluded measures, and project observations

**Files:**
- Modify: `src/snf_quality_intelligence/synthesis_payload.py`
- Modify: `tests/unit/test_synthesis_payload.py`

**Interfaces:**
- Consumes: Task 1 public builder and synthetic fixture helpers.
- Produces: sorted `measures` records, each with `identity`, `source_score_direction`, `coverage`, `observations`, `comparisons`, and `limitations`.

- [x] **Step 1: Write failing policy, leakage, and observation-projection tests**

  Add tests asserting:
  - canonical policy and audit measure key sets match exactly, with no duplicate `(source_family, measure_code, resident_type)` keys;
  - unmapped audit observation keys fail closed;
  - only `descriptive_only` records are emitted;
  - suppressed code, label, policy reasons, source values, source files, hashes, and identifiers are absent from both the returned structure and `json.dumps(payload)`;
  - observation projection preserves grain, ISO period dates, specification metadata, resolution/value/duplicate/conflict/footnote states, correct source value basis, and all supported lineage arrays;
  - unsafe absolute and parent-traversal source-file paths are rejected.

  Use exact test names from the Review Focus section where applicable; add `test_rejects_duplicate_or_mismatched_policy_keys`, `test_rejects_unmapped_observation_keys`, and `test_projects_source_lineage_and_value_states`.

- [x] **Step 2: Run the new focused tests to verify RED**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py -q`

  Expected: new assertions fail because projection and suppression enforcement are not implemented.

- [x] **Step 3: Implement policy validation and explicit observation projection**

  Add canonical key validation, exact policy/audit-set reconciliation, observation-to-policy membership validation, supported family/grain validation, and hard failure for non-empty unmapped keys or unsupported dispositions.

  Build the output from explicit allowlists only. Never copy an audit measure record, a policy entry, or an explorer row wholesale. For MDS use `canonical_score`; for claims use `canonical_adjusted_score` with basis `risk_adjusted_source_score`. Convert finite values to canonical decimal strings; preserve a valid numeric zero. Keep unavailable or invalid values non-displayable with `decimal: null`.

  Preserve source version IDs, vintages, archive hashes, safe source filenames, row numbers, overlap labels, footnotes, duplicates, conflicts, and quarter value state. Normalize dates to ISO-8601 or null where the source explicitly lacks them. Sort measures, observations, and set-like lineage arrays deterministically.

- [x] **Step 4: Run the focused tests to verify GREEN**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py -q`

  Expected: policy validation, leakage, and observation-projection tests PASS.

- [x] **Step 5: Commit the task slice**

  ```bash
  git add -- src/snf_quality_intelligence/synthesis_payload.py tests/unit/test_synthesis_payload.py
  git commit -m "feat: project non-suppressed synthesis observations"
  ```

### Task 3: Cross-check coverage and add bounded descriptive comparisons

**Files:**
- Modify: `src/snf_quality_intelligence/synthesis_payload.py`
- Modify: `tests/unit/test_synthesis_payload.py`

**Interfaces:**
- Consumes: projected observations from Task 2 and `build_descriptive_interpretation` from `measure_interpretation.py`.
- Produces: verified per-measure coverage counts and comparisons keyed by native observation grain.

- [x] **Step 1: Write failing coverage and comparison tests**

  Add:
  - `test_recomputes_and_cross_checks_audit_coverage_counts` — compare total, by-grain, resolution, and value-state counts with the audit record; mismatch raises `ValueError`.
  - `test_includes_no_observation_measure_without_inventing_zero` — a non-suppressed policy measure with zero rows remains explicit with `no_observations`, zero count, and empty arrays.
  - `test_projects_quarterly_and_annual_interpretations` — valid MDS quarterly and consecutive annual examples retain helper status, periods, values, change, unit, direction basis, message, and limitation.
  - `test_rolling_and_claims_grains_are_context_only` — no change or previous/current numeric pair appears.
  - `test_withheld_comparison_contains_no_numeric_delta` — gaps, boundary changes, footnotes, duplicates, and unresolvable rows do not yield a delta.
  - `test_preserves_zero_and_unavailable_states_without_conflation`.

- [x] **Step 2: Run the new focused tests to verify RED**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py -q`

  Expected: new coverage/comparison assertions fail because the builder does not yet derive these sections.

- [x] **Step 3: Implement coverage reconciliation and helper projection**

  Recompute per-measure observation totals and counts by grain, resolution status, and value state from explorer rows; require exact agreement with audit summaries. Add grain-level counts for total, resolved, displayable, footnoted, and specification-boundary-crossing observations.

  Call `build_descriptive_interpretation` for each present native grain using only that measure's rows and exact canonical policy record. Project its output to the approved comparison allowlist. Keep rolling-window and claims results context-only. Convert Decimal values to canonical strings and do not expose thresholds or forecast dispositions.

- [x] **Step 4: Run the focused tests to verify GREEN**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py -q`

  Expected: coverage and descriptive-comparison tests PASS.

- [x] **Step 5: Commit the task slice**

  ```bash
  git add -- src/snf_quality_intelligence/synthesis_payload.py tests/unit/test_synthesis_payload.py
  git commit -m "feat: add grounded coverage and comparison payload"
  ```

### Task 4: Complete adversarial validation, serialization, and deterministic verification

**Files:**
- Modify: `src/snf_quality_intelligence/synthesis_payload.py`
- Modify: `tests/unit/test_synthesis_payload.py`

**Interfaces:**
- Consumes: complete Task 3 builder.
- Produces: stable JSON-compatible payload or a `ValueError` before returning output.

- [ ] **Step 1: Write the remaining fail-closed and serialization tests**

  Cover failed audit status, non-read-only audit, unequal/empty hashes, mismatched source run IDs, timestamps, CCNs, source hashes, and observation counts, duplicate policy/audit keys, unsupported disposition or grain, wrong observation CCN, observation key mismatch, malformed lineage JSON-like structures, boolean/non-finite/malformed numeric scores, invalid dates, and non-timezone-aware processing timestamps.

  Add `test_payload_is_deterministic_and_serializes_without_nan` to call the builder twice with identical input dictionaries, assert deep equality, and serialize with `json.dumps(payload, sort_keys=True, allow_nan=False)`. Assert no absolute DB path, wall-clock audit timestamp, forecast/threshold fields, suppressed metadata, or forbidden claims occur in output.

- [ ] **Step 2: Run the adversarial tests to verify RED**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py -q`

  Expected: any uncovered contract violation produces a failing assertion until its validator is implemented.

- [ ] **Step 3: Finish minimal validators and canonical formatting**

  Enforce the approved schema and exact input contracts. Use standard-library date/time parsing and Decimal normalization. Reject unsupported or unsafe lineage values rather than coercing them. Ensure output consists only of JSON-compatible primitives and that identical inputs produce identical dictionaries.

- [ ] **Step 4: Run the focused test suite to verify GREEN**

  Run: `uv run pytest tests/unit/test_synthesis_payload.py -q`

  Expected: all synthesis-payload tests PASS.

- [ ] **Step 5: Simplify only the new module without changing behavior**

  Review the new code against Ponytail principles: one responsibility, few helpers, no redundant abstraction, no new dependencies, no unrelated refactors. Keep the existing behavior fixed by tests.

- [ ] **Step 6: Commit the task slice**

  ```bash
  git add -- src/snf_quality_intelligence/synthesis_payload.py tests/unit/test_synthesis_payload.py
  git commit -m "test: enforce synthesis payload safety and determinism"
  ```

### Task 5: Repository verification and evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-13-task-0028-validated-synthesis-payload.md`
- Modify: `README.md`
- Modify: `tasks/plan.md`
- Modify: `tasks/todo.md`

**Interfaces:**
- Consumes: completed and tested payload builder plus exact command results.
- Produces: task evidence and synchronized roadmap/checklist status. Do not change the canonical policy or accepted database.

- [ ] **Step 1: Run focused and full verification**

  Run:
  - `uv run pytest tests/unit/test_synthesis_payload.py -q`
  - `uv run pytest`
  - `uv run ruff check src/snf_quality_intelligence/synthesis_payload.py tests/unit/test_synthesis_payload.py`
  - `uv run ruff check .`
  - `uv lock --check`
  - `git diff --check`

  Expected: all tests, lint, lock, and whitespace checks pass. Record actual counts and outputs; do not infer success from previous CI.

- [ ] **Step 2: Verify the accepted database is unchanged**

  Use the established accepted TASK-0014 path and expected SHA-256 `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. Verify the exact hash before/after any local validation that opens it. The new unit tests themselves must not require the external database.

- [ ] **Step 3: Record evidence and synchronize task status**

  Record branch/head, source database hash evidence, test/lint/lock/diff commands, payload contract summary, explicit no-transmission/no-LLM/no-write boundaries, and remaining owner decisions. Mark TASK-0028 technically complete only when all acceptance criteria are evidenced.

  Keep the representative DON/QAPI comprehension exercise explicitly deferred and unperformed. Do not close or mark TASK-0014B/TASK-0032 fully accepted on its behalf.

- [ ] **Step 4: Commit documentation separately**

  ```bash
  git add -- README.md tasks/plan.md tasks/todo.md docs/superpowers/evidence/2026-12-13-task-0028-validated-synthesis-payload.md
  git commit -m "docs: record TASK-0028 synthesis payload evidence"
  ```

- [ ] **Step 5: Verify final branch state**

  Run: `git status --short --branch`

  Expected: clean working tree on `phase-0/task-0028-synthesis-payload`. No PR merge, main-branch update, release, or deployment.

---
