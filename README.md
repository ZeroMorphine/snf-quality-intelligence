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

**Phase 4 — descriptive analytics.** TASK-0012 facility profile verification was owner-accepted on 2026-12-12: the current CMS Provider Information record for CCN `525554` matched all 12 approved mapped fields in the retained TASK-0011 analytical profile, with zero differences and passing evidence-integrity checks ([verification evidence](docs/superpowers/evidence/2026-12-12-task-0012-facility-profile-verification.md)). TASK-0013 Wisconsin/U.S. benchmarks and TASK-0014 measure-specific descriptive trends remain pending. TASK-0013's P1 State/US Averages source acquisition (`xcdc-v8bm`) requires separate explicit owner authorization. ** TASK-0007's bounded historical comparability assessment, TASK-0008's immutable acquisition, TASK-0009's offline validation, and TASK-0010's Silver transformation are technically complete; TASK-0010 was owner-accepted on 2026-12-11. The retained P0 snapshot contains 69 records across four sources. Silver includes deterministic JSONL outputs, complete record-to-Bronze lineage, and preserved source attributes; Bronze remains unchanged. The latest TASK-0010 verification passed 22 focused tests, 65 full-suite tests, Ruff, and `git diff --check`. The 87 additional Provider attributes are retained with value states but are not all semantically mapped. TASK-0011 DuckDB analytical storage was owner-accepted on 2026-12-12 after CI passed (99 tests and Ruff) and four external live builds produced matching logical schemas, table counts, validation metadata, and canonical row-content fingerprints. The four runs preserve 69 records across the approved sources; database artifacts remain outside Git. Predictive eligibility and forecast development remain separately gated by historical evidence and owner review.

See [CMS live discovery](docs/CMS_LIVE_DISCOVERY.md), [historical archive inventory](docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md), [measure comparability](docs/CMS_MEASURE_COMPARABILITY.md), [source registry](docs/CMS_SOURCE_REGISTRY.md), [ingestion instructions and evidence](docs/CMS_INGESTION.md), and the [task checklist](tasks/todo.md).

See [architecture](docs/architecture.md), [risk register](docs/risk_register.md), [GitHub reference catalog](docs/GITHUB_REFERENCE_CATALOG.md), and [plan](tasks/plan.md).

## Local setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --dev
uv run pytest
uv run ruff check .
```

The application entry point will be added in a later, separately verified phase. Until then, no Streamlit app is available to run.

## Governance

Work proceeds in small, reviewable increments on feature branches. Do not merge to `main`, publish a release, or expand scope without owner review. See [AGENTS.md](AGENTS.md).
