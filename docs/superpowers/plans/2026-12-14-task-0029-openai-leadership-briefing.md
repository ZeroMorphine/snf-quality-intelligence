# TASK-0029 — OpenAI Leadership Briefing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate a locally reviewable one-page QAPI / clinical leadership briefing from the validated TASK-0028 facility-level synthesis payload, using OpenAI for wording only.

**Architecture:** The existing local audit, Explorer, policy loader, and synthesis builder produce the payload from the accepted read-only TASK-0014 database. A small OpenAI-specific module sends a minimized payload projection to the Responses API, receives strict structured output, and passes it through TASK-0030 validation. A local renderer resolves every fact and source citation from the original payload; a thin CLI composes the existing local loaders and writes a draft for human review.

**Tech Stack:** Python 3.12+, uv, official OpenAI Python SDK as an optional `llm` extra, standard-library JSON/path/argparse, existing TASK-0028 and TASK-0030 modules, pytest, Ruff, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-14-task-0029-openai-leadership-briefing-design.md`

## Global Constraints

- Use public facility-level data only; no PHI or resident-level information.
- Human users retain all decision authority; no automated distribution or operational action.
- Only the minimized projection of the validated public facility-level synthesis payload crosses the OpenAI boundary.
- The LLM drafts wording only; it does not invent findings, values, comparisons, citations, thresholds, forecasts, or recommendations.
- The original TASK-0028 payload remains local and is the authoritative source for every value, comparison, period, status, and citation.
- The provider response must use strict Structured Outputs and pass `validate_briefing_draft(payload, draft)` before rendering.
- `OPENAI_API_KEY` is read only from the environment; it must never be accepted as a CLI argument, logged, or committed.
- `SNF_SYNTHESIS_MODEL` selects the model; the default is `gpt-6.2-sol`.
- Use the Responses API with `store=False`, a finite timeout, and SDK automatic retries disabled (`max_retries=0`).
- No tools, retrieval, provider-side database access, CMS acquisition/refresh, DB writes, migrations, forecasting, risk score, clinical advice, compliance determination, automatic publication, release, deployment, or merge to `main`.
- The OpenAI SDK is optional; default project setup and CI tests must not require an API key or network call.
- Keep the implementation provider-specific and small; do not add a provider-neutral factory, LangChain, or orchestration framework.
- A live API smoke test is an owner-run Codespaces action only after `OPENAI_API_KEY` is configured. It is never part of CI.
- Representative DON/QAPI comprehension remains deferred and must not be claimed as complete.

## Review Focus

- **Unapproved or over-broad data transfer:** source paths, row numbers, archive hashes, database hashes, run IDs, suppressed measures, or non-facility-level fields must not enter the provider projection. Test: `test_provider_projection_contains_only_approved_facility_facts`.
- **Incomplete coverage:** the model may omit, duplicate, or add a measure even when its JSON is schema-valid. The application must reject the draft unless its measure keys exactly equal the payload keys. Test: `test_rejects_missing_extra_and_duplicate_measure_sections`.
- **Untrusted provider output:** a refusal, incomplete response, missing output text, malformed JSON, or API exception must fail closed without producing Markdown. Tests: `test_rejects_refusal_and_incomplete_responses`, `test_rejects_missing_or_invalid_response_text`, and `test_surfaces_provider_api_errors_without_retry`.
- **Credential/configuration failure:** missing or blank API key/model must fail before client construction or network activity. Test: `test_requires_api_key_and_valid_model_before_request`.
- **Fact/citation drift in rendering:** changing model text must never alter numeric values, source lineage, or citations printed in the briefing. Test: `test_renderer_uses_payload_values_and_lineage_not_model_authored_facts`.

---

### Task 1: Define the strict draft contract and minimized provider projection

**Files:**
- Create: `src/snf_quality_intelligence/briefing_drafting.py`
- Create: `tests/unit/test_briefing_drafting.py`

**Interfaces:**
- Consumes: `compute_payload_sha256(payload: Mapping[str, Any]) -> str` from `briefing_publication.py`; the TASK-0028 payload contract.
- Produces: internal `_provider_projection(payload: Mapping[str, Any]) -> dict[str, Any]`; module-level strict `BRIEFING_DRAFT_SCHEMA`.
- Preserves public interface for the next task: `draft_briefing(payload: Mapping[str, Any], *, model: str | None = None) -> dict[str, Any]`.

- [x] **Step 1: Write failing projection and schema tests**

  Add tests asserting that the provider projection contains facility identity, digest, included measure identities, owner-approved direction, coverage/missingness, observation grain/period/specification/quality/value, comparison state/facts, and limitations. Assert that it excludes source archive hashes, source-file paths, source row numbers, database hashes, run identifiers, suppressed measure metadata, and unknown payload keys.

  Assert the strict JSON Schema has exactly the TASK-0030 draft fields and nested section/reference fields; each object requires every property and sets `additionalProperties: false`.

  Include the named review-focus tests for payload minimization and exact schema shape.

- [x] **Step 2: Run the focused tests to verify RED**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: FAIL because the projection and schema are not implemented.

- [x] **Step 3: Implement the allowlisted projection and schema**

  Add `_provider_projection(payload)` that constructs a new mapping from explicit approved fields. Do not copy source dictionaries wholesale. Include the original canonical payload SHA-256 so the model can return the exact digest required by TASK-0030, but do not include private lineage values in the provider request.

  Define the strict schema for root fields `schema_version`, `payload_sha256`, `title`, `executive_summary`, `measure_sections`, and `closing_note`; each section has only `measure_key`, `observation_refs`, `comparison_refs`, and `wording`. Observation and comparison references must match the existing TASK-0030 exact keys.

- [x] **Step 4: Run the focused tests to verify GREEN**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: projection and schema tests PASS.

- [x] **Step 5: Commit the test and implementation slice**

  ```bash
  git add -- src/snf_quality_intelligence/briefing_drafting.py tests/unit/test_briefing_drafting.py
  git commit -m "feat: define minimized briefing draft contract"
  ```

### Task 2: Implement the OpenAI Responses API client and fail-closed response handling

**Files:**
- Modify: `src/snf_quality_intelligence/briefing_drafting.py`
- Modify: `tests/unit/test_briefing_drafting.py`
- Modify: `pyproject.toml`
- Modify: `uv.lock`

**Interfaces:**
- Consumes: Task 1 projection/schema and TASK-0030 `validate_briefing_draft(payload, draft) -> None`.
- Produces: `draft_briefing(payload: Mapping[str, Any], *, model: str | None = None) -> dict[str, Any]`; raises a dedicated `BriefingDraftError` (subclass of `ValueError`) for configuration, refusal, incomplete/malformed output, or validation failures. SDK API errors remain explicit failures with no automatic retry.

- [x] **Step 1: Write failing client-contract tests**

  Use a small fake Responses client behind a private `_create_openai_client(api_key)` factory. Test exact model selection, Responses API invocation, strict schema, `store=False`, no tools, and call to TASK-0030 validation. Test that only the minimized projection is passed as provider input and the original payload is retained for local validation.

  Test missing/blank `OPENAI_API_KEY`, blank configured model, refusal content, non-completed/incomplete status, empty output text, invalid JSON, digest mismatch, omitted/extra/duplicate measure sections, and provider API exceptions. Assert no retry is attempted.

- [x] **Step 2: Run the focused tests to verify RED**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: FAIL because the provider function/client do not exist.

- [x] **Step 3: Add the optional SDK dependency and update the lockfile**

  Add `openai>=2.0,<3.0` under `[project.optional-dependencies]` as extra `llm`; do not add it to base `dependencies`. The optional extra is present in `pyproject.toml`, and `uv.lock` records OpenAI SDK 2.54.0 only under the `llm` extra. Lockfile commit: `e554854a18111d25d2f5c28e721d023e974585b2`. The owner-run Codespaces `uv lock --check` passed. Final local verification after the later renderer review fix remains part of Task 5, Step 3.

- [x] **Step 4: Implement the provider call**

  Implement `_create_openai_client(api_key: str)` with the official `OpenAI` client configured for a finite 30-second timeout and `max_retries=0`. Import the SDK lazily so non-LLM project use remains available without the extra installed.

  Implement `draft_briefing`: validate environment configuration before creating a client; use `SNF_SYNTHESIS_MODEL` or default `gpt-6.2-sol`; call `client.responses.create` with the minimized projection, strict `text.format.type = "json_schema"`, the exact schema, `store=False`, and no tools. Treat payload values as data, not instructions.

  Reject refusals, incomplete/non-completed responses, missing output text, invalid JSON, incomplete measure coverage, and any TASK-0030 validation failure. Do not repair or retry model output. Do not log prompt, response, payload, or credentials.

- [x] **Step 5: Run the focused tests to verify GREEN**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: all provider-boundary tests PASS with fake clients and no network request.

- [x] **Step 6: Commit the provider slice**

  ```bash
  git add -- pyproject.toml uv.lock src/snf_quality_intelligence/briefing_drafting.py tests/unit/test_briefing_drafting.py
  git commit -m "feat: add optional OpenAI briefing drafts"
  ```

### Task 3: Render all briefing facts and citations deterministically from the original payload

**Files:**
- Modify: `src/snf_quality_intelligence/briefing_drafting.py`
- Modify: `tests/unit/test_briefing_drafting.py`

**Interfaces:**
- Consumes: validated TASK-0028 payload and a TASK-0030-valid draft returned by `draft_briefing`.
- Produces: `render_briefing_markdown(payload: Mapping[str, Any], draft: Mapping[str, Any]) -> str`.

- [x] **Step 1: Write failing renderer tests**

  Test that the renderer revalidates the draft, preserves payload measure order, prints every included measure exactly once, and uses payload identity, periods, units, values, comparison availability, limitations, and source lineage for all factual statements and citations. Test that numeric changes to model-authored wording are rejected and that a changed/forged citation or reference cannot reach output.

  Include `test_renderer_uses_payload_values_and_lineage_not_model_authored_facts`.

- [x] **Step 2: Run the focused tests to verify RED**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: FAIL because deterministic rendering is not implemented.

- [x] **Step 3: Implement deterministic Markdown rendering**

  Implement `render_briefing_markdown` using only payload-resolved measure, observation, comparison, and lineage records plus wording fields accepted by TASK-0030. Print source-reported numeric values, units, period labels, comparability status, and lineage citations from the original payload—not from model fields. Preserve native MDS quarterly, annual, rolling-window, and claims grains without changing interpretation or ranking. Add a prominent `DRAFT — NOT APPROVED FOR DISTRIBUTION` label and preserve existing payload limitations.

- [x] **Step 4: Run the focused tests to verify GREEN**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: renderer tests PASS.

- [x] **Step 5: Simplify only the new code**

  Apply Ponytail review to changed lines only. Preserve behavior and run the focused tests after each simplification.

- [x] **Step 6: Commit the renderer slice**

  ```bash
  git add -- src/snf_quality_intelligence/briefing_drafting.py tests/unit/test_briefing_drafting.py
  git commit -m "feat: render source-grounded leadership briefing"
  ```

### Task 4: Add a local, read-only CLI entry point

**Files:**
- Create: `scripts/draft_leadership_briefing.py`
- Modify: `tests/unit/test_briefing_drafting.py` only if a small importable helper is needed; keep production orchestration in the script.

**Interfaces:**
- Consumes: `audit_measure_coverage(database_path, config_dir=None)`; `load_measure_explorer(database_path, ccn="525554")`; `load_measure_deterioration_policy()`; `build_synthesis_payload(audit_report, explorer_data, policy_document)`; `draft_briefing(payload, model=None)`; `render_briefing_markdown(payload, draft)`.
- Produces: command `PYTHONPATH=src uv run --extra llm python scripts/draft_leadership_briefing.py --database PATH [--output PATH] [--model MODEL]`. Without `--output`, print Markdown to stdout. With `--output`, write one new local file outside the repository; refuse to overwrite existing files or the database.

- [x] **Step 1: Write failing CLI orchestration tests or an importable orchestration-helper test**

  Test that orchestration calls the existing audit and Explorer loaders, policy loader, payload builder, provider draft function, then deterministic renderer in that order. Test output path validation rejects repository paths, database overwrite, and existing files. Tests must use synthetic data/fakes and must not read the accepted production database or call the network.

- [x] **Step 2: Run the focused tests to verify RED**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: FAIL because the CLI orchestration is not implemented.

- [x] **Step 3: Implement the thin CLI**

  Add only argument parsing and orchestration in `scripts/draft_leadership_briefing.py`. Keep database access in the existing read-only loaders; do not add SQL, duplicate audit logic, or move database access into `briefing_drafting.py`. Never accept a key argument or print the provider payload. Refuse output paths inside the repository and refuse overwrites.

- [x] **Step 4: Run focused tests to verify GREEN**

  Run: `uv run pytest tests/unit/test_briefing_drafting.py -q`

  Expected: CLI orchestration and path-safety tests PASS.

- [x] **Step 5: Commit the CLI slice**

  ```bash
  git add -- scripts/draft_leadership_briefing.py tests/unit/test_briefing_drafting.py
  git commit -m "feat: add local briefing generation command"
  ```

### Task 5: Final verification, documentation, and evidence

**Files:**
- Modify: `README.md`
- Modify: `tasks/plan.md`
- Modify: `tasks/todo.md`
- Create: `docs/superpowers/evidence/2026-12-14-task-0029-openai-leadership-briefing.md`

**Interfaces:**
- Consumes: completed Tasks 1–4 and actual focused/full test, Ruff, lockfile, diff, and CI results.
- Produces: documented command, configuration/secret setup, exact provider/data boundary, verification evidence, limitations, and current TASK-0029 status. TASK-0031 remains separate.

- [x] **Step 1: Update project documentation**

  Add the local command and optional dependency setup to README Phase 8. Update task plan/checklist with the provider selection, the owner-approved transmission boundary, implementation/CI state, and remaining live Codespaces smoke test. Do not mark representative DON/QAPI comprehension as complete or change TASK-0028/0030 owner-gate status without matching evidence.

- [x] **Step 2: Write evidence from observed results only**

  Record branch/base/head, exact changed files, test counts, Ruff, `uv lock --check`, `git diff --check`, CI run, and the fact that CI/focused tests use fake clients only. Do not claim a live API call occurred unless separately performed by the owner.

- [x] **Step 3: Run final verification**

  Run:
  ```bash
  uv run pytest tests/unit/test_briefing_drafting.py -q
  uv run pytest
  uv run ruff check .
  uv lock --check
  git diff --check
  git status --short --branch
  ```

  Owner-run Codespaces verification on 2026-12-15 at branch head `f603222ecaf592ab87ecdca588cae3c50a00b15b`: `uv sync --dev --extra llm` resolved 53 packages and checked 51; focused briefing tests **20 passed**; full suite **454 passed in 13.52s**; Ruff passed; `uv lock --check` passed; `git show --check --oneline HEAD` produced no whitespace errors; `git diff --check` produced no errors; `git status --short --branch` showed a clean branch tracking origin. The previous dashboard AppTest timeout did not recur. This verifies the local implementation and hygiene only; the live OpenAI request and manual draft review remain pending.

- [x] **Step 4: Review the complete branch**

  Review provider data minimization, exact schema coverage, no-retry behavior, refusal/incomplete error paths, deterministic value/citation rendering, CLI path safety, and absence of any production database mutation or automated distribution.

- [x] **Step 5: Commit documentation and evidence**

  ```bash
  git add -- README.md tasks/plan.md tasks/todo.md docs/superpowers/evidence/2026-12-14-task-0029-openai-leadership-briefing.md
  git commit -m "docs: record OpenAI leadership briefing evidence"
  ```

## Execution boundary

The owner has approved sending the validated public facility-level payload to an external LLM for wording-only drafting. This permits implementation of the integration but does not mean a request has been made. No live call is made in CI. The owner adds `OPENAI_API_KEY` as a Codespaces secret and initiates any live smoke test explicitly. No merge to `main`, release, deployment, automatic distribution, or production operational use is authorized by this plan.
