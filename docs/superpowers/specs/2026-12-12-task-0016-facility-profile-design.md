# TASK-0016 — Facility Profile and Dashboard Visual Foundation

**Status:** Design proposal for owner review; design work only.
**Repository:** `ZeroMorphine/snf-quality-intelligence`
**Base:** TASK-0015 Executive Overview branch, `9372bde8ee37e1618ff1f0f72d0e641db1def743`
**Target facility:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)

## 1. Intent

Establish a restrained, consistent visual system for the Streamlit dashboard and add the Facility Profile page. The work should make the existing Executive Overview easier to scan while presenting facility identity and verified CMS provider facts in a dedicated page.

This is a presentation-layer task. It does not change the accepted data foundation, add CMS sources, or alter analytical meaning. The dashboard remains local-first and human-directed.

## 2. Goals

- Establish one shared visual language for the current Executive Overview and all future dashboard pages.
- Improve hierarchy, spacing, readability, chart palette, and navigation without replacing Streamlit.
- Add a Facility Profile page using only verified fields available from the accepted TASK-0014 database and documented CMS mappings.
- Keep official CMS ratings separate and source-derived.
- Show missing or unavailable fields explicitly; never coerce them to zero or infer missing facility characteristics.
- Make the pages usable at desktop, tablet, and narrow mobile widths, with keyboard-accessible navigation and controls.
- Preserve the existing Executive Overview's data values, caveats, provenance, and read-only behavior.

## 3. Current state

TASK-0015 provides a single Streamlit page in root `app.py`. It uses native metrics, a small bar chart, dataframes, alerts, and an expandable provenance section. It reads the selected TASK-0014 DuckDB derivative through `dashboard_data.py` using read-only DuckDB access. The accepted dashboard artifact's hash was verified unchanged during live Codespaces use.

The project is local-first. The README and AGENTS rules rule out React, hosted assets, a custom frontend application, or new services for this MVP.

## 4. Approaches considered

### A. Streamlit theme, native layout, and native multipage navigation — selected

Use `.streamlit/config.toml` for the theme; retain Streamlit's native layout, metrics, containers, tables, alerts, and charts; add the Facility Profile as a page in the standard `pages/` directory. Keep CSS to zero unless a concrete, tested accessibility or layout defect cannot be solved with native Streamlit features.

**Why selected:** it improves the entire site while preserving the current architecture, dependency footprint, local-first operation, and existing AppTest coverage.

### B. Third-party theme/component package — rejected

A theme or component package would add another dependency and UI contract for styling that Streamlit already supports. It would create maintenance burden without a demonstrated capability gap.

### C. React/custom frontend or custom Streamlit component — rejected

This conflicts with the MVP's explicit no-React/no-custom-frontend boundary and is disproportionate for a small facility-level analytics application.

## 5. Design direction

Use a clean, restrained healthcare-analytics appearance: deep blue/teal accents, neutral light surfaces, legible dark text, and limited semantic warning colors. Avoid gradients, heavy shadows, oversized hero sections, excessive rounded cards, and color used as the only status cue.

Initial theme proposal (implementation may adjust only to meet measured contrast/accessibility requirements):

- Base: light.
- Primary accent: deep teal (`#176B70`).
- Main background: near-white (`#F8FAFC`).
- Secondary surface: cool neutral (`#EEF3F6`).
- Main text: dark slate (`#1F2937`).
- Chart palette: distinct, contrast-checked blue, teal, amber, and neutral series; no red/green-only encoding.

Use Streamlit's theme configuration and built-in page components. Keep page titles, facility context, section hierarchy, table density, and alert treatment consistent. Use one meaningful page heading, then section headings in order. Use columns only where side-by-side comparison helps. Do not wrap every metric or paragraph in a decorative card.

## 6. Navigation and page structure

Keep root `app.py` as the Executive Overview entry point. Add the Facility Profile through Streamlit's native `pages/` multipage discovery rather than introducing a custom router. The navigation should identify pages clearly and remain keyboard accessible.

The shared visual foundation applies to:

1. Executive Overview (existing `app.py`): presentation-only refinements. Preserve every TASK-0015 source-derived value, caveat, and provenance field.
2. Facility Profile (new page): structured facility identity, profile facts, ratings, source coverage, and source notes.

