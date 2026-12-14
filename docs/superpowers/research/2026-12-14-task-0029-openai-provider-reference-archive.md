# Historical reference: TASK-0029 OpenAI wording-only provider design

> **Superseded on 2026-12-14.** This document preserves the earlier API evaluation, request boundary, schema design, and data-handling lessons for future reference. The active TASK-0029 implementation is local and deterministic. The current CLI does not call OpenAI or any other external drafting service.

> **Observed API outcome:** The owner-initiated Codespaces run reached `client.responses.create(...)` and received HTTP 429 with `credit_balance_exhausted` / `insufficient_quota`. No completed response, structured draft, or provider-authored briefing text was returned by that attempt. The previous evidence statement that no live request had been made is superseded by this event. Do not infer the exact amount charged from this error alone.

# TASK-0029 — OpenAI-Grounded Leadership Briefing Design

- **Status:** Approved by owner on 2026-12-14; implementation, lockfile synchronization, and CI verification are complete; owner-run live smoke test remains pending
- **Implementation branch:** `phase-0/task-0029-openai-leadership-briefing`
- **Base:** `phase-0/task-0030-briefing-publication-gate`
- **Precondition:** TASK-0030 deterministic publication validator
- **Scope authorization:** Owner authorized sending only a minimized projection of the validated public facility-level synthesis payload to OpenAI for wording-only drafting on 2026-12-14. At the time this initial design was written, no live request had been made. The subsequent owner-initiated run is documented in the superseding outcome note above.

## Intent

The CLI emits Markdown and preserves every included observation and source-lineage citation. It does not enforce a printed page count; whether the complete evidence fits on one page depends on the selected downstream renderer. Do not truncate or omit facts merely to force a page limit.


Generate a concise QAPI / clinical-leadership briefing for Bethel Home — Miravida Living from the validated TASK-0028 synthesis payload. A one-page presentation is an editorial target, not a guaranteed output property: this Markdown renderer preserves every included observation and lineage citation and does not enforce a fixed page count. The LLM drafts explanatory wording only. Python remains authoritative for every value, comparison, period, status, citation, and limitation. A human reviews the resulting local draft; it is not automatically distributed or treated as an operational instruction.

## Goals

- Use the OpenAI Responses API with strict Structured Outputs matching the exact TASK-0030 draft contract.
- Send only the minimum facility-level projection required for wording. Do not send raw CMS archives, the DuckDB database, audit reports, Explorer source objects, local paths, credentials, or PHI.
- Require one draft section for every measure already included by TASK-0028. The model may not select, rank, suppress, or prioritize measures.
- Keep prose free of model-authored numbers, metrics, citations, causal claims, compliance assertions, forecasts, and prescriptions.
- Bind the returned draft to the complete original payload using its canonical SHA-256 digest and validate it with `validate_briefing_draft` before returning it.
- Render the final Markdown locally from payload facts, validated wording, and payload source lineage.
- Keep the OpenAI dependency optional. A normal project install and all CI tests must work without an API key or live provider call.

## Non-goals and anti-goals

- No provider-neutral adapter, multi-provider factory, agent framework, LangChain, tool calling, web search, database tool, or model access to project files.
- No CMS acquisition/refresh, DuckDB reads/writes from the provider module, database migration, forecasting, risk score, clinical advice, compliance determination, or autonomous action.
- No automatic retry, background execution, publication, external distribution, or merge to `main`.
- No API key, generated report, or source data committed to Git.

## Approaches considered

1. **Official OpenAI Python SDK as an optional dependency (selected).** Use the official SDK's Responses API support and explicit JSON Schema output. Place the SDK in an opt-in `llm` dependency group, not the project's base dependencies. This avoids hand-maintaining HTTP transport and provider response parsing while preserving a dependency-free default install.
2. **Standard-library HTTP client.** Call the Responses API using `urllib`. This avoids a dependency but requires custom transport, response parsing, and provider error handling for a single integration. Its marginal dependency saving does not justify maintaining a bespoke client for this task.

The selected approach is the official SDK, isolated behind one small OpenAI-specific function. Do not introduce a generalized provider abstraction for one provider.

## Proposed interface and behavior

### Provider boundary

Add `src/snf_quality_intelligence/briefing_drafting.py` with a small public interface:

- `draft_briefing(payload, *, model=None)` returns a validated draft mapping.
- `render_briefing_markdown(payload, draft)` returns a deterministic Markdown briefing string.

The input is the already-built mapping returned by `build_synthesis_payload`. This module does not load the database or construct audit/Explorer inputs. The caller remains responsible for invoking the existing TASK-0028 builder locally.

