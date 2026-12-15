# TASK-0029 — OpenAI Leadership Briefing Evidence

- **Date:** 2026-12-14
- **Branch:** `phase-0/task-0029-openai-leadership-briefing`
- **Base:** `9527d32776817053fa481be1a91058e3c8a2fd1f` (`phase-0/task-0030-briefing-publication-gate`)
- **Lockfile commit:** `e554854a18111d25d2f5c28e721d023e974585b2` (`build: lock optional OpenAI SDK`)
- **Latest code head verified by CI:** `cc6f8937fec0de6187036f6af5d71079d7d5f9f6`
- **Latest CI run:** [49359764844](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49359764844)

## Scope and authorization

The owner approved sending only a minimized projection of the validated public facility-level TASK-0028 synthesis payload to OpenAI for wording-only drafting. The owner-run CLI attempts stopped during local payload construction / provider-projection construction, before the OpenAI client was called. **No live OpenAI request or external payload transmission has occurred.** CI uses fake clients only, and no API key is stored in the repository.

The provider receives facility identity, the canonical payload digest, included measure identity, owner-approved source-score direction, coverage/missingness, observation period/grain/specification/quality/value, descriptive comparison facts, and existing limitation statements. It does not receive raw CMS archives, DuckDB files, source-lineage hashes, source file paths, source row numbers, run IDs, or database metadata.

OpenAI's API data is not used for model training by default. Standard abuse-monitoring logs may retain prompts and responses for up to 30 days; `store=False` does not mean zero retention.

## Implementation

- `src/snf_quality_intelligence/briefing_drafting.py`: strict Structured Outputs schema, allowlisted provider projection, lazy optional SDK client, 30-second timeout, zero SDK retries, `store=False`, refusal/incomplete/malformed-response handling, TASK-0030 validation, exact measure/observation/comparison reference coverage, deterministic renderer, plain-text sanitization, and a fail-closed guard against model-authored rankings/prioritization.
- `src/snf_quality_intelligence/synthesis_payload.py`: preserves each CMS source-row reference as `filename`, `vintage`, and `row_number`, and requires its filename to match the observation's validated source-file lineage.
- `src/snf_quality_intelligence/briefing_publication.py`: publication validation requires row filename/vintage/number references and verifies that the filename belongs to the source-file set and the vintage/row number remain valid.
- `src/snf_quality_intelligence/briefing_drafting.py`: provider-level aggregate limitations are built from the optional payload-root list plus unique per-measure limitation statements. This matches the actual TASK-0028 schema, which stores limitations on each included measure and does not guarantee a root-level `limitations` key. Invalid limitation values fail closed.
- `scripts/draft_leadership_briefing.py`: local orchestration through the existing read-only coverage audit, Explorer loader, policy loader, and synthesis payload builder. Output paths must be outside the repository and cannot overwrite the source database or an existing file.
- `pyproject.toml`: optional `llm` extra with `openai>=2.0,<3.0`; default project dependencies remain unchanged.
- Tests cover source filename/vintage/row association, rejection of row filenames absent from source-file lineage, measure-level limitation aggregation without a root field, optional root-level limitation compatibility, provider projection exclusions, provider/schema behavior, refusal/error handling, digest/coverage validation, deterministic rendering, markup neutralization, CLI orchestration, and output-path safety.

The Markdown renderer prints each source row with its originating filename and vintage. Row-level lineage remains local and is not included in the provider projection.

## Verification observed

| Check | Result |
|---|---|
| Full GitHub Actions pytest suite | **452 passed** |
| Ruff | **All checks passed** |
| Codespaces `uv lock` / `uv lock --check` | Passed; the lockfile was already committed, so no additional lockfile commit was needed |
| Provider network requests in CI | None; fake clients only |
| Owner CLI attempts | Both stopped in local validation/projection before provider invocation; no external transmission |
| Accepted TASK-0014 database | Exact expected SHA-256 confirmed by owner; no database mutation |
| API key in repository | None |
| Automatic distribution or operational action | None |

