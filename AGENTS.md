# Agent and contributor operating rules

## Authority and scope
- The repository owner is the final decision-maker. Agents may inspect, propose, implement approved repository tasks, and report evidence; they may not merge pull requests, change repository settings, deploy, or broaden scope without explicit owner authorization.
- Treat this repository as independent from `snf-acuity-tools` and all other projects.
- Read this file and the current task/plan before work. The README is the product-goal context.
- Work only on the assigned phase/task. Do not skip gates to make visible progress.

## Product and safety boundaries
- Use public facility-level data only. Never introduce PHI, resident-level data, private operational records, secrets, or credentials.
- This is a portfolio prototype and human decision-support tool, not a clinical diagnostic system, regulatory determination, compliance guarantee, or CMS-endorsed product.
- Human authority is retained. No autonomous operational action.
- Do not create a single aggregate facility risk score.
- Treat each quality measure independently. A forecast requires a documented direction, meaningful-change threshold, comparable history, chronological validation, and measure-specific evaluation. Suppress it when evidence is insufficient.
- Never fabricate metrics, data, provenance, model performance, or source freshness. Distinguish measured facts, assumptions, and hypotheses.
- Preserve raw source snapshots immutably with retrieval/publication metadata and SHA-256. Do not equate repeated publication snapshots with independent reporting periods.

## Engineering constraints
- Keep the system local-first and small: Python, uv, Streamlit, DuckDB, pandas, Plotly, Pandera, pytest, Ruff, and GitHub Actions. Add scikit-learn only when the modeling phase is approved and justified.
- No Kubernetes, microservices, hosted database, mandatory LLM, LangChain, React frontend, or distributed orchestration for the MVP.
- Prefer standard-library solutions and the smallest dependency set that meets the task.
- Add tests for behavior changes. Use chronological splits for time-series evaluation; never random-split longitudinal observations.
- Do not commit raw datasets, generated databases, local environments, credentials, or .env files.
- Do not weaken tests, validation, lint, or CI thresholds to obtain a green result.

## Git and review workflow
- Use a dedicated feature branch. Keep changes small and logically grouped.
- Inspect the current branch, status, and relevant files before editing.
- Run focused tests, full tests, and lint appropriate to the change. Report commands and actual outcomes; never imply a command ran when it did not.
- Do not merge to `main`, force-push, publish a release, or change repository settings without explicit owner approval.
- Report: task completed, files changed, commands run/results, evidence/data status, risks/blockers, owner decisions needed, and next recommended task.

## Current phase gate

**Phase 5 dashboard implementation and shared live smoke verification are complete in reconciled PRs #3 and #10–#14, now ready for owner review; formal owner acceptance remains open. TASK-0011 remains in draft PR #15 pending live evidence.** TASK-0007's bounded historical feasibility assessment was reviewed by the owner on 2026-12-12 as the prerequisite for TASK-0020 authorization. TASK-0008 through TASK-0010 have their recorded implementation/acceptance states. TASK-0011's DuckDB analytical-store implementation is committed on its remote feature branch and CI passed (run `48938184446`), but plan-required live double-build/logical reproducibility, Silver immutability evidence, and explicit owner acceptance remain open. TASK-0012 was owner-accepted on 2026-12-12, but its evidence commit remains local-only and must be pushed/integrated before remote task closure. TASK-0013 benchmark enrichment and TASK-0014 trend implementation/live validation were owner-accepted on 2026-12-12; TASK-0014's corrected external run contains 243 version records and 151 resolved observations, preserves all 8 base tables, and passed 62 focused tests, 200 full-suite tests, Ruff, and `git diff --check`. TASK-0015's Executive Overview is technically complete; owner acceptance remains a separate, unrecorded decision. TASK-0016 through TASK-0019 have reconciled implementations and passing CI in open review PRs #3 and #10–#12. The owner confirmed all five dashboard views render at 320px, 768px, 1024px, and 1440px; manually confirmed keyboard navigation; and verified the accepted TASK-0014 DuckDB hash remained unchanged before/after the full browser session. Browser console/network inspection and task-specific content/interaction reviews remain unassessed; formal owner acceptance for the dashboard tasks remains open. TASK-0020 definitions/eligibility are technically implemented for owner review only: all 21 measures remain forecast-suppressed and thresholds unset. TASK-0021 through TASK-0024, new CMS source acquisition, database mutation, deployment, and merge to `main` remain separately gated.
