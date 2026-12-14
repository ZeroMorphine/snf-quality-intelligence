# TASK-0029 — OpenAI Leadership Briefing Evidence

**Date:** 2026-12-14  
**Branch:** `phase-0/task-0029-openai-leadership-briefing`  
**Base:** `9527d32776817053fa481be1a91058e3c8a2fd1f` (`phase-0/task-0030-briefing-publication-gate`)  
**Lockfile commit:** `e554854a18111d25d2f5c28e721d023e974585b2` (`build: lock optional OpenAI SDK`)  
**Latest branch head verified by CI:** `6c9b963e261003dbb1aff48a16f3187737569324`  
**Latest CI run:** [49358081252](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49358081252)

## Scope and authorization

The owner approved sending only a minimized projection of the validated public facility-level TASK-0028 synthesis payload to OpenAI for wording-only drafting. The initial owner-run CLI attempt stopped during local synthesis-payload construction, before the OpenAI client was called. **No live OpenAI request or external payload transmission has occurred.** The integration is not enabled in CI and no API key is stored in the repository.

The provider receives facility identity, the canonical payload digest, included measure identity, owner-approved source-score direction, coverage/missingness, observation period/grain/specification/quality/value, descriptive comparison facts, and existing limitations. It does not receive raw CMS archives, DuckDB files, source-lineage hashes, source file paths, source row numbers, run IDs, or database metadata.

OpenAI's API data is not used for model training by default. Standard abuse-monitoring logs may retain prompts and responses for up to 30 days; `store=False` does not mean zero retention.

## Implementation

- `src/snf_quality_intelligence/briefing_drafting.py`: strict Structured Outputs schema, allowlisted provider projection, lazy optional SDK client, 30-second timeout, zero SDK retries, `store=False`, refusal/incomplete/malformed-response handling, TASK-0030 validation, exact measure/observation/comparison reference coverage, deterministic renderer, plain-text sanitization, and a fail-closed guard against model-authored rankings/prioritization.
- `src/snf_quality_intelligence/synthesis_payload.py`: corrected the TASK-0014 source-row contract to retain each `filename`, `vintage`, and `row_number` together. The row filename must match the observation's validated source-file lineage.
- `src/snf_quality_intelligence/briefing_publication.py`: publication validation now requires the filename on each row reference and verifies that it belongs to the source-file set and that the vintage/row number remain valid.
- `scripts/draft_leadership_briefing.py`: local orchestration through the existing read-only coverage audit, Explorer loader, policy loader, and synthesis payload builder. Output paths must be outside the repository and cannot overwrite the source database or an existing file.
- `pyproject.toml`: optional `llm` extra with `openai>=2.0,<3.0`; default project dependencies remain unchanged.
- Tests cover source filename/vintage/row association, rejection of row filenames absent from source-file lineage, provider projection exclusions, schema/provider behavior, refusal/error handling, digest/coverage validation, deterministic rendering, markup neutralization, CLI orchestration, and output-path safety.

The Markdown renderer prints each source row with its originating filename and vintage. The row-level lineage remains local and is not included in the provider projection.

## Verification observed

| Check | Result |
|---|---|
| Full GitHub Actions pytest suite | **451 passed** |
| Ruff | **All checks passed** |
| Codespaces `uv lock` / `uv lock --check` | Passed; lockfile was already committed, so no additional lockfile commit was needed |
| Provider network requests in CI | None; fake clients only |
| Owner CLI smoke attempt | Stopped during local lineage validation before provider invocation; no external transmission |
| API key in repository | None |
| Production database mutation | None |
| Automatic distribution or operational action | None |

The final CI run is attached to branch head `6c9b963e261003dbb1aff48a16f3187737569324`. The test-first regression commit reproduced the source-row contract mismatch; the implementation and follow-up validation-message correction then passed the full suite and Ruff.

## Outstanding verification

- Pull the latest branch head into the owner's Codespaces checkout before retrying the CLI.
- Run `git diff --check` after updating the checkout. The connected GitHub editing session cannot inspect the owner's local working-tree state.
- Rerun the CLI against the same accepted TASK-0014 database SHA-256, `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. A successful live request is still pending; do not substitute a different database.
- Review the complete Markdown output manually before any use. The deterministic validator checks structure, digest, references, numeric claims, missingness contradictions, causal/compliance/prescriptive language, and ranking language. It cannot prove semantic entailment of every generated sentence.
- Representative DON/QAPI comprehension remains deferred; this implementation does not claim that review has occurred.
- TASK-0031 audit/versioning and human approval recording remain separate work.

The Markdown renderer preserves every included observation and complete source lineage; it does not enforce a one-page print layout or omit facts to force one.

## Local invocation

```bash
PYTHONPATH=src uv run --extra llm python scripts/draft_leadership_briefing.py --database PATH
```

To save instead of printing, add `--output PATH` where the destination is outside the repository and does not already exist. Optionally select a model with `--model MODEL`; otherwise `SNF_SYNTHESIS_MODEL` or the configured default is used.
