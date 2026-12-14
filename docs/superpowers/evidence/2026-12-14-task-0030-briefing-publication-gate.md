# TASK-0030 — Deterministic Briefing Publication Gate

**Status:** Implementation and branch CI verified; local Codespaces gates remain open  
**Branch:** `phase-0/task-0030-briefing-publication-gate`  
**Base:** `c874e235768ddba8a815bfc4c426e515f684db6c` (TASK-0028 synthesis payload)  
**Implementation head:** `a846010b3369d864256a98b55f52770b6e59a928`  
**GitHub Actions:** [Run 49336139860](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49336139860)

## Outcome

Added a pure, deterministic publication validator for a structured leadership-briefing draft. The draft binds to a canonical SHA-256 digest of the TASK-0028 payload and references existing measures, observations, and comparisons only. Quantitative values and provenance remain payload-derived; authored wording cannot supply manual numeric values or citations.

The task was intentionally implemented before TASK-0029 so a deterministic publication gate exists before any LLM-drafted wording is considered. This task does not invoke an LLM or transmit data externally.

## Implementation

- `src/snf_quality_intelligence/briefing_publication.py`
  - `compute_payload_sha256(payload)` creates a canonical JSON SHA-256 digest with sorted keys, compact separators, UTF-8, and non-finite JSON values prohibited.
  - `validate_briefing_draft(payload, draft)` enforces exact draft keys and schema version; rejects digest mismatch, unknown/duplicate measure and observation references, unsupported or ambiguous comparison references, and model-authored fact/citation fields.
  - Reconciles payload aggregate measure/observation counts, per-measure coverage counts, and actual observation rows.
  - Requires observation citation lineage: archive SHA-256 values, source vintages, relative safe source-file paths, and positive source-row references.
  - Rejects non-finite observation/comparison numeric values, malformed comparison records, and deltas unless comparison status is `comparison_available`.
  - Rejects digit-based and common spelled-out numeric claims in authored wording, causal/compliance/prescriptive language, and coverage claims that contradict payload missingness.

- `tests/unit/test_briefing_publication.py`
  - Synthetic payload fixtures only; no production database access.
  - Adversarial cases cover malformed schema/digest, unsupported/duplicate references, missing/unsafe lineage, non-comparable and malformed comparisons, non-finite numbers, numeric wording, prohibited claims, missingness contradictions, invalid field types, and inconsistent aggregate/coverage counts.

## Verification

Final branch-head Actions run `49336139860` completed successfully:
- `uv run pytest`: **432 passed**
- `uv run ruff check .`: **All checks passed**

TDD red phases were recorded before implementation corrections. The green run above is on the final implementation head. No project dependency or lockfile changes were made.

## Scope and safety

- No provider/LLM calls or external data transmission.
- No CMS source acquisition/refresh, production database access or writes, migrations, or accepted DuckDB modifications.
- No new dependencies.
- No automatic distribution, clinical recommendation, compliance determination, forecast, risk score, or autonomous action.
- Manual human review remains mandatory. Phrase checks are conservative lexical controls, not a complete semantic evaluator or proof that a draft is correct.
- No PR was created; no merge to `main`, release, or deployment occurred.

## Remaining gates

1. In Codespaces, run focused tests, full tests, Ruff, `uv lock --check`, and `git diff --check` against the final branch head; confirm clean `git status`.
2. TASK-0028 remains technically open pending local retest of the unrelated Streamlit AppTest timeout documented in its user-supplied terminal evidence. The focused TASK-0028 test, Ruff checks, and accepted DuckDB checksum were verified there; the full local suite reported 367 passed and one dashboard AppTest timeout.
3. The pasted TASK-0028 terminal command appears as `uv lock --checkk`; therefore successful `uv lock --check` execution is not treated as confirmed until rerun with the exact command.
4. Representative DON/QAPI comprehension remains explicitly deferred by the owner.
5. TASK-0029 remains blocked from any external LLM/provider transmission until separate explicit owner approval for that data-sharing boundary. Phase 8 approval does not authorize transmission.
