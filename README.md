# SNF Quality Intelligence & Predictive Decision Support

A local-first analytics and research prototype for understanding skilled nursing facility (SNF) quality performance using public CMS data.

**Initial target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN \`525554\`). Facility identity and all source identifiers must be revalidated against current CMS source data before analytical use.

## Purpose

Demonstrate a rigorous, transparent workflow for facility-level quality measurement, benchmarking, longitudinal analysis, and—only where historical evidence supports it—measure-specific deterioration forecasting.

This is a portfolio and decision-support prototype, not a clinical product, regulatory determination, or substitute for professional judgment.

## Guardrails

- Public, facility-level data only. Do not add PHI, resident-level records, credentials, or confidential facility data.
- Human users retain all decision authority. Outputs are descriptive or decision-support signals, never autonomous decisions.
- No aggregate facility risk score. Forecasts are defined and evaluated independently by measure.
- No causal claims, compliance claims, or claims of CMS endorsement.
- Preserve source snapshots, publication metadata, retrieval timestamps, and SHA-256 hashes.
- Distinguish publication snapshots from distinct reporting periods; overlapping periods are not independent observations.
- Suppress forecasts when history, comparability, or validation evidence is inadequate.
- Keep the application local-first and intentionally small. No microservices, Kubernetes, hosted database, mandatory LLM, or resident-level prediction in the MVP.

## Planned stack

Python, uv, Streamlit, DuckDB, pandas, Plotly, Pandera, pytest, Ruff, and GitHub Actions. scikit-learn may be introduced only in the predictive-model phase if justified by data and evaluation.

## Project status

**Phase 2 — historical feasibility.** TASK-0005 current CMS API discovery and TASK-0006 bounded three-vintage archive inventory are complete. TASK-0007's bounded comparability assessment was **owner-accepted on 2026-12-13 for the three-vintage evidence scope only**: exact-period revision evidence, collection intervals, 21 measure-code mappings, specification boundaries, and per-measure descriptive dispositions are documented. The sample does not establish continuous archive coverage, sufficient independent history, or forecast eligibility. TASK-0020 policy approvals remain separate and pending; no predictive model has been trained.

TASK-0008 (immutable ingestion) remains blocked pending owner review and approval of the four P0 sources in the [CMS source registry](docs/CMS_SOURCE_REGISTRY.md). TASK-0007 acceptance does not authorize ingestion or forecasting. TASK-0021 remains gated on TASK-0020 policy approval and sufficient independent comparable history. See [CMS live discovery](docs/CMS_LIVE_DISCOVERY.md), [historical archive inventory](docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md), [measure comparability](docs/CMS_MEASURE_COMPARABILITY.md), and the [task checklist](tasks/todo.md).

See [architecture](docs/architecture.md), [risk register](docs/risk_register.md), [CMS source registry](docs/CMS_SOURCE_REGISTRY.md), [GitHub reference catalog](docs/GITHUB_REFERENCE_CATALOG.md), and [plan](tasks/plan.md).

## Local setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

\`\`\`bash
uv sync --dev
uv run pytest
uv run ruff check .
\`\`\`

The application entry point will be added in a later, separately verified phase. Until then, no Streamlit app is available to run.

## Governance

Work proceeds in small, reviewable increments on feature branches. Do not merge to \`main\`, publish a release, or expand scope without owner review. See [AGENTS.md](AGENTS.md).
