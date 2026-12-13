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

**Phase 5 — dashboard is active.** TASK-0007 through TASK-0014 retain their task-specific completion and acceptance records. TASK-0015 Executive Overview, TASK-0016 Facility Profile, TASK-0017 Quality Measures, and TASK-0018 Survey & Deficiency Summary have been owner-accepted; see their task evidence and plans. TASK-0018 was accepted on 2026-12-12 following live Codespaces verification, 252 passing tests, Ruff and diff checks, successful Streamlit startup, owner confirmation of displayed CMS values and source-lineage information, and confirmation that the accepted TASK-0014 database hash was unchanged.

**TASK-0019 — Staffing & Benchmark Analytics** has an existing implementation and review branch in [PR #12](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/12). It remains pending independent review, current verification, and owner acceptance. Existing implementation work is not equivalent to task acceptance or merge authorization.

TASK-0020 predictive eligibility, additional CMS source acquisition, deployment, and merging to `main` remain separately gated.
