# TASK-0029 — Historical OpenAI Provider Evaluation Evidence

- **Date:** 2026-12-14
- **Status:** Superseded; preserved as historical provider evaluation only
- **Historical implementation branch:** `phase-0/task-0029-openai-leadership-briefing`
- **Historical code head verified by CI:** `cc6f8937fec0de6187036f6af5d71079d7d5f9f6`
- **Historical CI run:** [49359764844](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49359764844) — 452 tests passed and Ruff passed

## Authorization and actual API outcome

The owner initially approved sending only a minimized projection of the validated public facility-level TASK-0028 synthesis payload to OpenAI for wording-only drafting. This authorization was later superseded by the owner's decision to discontinue paid-provider drafting and use a deterministic local renderer.

The final owner-initiated Codespaces execution reached `client.responses.create(...)`. OpenAI returned HTTP 429 with error code `credit_balance_exhausted` and type `insufficient_quota`. This establishes that an API request was attempted; it corrects earlier status statements that said all attempts stopped before provider invocation. No completed Responses API result, structured draft, or model-authored briefing text was returned by that attempt. The traceback alone does not establish the exact amount charged.

The API attempt did not generate a briefing artifact in the repository. No API key was committed or pasted into source control.

## Preserved request design and data boundary

The prior implementation used the official OpenAI Python SDK and the Responses API with:
- A strict JSON Schema response contract: schema version, original payload SHA-256, title, executive summary, one section per included measure, observation references, available-comparison references, and closing note.
- A minimal allowlisted projection of the validated facility payload: facility identifier/name, payload digest, measure identity, owner-approved source-score direction, coverage/missingness context, observation periods/grain/specification/quality/value, descriptive comparison fields, and limitations.
- Explicit exclusions: raw CMS archives, DuckDB files, audit/Explorer source objects, local paths, source archive hashes, source row references, run IDs, database metadata, credentials, and unknown/private fields.
- No tools, web retrieval, or database access for the provider. Payload values and citations remained local and were rendered from the original validated payload.
- `store=False`, a finite 30-second timeout, and SDK automatic retries disabled. The historical default model setting was `gpt-6.2-sol`, with optional environment override. These settings did not make API use free and `store=False` was not a zero-retention guarantee.

The prior data-handling assessment recorded that API inputs/outputs were not used for model training by default, while standard abuse-monitoring logs could retain prompts/responses for up to 30 days. This was not treated as Zero Data Retention.

## Engineering lessons retained

- The actual TASK-0028 contract stores limitations on each measure and does not guarantee a root-level `limitations` field. The projection was corrected to aggregate optional root limitations plus measure-level limitations while retaining the individual measure limitations.
- Source row lineage consists of `filename`, `vintage`, and `row_number`. The renderer preserves those values locally; the earlier provider projection intentionally excluded them.
- Strict structured output and schema validation can constrain response shape, but cannot prove semantic entailment of generated prose.
- A deterministic publication validator can verify digest, structure, references, numeric claims, prohibited wording, and missingness consistency; human review is still necessary.
- A one-page target cannot justify truncating observations or source lineage. The renderer preserves included evidence; downstream layout determines printed page count.
- The user does not want recurring API spend for a narrative transform that can be performed locally. The paid provider path has therefore been removed from the active CLI.

## Historical implementation evidence

The provider-oriented implementation passed GitHub Actions run [49359764844](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49359764844): 452 tests and Ruff. CI used fake clients only. The later live attempt failed with insufficient quota and returned no structured draft.

The original design history is preserved at [OpenAI provider reference archive](../research/2026-12-14-task-0029-openai-provider-reference-archive.md). The active design is now [Local Deterministic Leadership Briefing](../specs/2026-12-14-task-0029-openai-leadership-briefing-design.md).

## Security and cleanup

- Never commit or paste an API key.
- The active task no longer reads `OPENAI_API_KEY`, selects a model, imports the SDK, or sends data externally.
- Remove the unused `OPENAI_API_KEY` Codespaces secret through Codespaces settings after confirming no other project task depends on it.
- Do not reuse the former provider projection or authorization as blanket approval for future external data transmission. Any future provider experiment requires a new owner decision, documented cost controls, and an explicit data-handling review.