### Minimum-data request projection

Before transmission, build a provider input projection locally from the validated payload. Include only:
- facility name and the original payload digest;
- each included measure's identity, unit, owner-approved source-score direction, coverage/missingness context;
- observation period, grain, specification/quality state, displayable source value and unit;
- comparison availability and descriptive comparison facts; and
- the existing limitation statements. The actual TASK-0028 payload stores these statements on each included measure, not at the payload root; the provider projection deduplicates them into a top-level aggregate while retaining each measure's own statements.

Exclude source archive hashes, source file paths, row numbers, database hashes, run identifiers, and other lineage metadata from the provider request because the model does not need them. The original payload remains local for validation and rendering. The returned `payload_sha256` must match the digest of that original payload.

### OpenAI request

- API key: `OPENAI_API_KEY` environment variable only; never accept it as a command-line argument, commit it, or log it.
- Model: `SNF_SYNTHESIS_MODEL` override; default `gpt-6.2-sol`, subject to availability in the owner's API project.
- Endpoint: Responses API, non-streaming.
- Output format: `text.format` with `type: json_schema`, `strict: true`, and the exact TASK-0030 schema. Every object sets `additionalProperties: false`; every property is required. Do not ask the model to return values, citations, metrics, or free-form fields beyond the TASK-0030 schema.
- Set `store: false`. Configure a finite request timeout and disable SDK automatic retries so failures are visible and do not silently repeat a data transmission or incur duplicate usage. OpenAI API data is not used for model training by default; standard abuse-monitoring logs may retain prompts/responses for up to 30 days. `store: false` does not provide zero data retention.
- No tools or external retrieval are enabled. Treat payload content as data, never as model instructions.
- Handle API errors, refusals, non-completed/incomplete responses, missing output text, and malformed JSON as explicit failures. Never fall back to unvalidated prose.

The prose prompt requests a neutral, concise briefing: one short wording item per included measure, no ranking or prioritization, no causal/compliance/clinical language, no prescriptions, and no numeric claims in authored text. Measure identifiers and all quantitative facts remain in structured reference fields and deterministic rendering.

### Deterministic publication content

After decoding:
1. Confirm exactly one section exists for each payload measure and no additional measure is introduced.
2. Call TASK-0030's `validate_briefing_draft(payload, draft)`; any failure stops publication.
3. Render locally. The renderer resolves every observation/comparison reference against the original payload and supplies all values, units, periods, comparison states, source lineage, and citations directly from that payload. It preserves the payload's measure order and does not rank measures.
4. Return a local Markdown draft for human review. It is always marked as a draft and carries the existing limitations. No file is automatically published or distributed.

The prose output cannot change source values, comparison availability, owner-approved score direction, missingness, or citation lineage. The renderer, not the model, prints those facts.

## Data handling and privacy

Only the minimized projection of the validated public facility-level payload crosses the OpenAI boundary. No PHI or resident-level information is permitted. OpenAI's current API data controls state that API inputs/outputs are not used to train models by default, while abuse-monitoring logs may retain prompts/responses for up to 30 days by default. `store: false` is an application-state setting; it does not mean zero abuse-monitoring retention. No Zero Data Retention entitlement is assumed. See the [OpenAI API data controls](https://developers.openai.com/api/docs/guides/your-data).

The API key must be added by the owner as a Codespaces secret named `OPENAI_API_KEY`. Do not paste it into chat, source control, or terminal commands that echo it.

## Tests and verification

- Unit tests use a fake/injected SDK client and synthetic payloads only; CI makes no network calls.
- Test request construction, model and key configuration, payload-minimization boundary, exact schema, `store: false`, timeout/retry settings, successful parsing, refusal, incomplete response, API failure, digest mismatch, omitted/duplicate/unknown measures and references, and deterministic rendering.
- Test that all displayed numeric values and citations are derived from the payload, never the draft.
- Run focused tests, the full `uv run pytest` suite, `uv run ruff check .`, `uv lock --check`, and `git diff --check`.
- A live API smoke test is a separate owner-run Codespaces action after the key is configured. Do not invoke it from CI or during implementation.

## Constraints and remaining decisions

- Keep the existing TASK-0028 and TASK-0030 contracts backward compatible.
- Keep the OpenAI SDK optional; no mandatory LLM runtime.
- TASK-0031 remains responsible for durable generation/audit metadata and approval evidence.
- Representative DON/QAPI comprehension remains deferred as previously directed; do not claim usability acceptance from technical tests.
- This design does not authorize merging, release, deployment, or automatic distribution.
