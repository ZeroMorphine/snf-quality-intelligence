# TASK-0016 — Facility Profile Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Establish a distinctive, accessible Streamlit visual foundation and add a Facility Profile page without changing the accepted data or analytical contracts.

**Architecture:** Use Streamlit's native theme configuration and native multipage discovery. Reuse `load_executive_overview()` for existing source-validated identity, rating, coverage, and processing-date values; do not add a second query path for fields that have not been verified.

**Tech Stack:** Python 3.12+, uv, Streamlit >=1.50,<2, DuckDB (read-only), pytest/AppTest, Ruff. No new UI dependency.

**Spec:** `docs/superpowers/specs/2026-12-12-task-0016-facility-profile-design.md`

## Global Constraints

- Public, facility-level CMS data for CCN `525554` only.
- Continue using explicit `SNF_QUALITY_DATABASE`; do not auto-discover or choose the latest database.
- All DuckDB access remains read-only.
- The repository is local-first and keeps `[tool.uv] package = false`; do not change packaging or import-path behavior.
- Preserve TASK-0015 provider values, ratings, caveats, data lineage, and provenance.
- No PHI, resident-level data, confidential facility data, credentials, or new facility.
- Do not add a data-serving database, new ETL, API, cache, or data ingestion.
- No aggregate facility risk score, improvement/deterioration label, causal/compliance conclusion, forecast, ranking, or autonomous action.
- Do not introduce React, a frontend framework, custom Streamlit component, third-party theme package, or unnecessary dependency.
- Keep source facts and processing dates clearly identified as source records; do not present them as real-time operational information.

## Review Focus

- Missing database configuration: show the existing actionable setup message rather than a blank page.
- Invalid database or failed TASK-0014 validation: fail closed; do not show partial profile metrics.
- Null/blank ratings: render “Not available”, never zero.
- Unverified provider fields: omit them rather than infer CMS meaning from their names.
- Narrow viewport: stack identity/rating sections without page-level horizontal overflow.

---

### Task 1: Shared visual theme and Executive Overview polish

**Files:**
- Create: `.streamlit/config.toml`
- Modify: `app.py`
- Test: `tests/unit/test_dashboard_app.py`

**Interfaces:**
- Consumes: `load_executive_overview(database_path)` from `src/snf_quality_intelligence/dashboard_data.py`.
- Produces: one consistent Streamlit theme inherited by every page; Executive Overview retains the same data contract and text caveats.

- [ ] **Step 1: Add a regression assertion for the unchanged Executive Overview content hierarchy.** Extend the current AppTest to assert the main facility title, four independent CMS rating labels, source/history coverage labels, and the claims/annual-data caveats remain present.
- [ ] **Step 2: Run the focused AppTest and confirm it passes before visual changes.** This establishes the current behavior baseline.
- [ ] **Step 3: Add `.streamlit/config.toml`.** Use a light base, deep-teal primary accent, near-white main background, cool-neutral secondary surface, dark-slate text, accessible categorical chart colors, a sans-serif font, and restrained border radius. Do not add CSS or a theme package.
- [ ] **Step 4: Refine `app.py` layout using native Streamlit containers, headings, dividers, columns, and spacing.** Keep the most important facts first; group related metrics; do not card-wrap every element or remove existing caveats/provenance. Keep the existing default page behavior.
- [ ] **Step 5: Run the focused AppTest.** Expected: title, all four ratings, source/history metrics, limitations, and provenance labels still render.
- [ ] **Step 6: Commit only the theme and overview changes.**

### Task 2: Facility Profile page

**Files:**
- Create: `pages/1_Facility_Profile.py`
- Create: `tests/unit/test_dashboard_profile.py`

**Interfaces:**
- Consumes: the existing `load_executive_overview(database_path)` return contract; no new database API.
- Produces: a native Streamlit Facility Profile page with verified facility identity, CMS ratings, source coverage, processing-date context, and explicit missing/error states.

- [ ] **Step 1: Write AppTest coverage for the page.** Test missing `SNF_QUALITY_DATABASE`, successful rendering of the verified facility identity, four independent ratings, certified beds, source counts, processing dates, and a null rating displayed as unavailable.
- [ ] **Step 2: Run the new page test and confirm RED** because `pages/1_Facility_Profile.py` does not exist.
- [ ] **Step 3: Implement the page using the existing loader.** Reuse the established import path and error handling. Do not issue SQL from the page and do not duplicate the read-only data layer.
- [ ] **Step 4: Use a content-first layout.** Lead with facility identity and location; show four separate CMS rating metrics; group certified beds and reporting/source coverage beneath; label processing dates as source-processing dates, not freshness or real-time status. Use concise explanatory captions.
- [ ] **Step 5: Run focused AppTest and Ruff.** Expected: all assertions pass; no new lint errors.
- [ ] **Step 6: Commit only the profile page and its tests.**

### Task 3: Integrated verification and evidence

**Files:**
- Modify: `docs/superpowers/plans/2026-12-12-task-0016-facility-profile.md`
- Create: `docs/superpowers/evidence/2026-12-12-task-0016-facility-profile.md`
- Update only after verification: `README.md`, `AGENTS.md`, `tasks/plan.md`, `tasks/todo.md`, `docs/architecture.md`

- [ ] **Step 1: Run `uv lock --check`, `uv run pytest -q`, `uv run ruff check .`, and `git diff --check`.** No dependency change is expected; do not modify `uv.lock` unless implementation proves a new dependency is necessary (none is planned).
- [ ] **Step 2: Live-test the accepted TASK-0014 DuckDB derivative in Codespaces.** Set `PYTHONPATH="$PWD/src"`, configure `SNF_QUALITY_DATABASE` explicitly, run the app, inspect both pages, and compare the selected database SHA-256 before/after.
- [ ] **Step 3: Inspect at 320px, 768px, 1024px, and 1440px.** Confirm logical heading order, keyboard focus/navigation, readable contrast, stacked narrow-screen layout, and no page-level horizontal overflow.
- [ ] **Step 4: Record only observed test, browser, database, and hash results in the evidence report.** A server start or AppTest alone is not evidence of a successful live browser review.
- [ ] **Step 5: Synchronize README, AGENTS, task registers, and architecture only after technical verification.** Keep owner acceptance separate and do not merge to `main`.

---


## Execution record — 2026-12-12

The native theme, Executive Overview refinement, Facility Profile page, and AppTest implementation are present on PR #3. The current PR-head CI quality check passed (run [49039808833](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49039808833)). The owner subsequently confirmed shared five-view/four-viewport rendering, manual keyboard navigation, and unchanged accepted-DuckDB SHA-256; see [TASK-0016 evidence](../evidence/2026-12-12-task-0016-facility-profile.md). The shared smoke check does not replace task-specific review of facility fields and error states or formal owner acceptance.
