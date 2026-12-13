# TASK-0018 — Survey & Deficiency Summary Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Expose existing P0 Provider Information health-inspection cycle summary fields without acquiring new CMS sources or implying citation-level analysis.

**Architecture:** Add one small read-only DuckDB loader that decodes the already-preserved `provider_information.source_attributes` JSON. Add a native Streamlit page under pages/ and rely on built-in multipage discovery; keep root app.py unchanged. Keep source fields raw, all SQL in the loader, and scope limitations visible.

**Tech Stack:** Python 3.12+, uv, Streamlit >=1.67,<2, DuckDB read-only, pytest/AppTest, Ruff. No dependency changes.

**Spec:** `docs/superpowers/specs/2026-12-12-task-0018-survey-deficiency-summary-design.md`

## Global Constraints

- Public facility-level CMS data for CCN `525554` only.
- Use explicit `SNF_QUALITY_DATABASE`; do not discover or select a latest database.
- Source: existing P0 Provider Information dataset `4pq5-n9py` only.
- All DuckDB access must use `read_only=True`; close connections in `finally`.
- Do not acquire Survey Summary, Health Deficiencies, Fire Safety Deficiencies, Inspection Dates, or any other source.
- Do not change P0 Bronze/Silver, any existing database/schema/data artifact, or external crosswalk.
- Preserve raw strings, source dates, explicit null/blank/missing state, and numeric zero.
- No citation-level severity, correction-status, compliance, causal, ranking, forecast, risk, or auto-action claims.
- No added dependency, cache, CSS, custom component, ETL, API, or new database table.
- UX polish is deferred; add only the page and minimum navigation needed.

## Review Focus

- Missing/malformed `source_attributes` JSON: fail closed rather than showing partial data.
- Duplicate provider rows or dataset mismatch: fail closed.
- Source field absent, null, blank, or zero: distinguish the four states.
- Cycle 2/3 aggregate: never present as cycle 2 only or infer a cycle 3 value.
- Source processing date versus survey date: label each distinctly.

---

### Task 1: Read-only Provider Information summary loader

**Files:**
- Create: `src/snf_quality_intelligence/survey_deficiency_data.py`
- Create: `tests/unit/test_survey_deficiency_data.py`

- [x] Write synthetic DuckDB fixture and failing tests for exactly-one-provider loading, dataset ID validation, required schema, duplicate rows, missing database, malformed/non-object JSON, and read-only hash invariance.
- [x] Add field-state assertions for an absent key, explicit null, blank string, numeric zero, and non-zero string.
- [x] Run focused test and confirm expected RED.
- [x] Implement `load_survey_deficiency_summary(database_path, *, ccn=TARGET_CCN)`.
- [x] Preserve source attribute strings; return every declared field with its value state.
- [x] Run focused tests and Ruff; confirm GREEN.

### Task 2: Native Survey & Deficiency page

**Files:**
- Create: `pages/3_Survey_Deficiencies.py`
- Do not modify: `app.py`
- Create: `tests/unit/test_survey_deficiencies_app.py`

- [x] Add AppTest coverage for missing configuration, successful rendering, exact cycle2/3 label, summary scope disclosure, and all unavailable states.
- [x] Run the page AppTest and establish RED.
- [x] Implement the page with identity, Cycle 1 (0–12 months), Cycle 2/3 (13–36 months), and three-year summary sections.
- [x] Include exact source survey date, source processing date, footnote, values, and field states; no calculation or relabeling.
- [x] Rely on Streamlit's built-in pages/ discovery; leave app.py and the default Executive Overview entry point unchanged.
- [x] Run focused AppTests and Ruff.

### Task 3: Integrated verification and evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md`
- Modify: this plan's completion record.

- [x] Run the full `uv run pytest -q` suite and `uv run ruff check .` through CI.
- [x] Check `uv.lock` unchanged; no lock regeneration is expected.
- [x] Inspect the exact CI head and record test/lint results.
- [x] Record that the external TASK-0014 DB was not modified; synthetic loader hash test is not a substitute for a real Codespaces before/after hash.
- [x] Keep the PR draft and unmerged; do not deploy.
- [x] Leave live Codespaces/database/browser checks open until the owner completes them.

---

## Acceptance checklist

- [x] Only existing P0 Provider Information row is consumed.
- [x] No additional CMS dataset is downloaded or queried.
- [x] The 20 field contract values retain source meaning and status.
- [x] Cycle2/3 is explicitly combined and labelled.
- [x] No citation-level analysis or regulatory inference is shown.
- [x] AppTest, full suite, and Ruff pass.
- [x] No merge or deployment.


## Verification record — 2026-12-12

- Implementation branch: `phase-0/task-0018-survey-deficiency-reconciled`.
- Reconciled base: `phase-0/task-0017-quality-measures-reconciled` at `0a6c367742b6c6d100835beffac28068af5ead56`.
- Exact code/test head verified by The reconciled branch CI [run 49066396803](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49040281433) passed all 252 tests and Ruff on final head `912299518371d75d8e514a26ea845ad4da255e02`.
- CI used Python 3.12.16 and `uv sync --dev`.
- No source, dependency, lockfile, database schema, or data artifact changed. `uv.lock` and `pyproject.toml` are unchanged; no lock regeneration was required.
- The loader uses `duckdb.connect(..., read_only=True)` and closes in a `finally` block. Synthetic DuckDB coverage verifies hash invariance. The final increment returns optional existing lineage/hash metadata and renders it in a restrained expander.
- The accepted external TASK-0014 database was not mounted in this execution; actual retained values and its live before/after hash were not rechecked here.
- The UI test uses the declared field contract with synthetic data, including the source-lineage expander. Live rendering against the actual database, browser navigation, keyboard behavior, and viewport checks remain open.
- No new CMS source was acquired. This is not citation-level analysis; the page uses only retained P0 Provider Information fields.
- No merge or deployment occurred. PR review remains draft; owner acceptance is not implied by CI.

## Owner acceptance closeout — 2026-12-13

- [x] Owner ran `uv lock --check` successfully in Codespaces.
- [x] Owner ran the full suite: 252 passed.
- [x] Owner ran Ruff and `git diff --check`; both passed.
- [x] Owner started the Streamlit application successfully.
- [x] Owner confirmed the live CMS values and the distinction between present, blank, and missing source values.
- [x] Owner confirmed the Source lineage expander displayed.
- [x] Owner verified the accepted TASK-0014 DuckDB SHA-256 before and after the application session; both were `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`.
- [x] Owner explicitly accepted TASK-0018 on 2026-12-13.

Acceptance closes TASK-0018 only. PR #11 remains open and unmerged; no merge, deployment, predictive work, or scope expansion is authorized.