The latest code CI run is attached to `cc6f8937fec0de6187036f6af5d71079d7d5f9f6`. It passed **452 tests** and Ruff. The test-first commits reproduced both real data-contract mismatches before the corresponding corrections. The first corrected the three-field source-row lineage; the second corrected provider limitation aggregation to match TASK-0028's measure-level schema.

## Outstanding verification

- Pull the latest branch head (including the documentation hygiene fix) into the owner's Codespaces checkout.
- Run `git show --check --oneline HEAD`, `git diff --check`, and `uv lock --check`; the prior `git show --check` output exposed trailing whitespace in this evidence/design header, now removed.
- Rerun the CLI against the same accepted TASK-0014 database SHA-256, `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. A successful live request is still pending; do not substitute another database.
- Review the complete Markdown output manually before any use. The deterministic validator checks structure, digest, references, numeric claims, missingness contradictions, causal/compliance/prescriptive language, and ranking language. It cannot prove semantic entailment of every generated sentence.
- Representative DON/QAPI comprehension remains deferred; this implementation does not claim that review has occurred.
- TASK-0031 audit/versioning and human approval recording remain separate work.

The Markdown renderer preserves every included observation and complete source lineage; it does not enforce a one-page print layout or omit facts to force one.

## Local invocation

```bash
PYTHONPATH=src uv run --extra llm python scripts/draft_leadership_briefing.py --database PATH
```

To save instead of printing, add `--output PATH` where the destination is outside the repository and does not already exist. Optionally select a model with `--model MODEL`; otherwise `SNF_SYNTHESIS_MODEL` or the configured default is used.


## Post-CI renderer review follow-up

A read-only review after implementation CI found that TASK-0028 does not guarantee a root-level `limitations` field: limitations are carried on each included measure. The provider projection already handled that shape, but the local Markdown renderer still indexed `payload["limitations"]` directly. That would have failed after a successful provider response.

- Test-first regression commit: `4fe0745cc44c8d81efeb78cf9b8d148e03991b84` adds tests for rendering payloads without root-level limitations and for neutralizing markup/links in source footnote and limitation text.
- Renderer fix commit: `bc8a09b83f3591027e235a1fae4c6271e9d3db88` introduces a shared, stable limitation collector used by provider projection and rendering; the renderer escapes source footnotes and measure-level limitations before Markdown insertion.
- This review fix is not part of CI run `49359764844`. The regression tests and full suite, Ruff, and diff checks must be rerun in Codespaces before the live API smoke test. The red/green execution of these new tests has not been independently observed in this session.
- No API request was made while applying this fix. No database was read or modified by the provider integration in this session, and the accepted TASK-0014 database remains an owner-side read-only input.


## Owner Codespaces verification — 2026-12-15

The owner switched to `phase-0/task-0029-openai-leadership-briefing`, fast-forwarded to implementation/evidence head `f603222ecaf592ab87ecdca588cae3c50a00b15b`, and ran the following from a clean checkout:

| Check | Observed result |
|---|---|
| Optional SDK dependency | `openai>=2.0,<3.0` present in the optional `llm` extra |
| `uv sync --dev --extra llm` | Resolved 53 packages; checked 51 |
| Focused briefing tests | **20 passed in 0.13s** |
| Full project test suite | **454 passed in 13.52s** |
| Ruff | All checks passed |
| `uv lock --check` | Passed |
| `git show --check --oneline HEAD` | No whitespace errors reported |
| `git diff --check` | No errors reported |
| `git status --short --branch` | Clean; branch tracks origin |

The earlier transient Streamlit dashboard AppTest timeout did not reproduce. The 454-test result includes the rootless-limitations and untrusted-source-text regression tests added after the original 452-test CI run. The CI result remains evidence for the earlier implementation commit; this Codespaces run is the fresh verification for the renderer follow-up.

The configured model remains `gpt-6.2-sol`. OpenAI's current model catalog lists it as a Responses API model with Structured Outputs support. The live provider request has **not** yet been run. The next owner action is the one-time smoke test against the exact accepted TASK-0014 database SHA-256 above. Review the full generated Markdown; all source values and citations remain locally rendered, and the document remains a non-approved draft. Representative DON/QAPI comprehension and TASK-0031 durable generation/approval audit remain separate work.
