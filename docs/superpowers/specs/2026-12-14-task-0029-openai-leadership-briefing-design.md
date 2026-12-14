# TASK-0029 — Local Deterministic Leadership Briefing Design

- **Status:** Local deterministic implementation and SDK/lock cleanup complete; CI passed `uv lock --check`, 444 tests, and Ruff; owner Codespaces smoke test and human review pending
- **Implementation branch:** `phase-0/task-0029-local-deterministic-briefing`
- **Base:** `4a880f6ddddb781e0b0a19063d60f6e9d22d5a04` (`phase-0/task-0029-openai-leadership-briefing`)
- **Precondition:** TASK-0028 validated synthesis payload and TASK-0030 deterministic publication validator
- **Execution boundary:** Local Python only. No provider API, network transmission, API key, model, or paid service is used.

## Intent

Generate a source-grounded QAPI / clinical-leadership briefing for Bethel Home — Miravida Living from the validated TASK-0028 synthesis payload. The briefing is deterministic: the same validated payload produces the same draft wording and references. A one-page presentation is an editorial target, not a guaranteed output property; the renderer preserves included observations and source lineage rather than truncating evidence.

## Goals

- Reuse the existing read-only TASK-0028 inputs: measure coverage audit, measure explorer, and canonical TASK-0020 policy.
- Generate neutral, reviewed wording locally with fixed templates.
- Preserve one section for every included measure, in payload order; no measure may be selected, ranked, suppressed, or prioritized by the briefing layer.
- Build observation and available-comparison references directly from the payload.
- Bind the draft to the complete payload using its canonical SHA-256 digest and validate it with TASK-0030 before rendering.
- Render every value, unit, period, status, comparison, citation, source row, and limitation from the local payload. No narrative template may introduce quantitative facts.
- Support the actual TASK-0028 limitations contract: per-measure limitations are required; a root-level limitations list is optional. Shared/root limitations appear once in the overall section; measure-specific items remain with their measure.
- Keep output local, non-approved for distribution, and subject to human review.

## Non-goals and anti-goals

- No OpenAI SDK, API key, hosted model, paid provider, HTTP request, network retrieval, or external data transmission.
- No provider adapter, multi-provider factory, agent framework, LangChain, or speculative abstraction.
- No CMS acquisition/refresh, DuckDB mutation, database migration, forecasting, risk score, clinical advice, compliance determination, or autonomous action.
- No automatic publication, distribution, operational action, or merge to `main`.
- No API credentials, generated report, or source data committed to Git.

## Proposed interface and behavior

### Local drafting boundary

`src/snf_quality_intelligence/briefing_drafting.py` exposes:

- `draft_briefing(payload)`: constructs a stable draft mapping with the TASK-0030 schema, a payload digest, one section per included measure, all observation references, all available-comparison references, and fixed neutral wording.
- `render_briefing_markdown(payload, draft)`: revalidates the draft, resolves all references against the original payload, and renders the facts and citations locally.

The module does not load the database, instantiate a provider client, inspect environment credentials, or use network access. The CLI remains responsible for invoking existing local loaders and the TASK-0028 builder.

### Deterministic wording

The fixed wording explains that the document organizes verified, non-suppressed facility-level observations; each measure remains separate; source values, comparison states, periods, and citations are rendered from the payload; and an unavailable comparison is not evidence of stability. Measure sections state that source periods, specification context, data-quality states, and limitations accompany the values.

The prose templates do not add numbers, causal interpretations, forecasts, rankings, prioritization, recommendations, clinical instructions, or regulatory conclusions. TASK-0030 rejects numeric claims and prohibited or missingness-contradicting wording. A deterministic template is not a substitute for human semantic review.

### Deterministic publication content

1. Invoke the existing read-only coverage audit, measure explorer loader, and policy loader.
2. Build the canonical TASK-0028 synthesis payload.
3. Construct one draft section per included measure in payload order, with every observation reference and every available comparison reference.
4. Bind the draft to the canonical SHA-256 digest.
5. Call `validate_briefing_draft(payload, draft)`; fail closed on invalid payloads, digest mismatch, incomplete/unknown references, missing source lineage, unsupported values, or prohibited wording.
6. Render all numerical facts, metadata, citations, limitations, and source lineage from the payload.
7. Mark the Markdown as a draft not approved for distribution. Save only to a new path outside the repository when `--output` is supplied.

### Source lineage

Each observation citation retains the source vintage, archive hash, source filenames, and each source row's filename, vintage, and row number. Private run IDs, local database paths, internal identifiers, and unknown private payload fields are not printed. The accepted TASK-0014 database remains a read-only input.

### Limitations handling

TASK-0028 stores limitations on each measure and does not guarantee a payload-root `limitations` key. The renderer validates the optional root list and all per-measure lists, computes the shared set across measures, prints shared/root limitations once in the overall section, and keeps measure-specific items beside their measure. Nothing is discarded.

## Local invocation

```bash
PYTHONPATH=src uv run python scripts/draft_leadership_briefing.py --database PATH
```

To save instead of printing, add `--output PATH` where the destination is outside the repository, does not already exist, and is not the source database. There is no model selection option and no `--extra llm` requirement.

## Tests and verification

- Synthetic unit tests validate deterministic wording, no-key operation, exact measure coverage/order, observation/comparison references, payload-derived facts, source-lineage retention, local CLI orchestration, path safety, and limitations behavior with and without a root-level list.
- Tests retain TASK-0030 digest, structural, lineage, numeric-claim, missingness, and prohibited-language checks.
- CI must run the complete `uv run pytest` suite and `uv run ruff check .`.
- Codespaces verification must include `uv lock --check`, `git diff --check`, the accepted TASK-0014 database hash check, and a local CLI smoke test. The CLI must run without `OPENAI_API_KEY` and without an `--extra llm` install.
- Human review of the full Markdown remains necessary; structural validation does not establish semantic entailment or DON/QAPI comprehension.

## Preserved prior provider research

The earlier OpenAI approach is retained separately at [TASK-0029 OpenAI provider reference archive](../research/2026-12-14-task-0029-openai-provider-reference-archive.md). It records the former minimized projection, strict Structured Outputs contract, request configuration, data-handling caveats, and observed credit-balance failure. It is research history only, not an active runtime option. The owner-initiated request returned HTTP 429 `credit_balance_exhausted`; no completed model response or provider-authored briefing was produced.

## Remaining gates

- Complete current-branch CI verification.
- Owner-run Codespaces local CLI smoke test against the exact accepted TASK-0014 database hash.
- Human review of the full rendered Markdown.
- Representative DON/QAPI comprehension remains deferred; do not claim usability acceptance from visual rendering or unit tests.
- TASK-0031 audit/versioning and human approval recording remain separate work.
- This design does not authorize merge, release, deployment, or automatic distribution.
