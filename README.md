# SNF Quality Intelligence & Predictive Decision Support

A local-first analytics and research prototype for understanding skilled nursing facility (SNF) quality performance using public CMS data.

**Initial target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`). Facility identity and all source identifiers must be revalidated against current CMS source data before analytical use.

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

**Phase 2 — current CMS source discovery is live-verified; TASK-0006 historical archive inventory is in progress.** The bounded API probe confirmed Bethel Home (CCN `525554`) in the current MDS, claims, and provider datasets, and live pagination retrieved all 17 MDS records. CMS topic archives are cataloged from 2019 through 2026, but actual ZIP contents/manifests and historical facility rows have not yet been verified. No bulk data has been ingested and no predictive model has been trained. The source registry still requires owner review before ingestion.

See [CMS live discovery](docs/CMS_LIVE_DISCOVERY.md) for current API evidence and [CMS historical archive inventory](docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md) for archive coverage and outstanding verification.

See [architecture](docs/architecture.md), [risk register](docs/risk_register.md), [CMS source registry](docs/CMS_SOURCE_REGISTRY.md), [GitHub reference catalog](docs/GITHUB_REFERENCE_CATALOG.md), [plan](tasks/plan.md), and [task checklist](tasks/todo.md).

## Local setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --dev
uv run pytest
uv run ruff check .
uv run streamlit run app.py
```

The application entry point will be added in a later, separately verified phase. Until then, the Streamlit command is a planned workflow, not an available feature.

## Governance

Work proceeds in small, reviewable increments on feature branches. Do not merge to `main`, publish a release, or expand scope without owner review. See [AGENTS.md](AGENTS.md).
