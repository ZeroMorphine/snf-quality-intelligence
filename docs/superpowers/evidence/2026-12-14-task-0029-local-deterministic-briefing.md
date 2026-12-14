# TASK-0029 — Local Deterministic Leadership Briefing Evidence

- **Date:** 2026-12-14
- **Branch:** `phase-0/task-0029-local-deterministic-briefing`
- **Base:** `4a880f6ddddb781e0b0a19063d60f6e9d22d5a04` (`phase-0/task-0029-openai-leadership-briefing`)
- **Latest implementation and dependency-cleanup commit:** `e81602174ae6808c8661f28b749bb35dd6d5260d`
- **Latest implementation/dependency commit:** `e81602174ae6808c8661f28b749bb35dd6d5260d`
- **Renderer review fix commit:** `118dd26db54707740203d78ff2431b8f9b73cc26`
- **Source-row wording fix commit:** `d93b9c417f541b966b4f510da2abca81150e3c53`
- **CI lock-check workflow commit:** `e2920d8f0903fc01981927b20a6a9c1c696919d0`
- **Implementation CI run:** [49388224135](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49388224135)

## Scope and implementation

TASK-0029 replaces the paid-provider wording step with a deterministic local drafting function. The workflow consumes the validated TASK-0028 synthesis payload and does not access OpenAI, another model provider, or a remote drafting service.

- `src/snf_quality_intelligence/briefing_drafting.py` builds a fixed draft contract using the canonical payload SHA-256, exact included measure identity, every observation reference, every available-comparison reference, and reviewed neutral wording.
- The renderer preserves payload measure order and resolves every displayed value, unit, period, comparison, status, source citation, filename, vintage, row number, and limitation from the original payload.
- The local draft is passed through `validate_briefing_draft` from TASK-0030. Validation remains fail-closed for digest mismatch, invalid references/lineage, invalid displayed values, numeric claims in authored prose, missingness contradictions, and prohibited causal, compliance, or prescriptive wording.
- The title, executive summary, measure wording, and closing note are deterministic templates. No numbers, clinical recommendations, causal interpretation, ranking, prioritization, prediction, or regulatory determination are generated from outside the payload.
- The output remains marked `DRAFT — NOT APPROVED FOR DISTRIBUTION`. The page count is not forced by truncating observations or evidence.
- The CLI uses the existing read-only coverage audit, measure explorer, policy loader, and TASK-0028 builder. It no longer accepts `--model`; `draft_briefing(payload)` does not need an API key.
- The renderer accounts for TASK-0028's real schema: per-measure limitations are present and a root-level limitations list is optional. It prints root-level and limitations shared across all measures once in the overall section, with measure-specific limitations retained beside their measure; stable order and de-duplication are preserved.

## Provider and dependency removal

- Removed the OpenAI client, Responses API request, provider projection, response parsing, provider model selection, API-key lookup, and `--model` CLI option from the active code path.
- Removed the optional `llm` dependency from `pyproject.toml`.
- Pruned `openai`, `distro`, `jiter`, and `tqdm` from `uv.lock`; the resulting lock contains 49 package entries and no unresolved package references.
- No provider SDK or API key is required to run the active task. The old implementation remains available in Git history and its design/operational learnings are documented in the [historical OpenAI provider reference archive](../research/2026-12-14-task-0029-openai-provider-reference-archive.md).

## Test-first and CI evidence

The new local-only tests were introduced before changing the implementation.

- Initial RED run [49365870429](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49365870429): **435 passed, 6 failed**. The failures exposed the existing API-key requirement and obsolete CLI model argument.
- An intermediate test run exposed an assertion that counted a limitation both in its measure-specific section and in the overall section. The assertion was narrowed to the aggregate section; the renderer intentionally retains each measure's own copy.
- Final CI after provider removal, dependency/lock pruning, and adding an explicit lockfile gate: [49367618553](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49367618553).
  - Python 3.12.16
  - `uv lock --check`: **passed**
  - **448 tests passed in 10.62 seconds**
  - Ruff: **All checks passed**
  - Follow-up renderer regression coverage verifies one status line for `context_only` comparisons, renders a null quarter-value state as `not supplied` rather than the Python literal `None`, labels `occurrence_count` as source rows contributing to the canonical observation (not resident events), and prints shared limitations once while preserving measure-specific limitations.
  - `uv sync --dev` resolved **49 packages**
  - No live provider calls or credentials are used by CI.

## Historical API outcome and retained learning

The owner-initiated OpenAI API request reached the Responses API and returned HTTP 429 `credit_balance_exhausted` / `insufficient_quota`. No completed provider response or model-authored briefing text was returned. The traceback does not establish the exact amount charged.

The prior experiment's useful engineering research is retained separately: minimized facility-level projection design, excluded data classes, strict Structured Outputs schema, digest/reference validation, no tools/retrieval, no implicit retries, finite timeout, and the data-retention caveat that `store=False` is not Zero Data Retention. The earlier assessment also recorded that API inputs/outputs were not used for model training by default, while standard abuse-monitoring logs could retain prompts and responses for up to 30 days. These are historical provider-specific notes, not current runtime behavior. The archive is not an active integration, and prior transmission authorization should not be treated as approval for future external data transfer.

## Remaining owner verification and acceptance gates

The assistant cannot run commands inside the owner's Codespaces session. The following have **not** been represented as completed:

- Pull the new branch and verify `git show --check --oneline HEAD` and `git diff --check`. The explicit `uv lock --check` has already passed in CI run 49367618553; repeat it locally as an environment-specific check.
- Confirm accepted TASK-0014 database SHA-256 remains `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`.
- Run the local CLI without an API key and without an optional LLM extra, then inspect the full Markdown:

  ```bash
  PYTHONPATH=src uv run python scripts/draft_leadership_briefing.py \
    --database "$DB" \
    --output /tmp/bethel-leadership-briefing.md
  ```

- Human review of the full generated briefing remains required before acceptance or distribution.
- Representative DON/QAPI comprehension validation remains deferred; no usability acceptance is claimed.
- TASK-0031 audit/versioning and human approval recording remain separate work.

No accepted database was modified, no new CMS source was acquired, no deployment/release occurred, and no merge or PR was created. This implementation does not authorize distribution or operational action.