Future TASK-0017 through TASK-0019 pages inherit the visual theme but remain separately designed and implemented.

## 7. Facility Profile content contract

The page may use the existing accepted TASK-0014 derivative only. Candidate sources already present in that database include `provider_information` and `data_collection_intervals`. Do not infer fields from CMS conventions or add values simply because they are common in other provider datasets.

Before implementing the profile, inventory the exact columns in the selected database and reconcile them against the accepted CMS field mapping/evidence available in the repository. Only display fields whose meaning and provenance are established. If the Task-0012 field mapping/evidence is not available in the active branch, use the confirmed TASK-0015 provider fields and defer any additional fields that cannot be verified.

Expected page sections:

- **Facility identity:** provider name, street address, city, state, ZIP, CCN, and certified bed count.
- **Provider characteristics:** additional provider-information fields only after the exact source column and CMS meaning are verified. Label every value in CMS/source terms.
- **CMS ratings:** four independent values—overall, health inspection, quality measures, and staffing. Do not calculate a combined score.
- **Collection coverage:** source collection interval facts only where the existing table's exact field meanings are validated. Keep collection intervals distinct from CMS publication dates and measure reporting periods.
- **Source notes:** source processing dates and clear unavailable/missing states. Link displayed facts to their source family/table or clearly labeled provenance section.

If a field is missing, blank, suppressed, or unavailable, display its known state as such. Do not present it as zero, a negative finding, or a current operational fact.

## 8. Data and safety boundaries

- Public, facility-level CMS data for CCN `525554` only.
- No PHI, resident-level data, confidential facility data, credentials, or new facility.
- Do not alter source tables, trend tables, raw archives, the accepted database, or any external data artifact.
- Do not add a data-serving database, new ETL, API, cache, or data ingestion.
- Continue using explicit `SNF_QUALITY_DATABASE`; do not auto-discover or choose the latest database.
- All DuckDB access remains read-only.
- No aggregate facility risk score, improvement/deterioration label, causal/compliance conclusion, forecast, ranking, or autonomous action.
- Do not broaden this task into TASK-0017 measure exploration or TASK-0018/0019 analytics.

## 9. Accessibility and responsive behavior

- Meet WCAG 2.1 AA contrast targets for normal and large text.
- Never use color as the only indication of a rating, warning, limitation, or status.
- Provide visible labels and descriptive accessible names for charts and controls.
- Preserve logical heading order, keyboard focus visibility, and tab navigation.
- Test at 320px, 768px, 1024px, and 1440px widths. Sections should reflow without horizontal page overflow; data tables may use their own horizontal scrolling when necessary.
- Provide clear error and unavailable states rather than blank sections.

## 10. Acceptance criteria

1. A shared Streamlit theme is configured without a new UI or styling dependency.
2. Root Executive Overview remains the default page and retains all TASK-0015 data meanings, caveats, and provenance.
3. A Facility Profile page is available through native Streamlit navigation.
4. Every displayed profile field is mapped to an exact existing database column and documented source meaning; unverified fields are omitted.
5. The four CMS ratings remain independent, and null/blank/unavailable values are never changed to zero.
6. The selected DuckDB derivative is opened read-only, and its SHA-256 is unchanged after page use.
7. Missing database, invalid schema, and missing provider facts produce useful error/unavailable states.
8. Full tests, focused AppTests, Ruff, `uv lock --check`, and `git diff --check` pass.
9. Keyboard, contrast, and responsive checks are recorded.
10. No other task, data schema, source acquisition, predictive behavior, deployment, or merge is included.

## 11. Implementation boundary

This document defines the proposed design only. No product code, dependencies, data artifacts, task registers, or runtime behavior are changed by this specification. After owner approval, a separate Superpowers implementation plan will define the file-level TDD sequence and verification commands. TASK-0017 remains a separate design and implementation gate.

## 12. References

- Project product direction and guardrails: `README.md`.
- Engineering authority and local-first constraints: `AGENTS.md`.
- TASK-0015 design and live evidence: `docs/superpowers/specs/2026-12-12-task-0015-executive-overview-design.md` and `docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md`.
- Streamlit theme configuration: https://docs.streamlit.io/develop/concepts/configuration/theming
- Streamlit multipage apps: https://docs.streamlit.io/develop/concepts/multipage-apps
