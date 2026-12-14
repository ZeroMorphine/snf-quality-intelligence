# TASK-0029 — OpenAI Leadership Briefing Evidence

**Date:** 2026-12-14  
**Branch:** `phase-0/task-0029-openai-leadership-briefing`  
**Base:** `9527d32776817053fa481be1a91058e3c8a2fd1f` (`phase-0/task-0030-briefing-publication-gate`)  
**Implementation head verified by CI:** `3dabbd50477b6d9393e656ac6ba90af1f3411b1d`  
**Documentation/evidence head verified by CI:** `589ab8690c3867afbaa947a32e38ec3dfd9f364d`  
**Latest CI run:** [49351291781](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49351291781)

## Scope and authorization

The owner approved sending only a minimized projection of the validated public facility-level TASK-0028 synthesis payload to OpenAI for wording-only drafting. No live request has been made. The integration is not enabled in CI and no API key is stored in the repository.

The provider receives facility identity, the canonical payload digest, included measure identity, owner-approved source-score direction, coverage/missingness, observation period/grain/specification/quality/value, descriptive comparison facts, and existing limitations. It does not receive raw CMS archives, DuckDB files, source-lineage hashes, source file paths, source row numbers, run IDs, or database metadata.

OpenAI's API data is not used for model training by default. Standard abuse-monitoring logs may retain prompts and responses for up to 30 days; `store=False` does not mean zero retention.

## Implementation

- `src/snf_quality_intelligence/briefing_drafting.py`: strict Structured Outputs schema, explicit provider projection, lazy optional SDK client, 30-second timeout, zero SDK retries, `store=False`, refusal/incomplete/malformed response handling, TASK-0030 validation, exact measure/observation/comparison reference coverage, deterministic renderer, plain-text sanitization for model-authored prose, and a fail-closed guard against model-authored rankings/prioritization.
- `scripts/draft_leadership_briefing.py`: local orchestration through the existing read-only coverage audit, Explorer loader, policy loader, and synthesis payload builder. Output paths must be outside the repository and cannot overwrite the source database or an existing file.
- `pyproject.toml`: optional `llm` extra with `openai>=2.0,<3.0`; default project dependencies remain unchanged.
- `tests/unit/test_briefing_drafting.py`: projection exclusion, schema contract, provider behavior, refusal/error handling, digest/coverage validation, source-grounded rendering, markup neutralization, CLI orchestration, and output-path safety.

## Verification observed

| Check | Result |
|---|---|
| Full GitHub Actions pytest suite | **449 passed** |
| Ruff | **All checks passed** |
| Provider network requests in CI | None; fake clients only |
| API key in repository | None |
| Production database mutation | None |
| Automatic distribution or operational action | None |

The latest run is attached to implementation head `1cc1875a04ee8894f6e43ec303ea7849f2b84c83`. Earlier test-first commits produced expected failures before implementation; the latest full run passed.

## Outstanding verification

- `uv.lock` has not yet been committed with the optional OpenAI SDK resolution. Run `uv lock` and `uv lock --check` in Codespaces, then commit the resulting lockfile.
- `git diff --check` and `git status --short --branch` were not available from the connected GitHub editing session and remain owner-workspace checks.
- No live OpenAI request has been made. Add `OPENAI_API_KEY` as a Codespaces secret, then the owner may initiate the smoke test using the documented CLI. Do not paste the key into chat or commit it.
- The Markdown renderer preserves all included observations and lineage; it does not enforce a one-page print layout. Page count depends on downstream rendering, and no facts are truncated to force a page limit.
- The deterministic validator checks structure, digest, references, numeric claims, missingness contradictions, causal/compliance/prescriptive language, and ranking language. It cannot prove semantic entailment of every generated sentence; a human must review the complete draft before any use.
- Representative DON/QAPI comprehension remains deferred; this implementation does not claim that review has occurred.
- TASK-0031 audit/versioning and human approval recording remain separate work.

## Local invocation

```bash
PYTHONPATH=src uv run --extra llm python scripts/draft_leadership_briefing.py --database PATH
```

To save instead of printing, add `--output PATH` where the destination is outside the repository and does not already exist. Optionally select a model with `--model MODEL`; otherwise `SNF_SYNTHESIS_MODEL` or the configured default is used.
