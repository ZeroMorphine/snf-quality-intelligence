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

**Phase 5 — dashboard is active.** TASK-0007's bounded historical comparability assessment, TASK-0008's immutable P0 acquisition, TASK-0009's offline validation, TASK-0010's Silver transformation, and TASK-0011's DuckDB analytical store retain their task-specific completion records.

TASK-0012 Facility Profile verification, TASK-0013 State/U.S. benchmark enrichment, and TASK-0014 Measure Trends were owner-accepted on 2026-12-12. TASK-0014's accepted external derivative contains 243 source-version records and 151 resolved observations while preserving all eight original tables.

TASK-0015 Executive Overview, TASK-0016 Visual Foundation / Facility Profile, and TASK-0017 Interactive Quality Measures were owner-accepted on 2026-12-12. Their task-specific evidence records document implementation, verification, and acceptance boundaries.

TASK-0018 Survey & Deficiency Summary was owner-accepted on 2026-12-12 after live Codespaces verification. The owner confirmed the displayed CMS values and source-lineage expander; 252 tests passed, Ruff and diff checks passed, Streamlit started successfully, and the accepted TASK-0014 DuckDB SHA-256 remained unchanged. See the [TASK-0018 evidence report](docs/superpowers/evidence/2026-12-12-task-0018-survey-deficiency-summary.md).

**Next: TASK-0019 — Staffing & Benchmark Analytics.** An implementation, specification, plan, and tests already exist in [PR #12](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/12). The branch requires reconciliation against the accepted TASK-0018 baseline, independent review, current verification, and separate owner acceptance. Its existing implementation does not constitute acceptance or merge authorization.

Predictive eligibility work (TASK-0020), further CMS source acquisition, deployment, and merging to `main` remain separately gated. Existing P0/P1 dataset approvals do not authorize acquisition of additional CMS datasets.

See [CMS live discovery](docs/CMS_LIVE_DISCOVERY.md), [historical archive inventory](docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md), [measure comparability](docs/CMS_MEASURE_COMPARABILITY.md), [source registry](docs/CMS_SOURCE_REGISTRY.md), [ingestion instructions and evidence](docs/CMS_INGESTION.md), and the [task checklist](tasks/todo.md).

See [architecture](docs/architecture.md), [risk register](docs/risk_register.md), [GitHub reference catalog](docs/GITHUB_REFERENCE_CATALOG.md), and [plan](tasks/plan.md).

## Local setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --dev
uv run pytest
uv run ruff check .
export PYTHONPATH="$PWD/src"
SNF_QUALITY_DATABASE=../snf-quality-intelligence-data/duckdb/task-0014-trends/<run-id>/snf_quality_trends.duckdb uv run streamlit run app.py
```

The Executive Overview entry point is `app.py`. Set `SNF_QUALITY_DATABASE` to the accepted TASK-0014 external DuckDB file before launch; the app does not scan for or select a latest run. Because this repository keeps `package = false` and uses a `src/` layout, export `PYTHONPATH="$PWD/src"` in the shell before launching Streamlit.

## Governance

Work proceeds in small, reviewable increments on feature branches. Do not merge to `main`, publish a release, or expand scope without owner review. See [AGENTS.md](AGENTS.md).
