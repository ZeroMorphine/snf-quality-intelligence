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

**Phase 5 dashboard work is in reconciled draft PRs; Phase 6 is authorized for TASK-0020 definitions/eligibility only.** TASK-0007's bounded historical feasibility assessment, TASK-0008's immutable acquisition, TASK-0009's offline validation, TASK-0010's Silver implementation, TASK-0011's DuckDB analytical store, TASK-0012 facility verification, and TASK-0013 benchmark enrichment have their recorded task-specific completion/acceptance states. TASK-0014's approved design, implementation, and live validation are technically complete on `phase-0/task-0014-trend-engine-design`; the corrected external run is documented in `docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md`. Its live run contains 243 version records and 151 resolved observations, preserves all 8 base tables, and passed 62 focused tests, 200 full-suite tests, Ruff, and `git diff --check`. **TASK-0014 was owner-accepted on 2026-12-12.** TASK-0015's Executive Overview is now technically complete on `phase-0/task-0015-executive-overview`: the accepted TASK-0014 derivative loaded in Codespaces, the Streamlit server started and the web preview opened, the dashboard database hash remained unchanged, the lockfile was committed, and 211 local/CI tests plus Ruff passed. See `docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md`. **TASK-0015 owner acceptance is still separate and has not been recorded.** The owner reviewed TASK-0007 and authorized TASK-0020 measure-specific deterioration definitions and eligibility screening only on 2026-12-12. The reconciled proposal is on `phase-0/task-0020-deterioration-eligibility-reconciled`; it keeps all 21 measures forecast-suppressed and numeric thresholds unset. TASK-0021 through TASK-0024, additional CMS source acquisition, database mutation, deployment, and merging to `main` remain separately gated.
