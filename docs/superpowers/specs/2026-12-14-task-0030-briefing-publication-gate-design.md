# TASK-0030 — Deterministic Briefing Publication Gate Design

**Status:** Owner-directed implementation scope derived from the approved Phase 8 roadmap  
**Date:** 2026-12-14  
**Selected approach:** Structured, payload-reference-only briefing draft gate  
**Implementation branch:** `phase-0/task-0030-briefing-publication-gate`  
**Base:** `phase-0/task-0028-synthesis-payload` at `c874e235768ddba8a815bfc4c426e515f684db6c`

## 1. Intent

Add a deterministic local publication validator for a future one-page QAPI/clinical leadership briefing. The validator must ensure that every measure, observation, comparison, and citation reference resolves to the validated TASK-0028 synthesis payload. It must reject unsupported values, suppressed or unknown measure references, non-comparable deltas, prohibited causal/compliance/prescriptive language, and statements that contradict payload missingness.

This gate is deliberately being built before TASK-0029's LLM-drafted wording. TASK-0029 requires a separate owner decision before any payload is transmitted to an external LLM/provider. This task makes no provider call and does not transmit data.

## 2. Goals

- Validate a structured briefing draft against one validated `facility_measure_synthesis` payload.
- Bind the draft to the exact payload through a canonical SHA-256 digest.
- Allow only exact measure keys, observation periods, and comparison grains present in the payload.
- Permit a comparison reference only when TASK-0032 reports `comparison_available` and its previous/current/change values are present.
- Derive numeric values, reporting periods, coverage, units, and citations from the payload; do not accept freehand values or citation strings from the draft.
- Require every observation reference to have source-file, archive-hash, and source-row lineage suitable for citation.
- Reject numeric literals in LLM-authored wording so numeric facts can be rendered from the payload only.
- Apply conservative phrase checks for causal assertions, compliance/regulatory determinations, clinical interventions, and unsupported missingness statements.
- Keep the gate deterministic, standard-library-only, local, and fail-closed.
- Keep human review mandatory; the gate is a publication screen, not proof of semantic correctness.

## 3. Non-goals and anti-goals

- No LLM/provider invocation, cloud integration, upload, external transmission, or automated distribution.
- No DuckDB access, SQL, filesystem reads/writes, CMS acquisition, refresh, schema migration, or database mutation.
- No new metric, interpretation, threshold, forecast, risk score, recommendation, or clinical action.
- No manual model-authored numeric values or citations.
- No claims that automated phrase checks can establish complete semantic safety.
- No change to Task 28's payload contract or existing descriptive interpretation behavior.

## 4. Approaches considered

### A. Structured references resolved against the payload — selected

The draft contains only wording plus exact measure/observation/comparison references. The validator checks every reference against the payload, and the future deterministic renderer obtains values, units, coverage, dates, and source lineage directly from the payload. Extra fields are rejected, so a draft cannot smuggle independent metrics or citations into the publication object.

**Trade-off:** The LLM cannot freestyle numerical statements or citations. That is intentional: it drafts language only, while deterministic code owns facts and provenance.

### B. Parse free-form Markdown for numeric and citation claims

A parser could scan arbitrary Markdown for values and citations, but it would have to infer which measure a number belongs to, distinguish dates and IDs from values, and interpret citation syntax. That increases ambiguity and false acceptance risk.

### C. Use a second LLM as an evaluator

A model-based reviewer would introduce nondeterminism and another external data-transfer boundary. It would not meet the requested deterministic pytest publication gate.

**Decision:** Use Approach A. It is the narrowest enforceable contract and preserves the project's deterministic/local-first architecture.

## 5. Structured draft contract

The validator accepts a mapping with exactly these top-level fields:

- `schema_version`: `"1.0"`
- `payload_sha256`: lowercase SHA-256 digest of the canonical payload JSON
- `title`: non-empty authored wording
- `executive_summary`: non-empty authored wording
- `measure_sections`: list of per-measure sections
- `closing_note`: non-empty authored wording

Each measure section contains exactly:

- `measure_key`: `source_family`, `measure_code`, and `resident_type`
- `observation_refs`: exact `grain` + `period_label` references
- `comparison_refs`: exact `grain` references to available comparisons only
- `wording`: non-empty authored wording

The draft does not contain score values, deltas, units, coverage counts, citation strings, source hashes, or source row numbers. A future renderer must derive those from the referenced payload records. Unknown keys are rejected.

## 6. Validation contract

Create `src/snf_quality_intelligence/briefing_publication.py` with:

```python
def compute_payload_sha256(payload: Mapping[str, Any]) -> str: ...

def validate_briefing_draft(
    payload: Mapping[str, Any],
    draft: Mapping[str, Any],
) -> None: ...
```

The validator raises `ValueError` on any publication-blocking condition and returns `None` for a valid draft.

Validation requirements:

1. Require the expected payload type/schema and exact draft schema.
2. Compute canonical JSON SHA-256 using sorted keys, compact separators, UTF-8, and `allow_nan=False`; require an exact digest match.
3. Reject empty, malformed, duplicate, or unknown measure/period/grain references. A measure absent from the payload is rejected; this includes suppressed measures because Task 28 intentionally excludes their identities and records.
4. Require each referenced observation to match exactly one observation in the referenced measure. Require non-empty archive hashes, safe source-file lineage, and source-row references for every cited observation.
5. Require every comparison reference to resolve to exactly one comparison with `status == "comparison_available"` and non-null previous score, current score, and source change. Context-only and withheld comparisons cannot support deltas.
6. Reject unexpected draft keys, including model-authored values or citations.
7. Reject numeric digits in authored wording. Numeric findings, dates, units, coverage, and citations are reserved for deterministic rendering from the payload.
8. Apply conservative case-insensitive checks for causal language, compliance/regulatory determinations, and prescriptive clinical/action language.
9. Check missingness wording against the referenced measure's payload coverage. Reject claims of complete/no-missing data when missing, unavailable, unresolved, or conflicting states exist; reject missing-data claims when all recorded observations are present and resolved.
10. Do not infer that a phrase check proves semantic correctness. Preserve manual human review as a publication requirement.

## 7. Test strategy

Adversarial tests must demonstrate acceptance of a valid reference-only draft and rejection of:

- A measure key absent from the payload (including a suppressed/unknown key).
- Unknown or duplicate observation/comparison references.
- An observation reference without sufficient source lineage.
- A comparison reference with `comparison_withheld` or `context_only` status, or missing numeric comparison fields.
- Extra model-authored values or citation fields.
- Numeric literals in authored wording.
- Causal claims, compliance claims, or clinical recommendations/interventions.
- A false assertion of complete data when payload coverage contains missingness.
- A false assertion of missing data when all records are present and resolved.
- A mismatched payload digest and malformed schema.

Use synthetic payload fixtures only. Do not read or mutate the accepted DuckDB database.

## 8. Constraints

- Python 3.12+, existing project conventions, pytest, Ruff, and standard library only.
- Preserve TASK-0028 and TASK-0032 behavior.
- No new dependencies, provider calls, network access, data acquisition, database writes, releases, deployments, merges, or main-branch promotion.
- Representative DON/QAPI comprehension remains separately deferred and unperformed.

## 9. Acceptance

- Focused and full pytest suites pass.
- Ruff passes.
- `uv lock --check` and `git diff --check` pass.
- GitHub Actions passes on the final feature-branch head.
- Evidence records the tested contract, adversarial cases, exact commit, and any remaining owner gates.
- No PR merge or external transmission is implied.
