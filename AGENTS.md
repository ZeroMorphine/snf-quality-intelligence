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
- External analytics/research plugins are optional aids, not project runtime dependencies. Hex is restricted to optional read-only statistical research; do not upload or transmit the accepted DuckDB database, project data, or source files to Hex or another provider without separate explicit approval. Deterministic local Python/DuckDB remains authoritative.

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

**TASK-0020 — Measure-Specific Deterioration and Forecast Eligibility** has completed its technical implementation on `phase-0/task-0020-measure-eligibility`, based on accepted TASK-0019 head `b66d8e57da960230bf50c986c151101fe395fdff`. Read README.md, the TASK-0020 design/plan/evidence, `config/measure_deterioration_policy.json`, and its tests before changes. The canonical 21-measure policy contains 17 descriptive-only and four lifecycle/series-suppressed measures, with zero forecast-eligible. The owner approved the exact source-score adverse-direction mapping for all 21 measures on 2026-12-13; all `direction_status` values are `approved`. Numeric thresholds and minimum independent-period counts remain null / `owner_review_required`; chronological validation remains `not_started`. CI after TASK-0014A integration passed 318 tests and Ruff in [run 49157499757](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49157499757); the subsequent owner-direction policy/docs synchronization passed 319 tests and Ruff in [run 49159193989](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49159193989).

Keep the policy file as the canonical per-measure contract. A change to direction, threshold, history minimum, lifecycle state, or forecast disposition requires evidence and owner approval. The runtime evaluator fails closed for missing direction approval, invalid policy disposition, unresolved threshold/history, insufficient comparable history, and incomplete chronological validation. Every descriptive-only policy record must enumerate the unresolved forecast gates in its reason codes.

The source-score direction review is complete: the owner approved the exact 21-measure mapping on 2026-12-13; see `docs/superpowers/evidence/2026-12-13-task-0020-owner-direction-approval.md`. TASK-0007's bounded three-vintage historical-feasibility assessment was separately owner-accepted on 2026-12-13 for the sampled archives and documented limitations only. Numeric thresholds and minimum independent-period requirements remain unresolved and require owner decisions supported by evidence. Do not begin TASK-0021 until those remaining policy gates are resolved, sufficient independent comparable history exists after definition, lifecycle, and risk-adjustment boundaries, a measure-specific chronological evaluation is completed, and TASK-0021 is separately authorized. TASK-0011's owner acceptance/evidence integration remains separately unresolved.

Phase 8 — Grounded Intelligence and Leadership Synthesis is an approved roadmap direction, documented in README.md and tasks/plan.md. It is separate from the predictive path and does not authorize external LLM transmission or integration.

Additional CMS source acquisition, external data transmission, deployment, repository-setting changes, merging, and release remain separately gated.