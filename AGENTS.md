# Agent and contributor operating rules

## Authority and scope
- The repository owner is the final decision-maker. Agents may inspect, propose, implement approved repository tasks, and report evidence; they may not merge pull requests, change repository settings, deploy, or broaden scope without explicit owner authorization.
- Treat this repository as independent from `snf-acuity-tools` and all other projects.
- Read this file and the current task/plan before work. The README is the product-goal context.
- Work only on the assigned phase/task. Do not skip or bypass gates to make visible progress. Complete work that is not gated and record the precise owner decision needed for any blocked step.

## Product and safety boundaries
- Use public facility-level data only. Never introduce PHI, resident-level data, private operational records, secrets, or credentials.
- This is a portfolio prototype and human decision-support tool, not a clinical diagnostic system, regulatory determination, compliance guarantee, or CMS-endorsed product.
- Human authority is retained. No autonomous operational action.
- Do not create a single aggregate facility risk score.
- Treat each quality measure independently. A forecast requires a documented direction, meaningful-change threshold, comparable history, chronological validation, and measure-specific evaluation. Suppress it when evidence is insufficient.
- Never fabricate metrics, data, provenance, model performance, or source freshness. Distinguish measured facts, assumptions, and hypotheses.
- Preserve raw source snapshots immutably with retrieval/publication metadata and SHA-256. Do not equate repeated publication snapshots with independent reporting periods.
- README.md is the project-level source of truth for purpose, guardrails, active phase/task, roadmap, and canonical links. Keep it synchronized with task plans/checklists and AGENTS.md; do not duplicate the 21-measure policy prose where the machine-readable config is canonical.
- Do not mark proposed measure directions, thresholds, minimum-history requirements, calibration standards, or model eligibility as approved without explicit owner review and evidence. Fail closed when any required policy state is missing or invalid.
- External analytics/research plugins are optional aids, not project runtime dependencies. Do not transmit project data, database artifacts, or source files to an external app/provider without separate approval.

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

**Phase 6 — predictive decision-support foundations are active.** TASK-0015 through TASK-0019 dashboard tasks are owner-accepted. TASK-0019 has its own accepted evidence record; PR #12 remains open and unmerged. Do not merge it or `main`.

**TASK-0020 — Measure-Specific Deterioration and Forecast Eligibility** has completed its technical implementation and CI verification on `phase-0/task-0020-measure-eligibility`, based on accepted TASK-0019 head `b66d8e57da960230bf50c986c151101fe395fdff`. Read README.md, the TASK-0020 design/plan/evidence, `config/measure_deterioration_policy.json`, and its tests before changes. The 21-measure policy contains 17 descriptive-only and four lifecycle/series-suppressed measures. Direction assignments remain proposed from CMS definitions; numeric thresholds and minimum independent-period counts remain unresolved; chronological validation is not started. No measure is forecast-eligible. Code/policy CI run [49073243507](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49073243507) and consolidated-head run [49073741398](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49073741398) each passed 308 tests and Ruff.

Keep the policy file as the canonical per-measure contract. A change to direction, threshold, history minimum, lifecycle state, or forecast disposition requires evidence and owner approval. The runtime evaluator fails closed for missing direction approval, invalid policy disposition, unresolved threshold/history, insufficient comparable history, and incomplete chronological validation. Every descriptive-only policy record must enumerate the unresolved forecast gates in its reason codes.

Owner review of the proposed measure directions, meaningful-change thresholds, minimum independent-period requirements, and forecast eligibility remains pending. The owner accepted TASK-0007's bounded three-vintage historical-comparability assessment on 2026-12-13; that review gate is satisfied only within the scope and limitations recorded in docs/superpowers/evidence/2026-12-13-task-0007-owner-acceptance.md. This does not approve any TASK-0020 policy item or authorize TASK-0021. TASK-0021 remains blocked pending separate TASK-0020 owner decisions, sufficient independent comparable history after specification/lifecycle boundaries, and an approved chronological evaluation design. Review docs/superpowers/reviews/2026-12-13-task-0020-owner-policy-review-matrix.md before requesting those decisions. TASK-0011's owner acceptance/evidence integration remains separately unresolved.

Phase 8 — Grounded Intelligence and Leadership Synthesis is an approved roadmap direction, documented in README.md and tasks/plan.md. It is separate from the predictive path and does not authorize external LLM transmission or integration.

Additional CMS source acquisition, external data transmission, deployment, repository-setting changes, merging, and release remain separately gated.