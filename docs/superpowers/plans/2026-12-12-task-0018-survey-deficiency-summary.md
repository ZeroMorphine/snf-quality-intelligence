# TASK-0018 — Survey & Deficiency Summary Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expose existing P0 Provider Information health-inspection cycle summary fields without acquiring new CMS sources or implying citation-level analysis.

**Architecture:** Add one small read-only DuckDB loader that decodes the already-preserved `provider_information.source_attributes` JSON. Add a native Streamlit page and one top-navigation entry. Keep source fields raw, all SQL in the loader, and scope limitations visible.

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

- [ ] Write synthetic DuckDB fixture and failing tests for exactly-one-provider loading, dataset ID validation, required schema, duplicate rows, missing database, malformed/non-object JSON, and read-only hash invariance.
- [ ] Add field-state assertions for an absent key, explicit null, blank string, numeric zero, and non-zero string.
- [ ] Run focused test and confirm expected RED.
- [ ] Implement `load_survey_deficiency_summary(database_path, *, ccn=TARGET_CCN)`.
- [ ] Preserve source attribute strings; return every declared field with its value state.
- [ ] Run focused tests and Ruff; confirm GREEN.

### Task 2: Native Survey & Deficiency page

**Files:**
- Create: `pages/3_Survey_Deficiencies.py`
- Modify: `app.py`
- Create: `tests/unit/test_survey_deficiencies_app.py`
- Modify: `tests/unit/test_dashboard_app.py`

- [ ] Add AppTest coverage for missing configuration, successful rendering, exact cycle2/3 label, summary scope disclosure, and all unavailable states.
- [ ] Run the page AppTest and establish RED.
- [ ] Implement the page with identity, Cycle 1 (0–12 months), Cycle 2/3 (13–36 months), and three-year summary sections.
- [ ] Include exact source survey date, source processing date, footnote, values, and field states; no calculation or relabeling.
- [ ] Add one native top-navigation page entry while preserving Executive Overview as the default route.
- [ ] Run focused AppTests and Ruff.

### Task 3: Integrated verification and evidence

**Files:**
- Create: `docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md`
- Modify: this plan's completion record.

- [ ] Run the full `uv run pytest -q` suite and `uv run ruff check .` through CI.
- [ ] Check `uv.lock` unchanged; no lock regeneration is expected.
- [ ] Inspect the exact CI head and record test/lint results.
- [ ] Record that the external TASK-0014 DB was not modified; synthetic loader hash test is not a substitute for a real Codespaces before/after hash.
- [ ] Keep the PR draft and unmerged; do not deploy.
- [ ] Leave live Codespaces/database/browser checks open until the owner completes them.

---

## Acceptance checklist

- [ ] Only existing P0 Provider Information row is consumed.
- [ ] No additional CMS dataset is downloaded or queried.
- [ ] The 20 field contract values retain source meaning and status.
- [ ] Cycle2/3 is explicitly combined and labelled.
- [ ] No citation-level analysis or regulatory inference is shown.
- [ ] AppTest, full suite, and Ruff pass.
- [ ] No merge or deployment.
