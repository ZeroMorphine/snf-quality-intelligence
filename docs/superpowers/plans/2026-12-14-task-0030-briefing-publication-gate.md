# TASK-0030 Briefing Publication Gate Implementation Plan

> **For agentic workers:** Use the native GitHub branch workflow and implement this plan task-by-task with Superpowers TDD. Each task is an independently reviewable commit.

**Goal:** Add a deterministic, local validator that permits a leadership-briefing draft to reference only facts and comparisons present in the validated TASK-0028 payload.

**Architecture:** A pure standard-library module validates a strict structured draft against the payload. Draft wording contains no numeric facts or manual citations; all quantitative content and provenance remain payload-derived. No provider is invoked.

**Tech Stack:** Python 3.12+, pytest, Ruff, standard library.

**Spec:** `docs/superpowers/specs/2026-12-14-task-0030-briefing-publication-gate-design.md`

## Global Constraints

- Use public facility-level data only; synthetic fixtures for tests.
- Keep the application local-first and small; no new dependencies.
- No LLM/provider calls, external transmission, CMS acquisition, DuckDB reads/writes, migrations, deployment, release, or merge.
- Do not weaken existing tests or CI thresholds.
- Preserve human decision authority and manual publication review.

## Review Focus

- Payload contains multiple source grains with duplicate period labels: references must remain scoped by measure and grain.
- A measure has no observations: allow only an empty observation-ref list for a payload coverage state of `no_observations`.
- A reference has source values but incomplete lineage: reject it as uncitable.
- Comparison has a message but no exact numeric fields: reject it as a numeric comparison reference.
- Missingness appears under more than one coverage dimension: treat any non-present value state or non-resolved resolution state as missingness.

---

### Task 1: Define the adversarial contract tests

**Files:**
- Create: `tests/unit/test_briefing_publication.py`

**Interfaces:**
- Consumes the TASK-0028 payload shape (`facility_measure_synthesis`, per-measure identity/coverage/observations/comparisons/source_lineage).
- Produces expected behavior for `compute_payload_sha256` and `validate_briefing_draft`.

- [ ] Write tests for canonical payload digest and a valid reference-only briefing draft.
- [ ] Add rejection tests for absent measure keys, duplicate/unknown observation refs, and missing citation lineage.
- [ ] Add rejection tests for non-comparable comparisons and draft extra fields that attempt to supply values or citations.
- [ ] Add rejection tests for numeric wording, causal/compliance/prescriptive language, and missingness contradictions.
- [ ] Run: `uv run pytest tests/unit/test_briefing_publication.py -q`
- [ ] Expected before implementation: fail because the module/functions are not present.

### Task 2: Implement the pure publication validator

**Files:**
- Create: `src/snf_quality_intelligence/briefing_publication.py`
- Test: `tests/unit/test_briefing_publication.py`

**Interfaces:**
- `compute_payload_sha256(payload: Mapping[str, Any]) -> str`
- `validate_briefing_draft(payload: Mapping[str, Any], draft: Mapping[str, Any]) -> None`

- [ ] Implement canonical JSON SHA-256 with strict JSON serialization.
- [ ] Validate exact root/section keys, schema versions, digest, text fields, and unique measure keys.
- [ ] Resolve observation references within their exact measure; require display status and source lineage to be internally consistent.
- [ ] Resolve comparison references only when the payload status is `comparison_available` and all three numeric fields are non-null.
- [ ] Reject model-authored values/citations through strict key allowlists and numeric-token checks.
- [ ] Add conservative phrase and coverage-aware missingness checks.
- [ ] Run focused tests and verify the contract tests pass.

### Task 3: Ponytail simplification and regression verification

**Files:**
- Review: `src/snf_quality_intelligence/briefing_publication.py`
- Test: `tests/unit/test_briefing_publication.py`

- [ ] Remove only demonstrably redundant helpers/branches; preserve exact behavior and error behavior.
- [ ] Run: `uv run pytest tests/unit/test_briefing_publication.py -q`
- [ ] Run: `uv run ruff check src/snf_quality_intelligence/briefing_publication.py tests/unit/test_briefing_publication.py`

### Task 4: Full verification and evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-14-task-0030-briefing-publication-gate.md`
- Modify: `tasks/plan.md`
- Modify: `tasks/todo.md`
- Modify: `README.md` (only the Phase 8 status line/section, keeping the readme aligned)

- [ ] Run: `uv run pytest`
- [ ] Run: `uv run ruff check .`
- [ ] Run: `uv lock --check`
- [ ] Run: `git diff --check`
- [ ] Record exact commit SHA, GitHub Actions run, test count, and the TASK-0028 local AppTest timeout as unresolved if it has not been retested.
- [ ] Keep TASK-0029 explicitly blocked on separate owner approval for provider/data transmission.
- [ ] Commit the evidence and roadmap sync separately from implementation.

