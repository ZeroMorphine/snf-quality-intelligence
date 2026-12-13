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
- **Owner-approved P1 exception (2026-12-12):** TASK-0013 is authorized to acquire only CMS State US Averages (`xcdc-v8bm`) for Wisconsin and U.S. benchmark research. This is a narrow exception to the four-source P0 approval. It does not authorize Survey Summary (`tbry-pc2d`), Health Deficiencies (`r5ix-sfxw`), Penalties (`g6vv-u9sr`), P2 Ownership (`y2hd-n93e`), or any other P1/P2 source.
- The P1 approval does not expand or modify the P0 ingestion/Silver contracts. The State US Averages source is a cross-sectional snapshot; benchmark comparisons require a documented measure/units/population crosswalk and a defensible temporal basis. Ambiguous fields are context-only or suppressed, not forced into a comparison.

## Planned stack

Python, uv, Streamlit, DuckDB, pandas, Plotly, Pandera, pytest, Ruff, and GitHub Actions. scikit-learn may be introduced only in the predictive-model phase if justified by data and evaluation.

## Project status

**Phase 4 — descriptive analytics.** TASK-0007's bounded historical comparability assessment, TASK-0008's immutable P0 acquisition, TASK-0009's offline validation, TASK-0010's Silver transformation, and TASK-0011's DuckDB analytical store are complete. TASK-0012 facility-profile verification was owner-accepted on 2026-12-12: 12 mapped fields matched the current CMS Provider Information record, with zero differences. Its evidence report was integrated with the owner-accepted TASK-0012 closure on the task branch. **TASK-0013 was owner-accepted on 2026-12-12.** Its live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, and separate benchmark-enriched DuckDB copy were verified: 20 mappings are context-only, one is suppressed, and none are comparable, so no benchmark deltas are produced. The original P0 database remained unchanged; 150 tests and Ruff passed. See the [TASK-0013 evidence report](docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md). TASK-0014's measure-specific descriptive history engine is implemented on the isolated task branch; CI passed 165 tests and Ruff. The report deduplicates exact reporting periods across publication snapshots, retains score/footnote provenance, flags overlapping windows and ambiguous/revised values, and does not infer a trend or forecast. Live execution against the external archive ZIPs and owner acceptance remain pending. See the [TASK-0014 design](docs/superpowers/specs/2026-12-12-task-0014-measure-trends-design.md), [implementation plan](docs/superpowers/plans/2026-12-12-task-0014-measure-trends.md), and [evidence](docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md).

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
