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

**Project status — initial descriptive MVP:** TASK-0007's bounded historical-comparability review was completed and used as a prerequisite for the limited TASK-0020 authorization. TASK-0008 through TASK-0010 have their recorded completion/acceptance states. TASK-0011's DuckDB implementation is committed and CI passed **99 tests plus Ruff** ([run 48938184446](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/48938184446)); it remains in [draft PR #15](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/15) pending the plan-required live double-build, logical-content comparison, Silver input immutability evidence, and owner acceptance. TASK-0012 was owner-accepted on 2026-12-12: 12 mapped fields matched the current CMS Provider Information record with zero differences. Its evidence commit is still local-only and must be pushed/integrated before remote task closure. TASK-0013 and TASK-0014 were owner-accepted on 2026-12-12; TASK-0013 has 20 context-only benchmark mappings, one suppressed, and zero comparable, while TASK-0014 preserves 243 publication versions and 151 resolved observations. TASK-0015 is technically complete; owner acceptance remains unrecorded. TASK-0016 through TASK-0019 have reconciled implementations and passing CI in [PR #3](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/3) and [PRs #10–#12](https://github.com/ZeroMorphine/snf-quality-intelligence/pulls). The owner confirmed all five dashboard views rendered at 320px, 768px, 1024px, and 1440px, manually confirmed keyboard navigation, and verified the accepted TASK-0014 DuckDB hash was unchanged before/after the session. Task-specific content/interaction reviews and formal owner acceptance remain open; browser-console and network-request inspection were not assessed. TASK-0020's definitions/eligibility proposal is implemented in [PR #13](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/13): all 21 measures remain forecast-suppressed and numeric thresholds remain unset. The read-only dashboard verifier is in [PR #14](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/14); latest CI passed **307 tests plus Ruff** ([run 49060391075](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49060391075)). PRs #3 and #10–#14 are open and ready for owner review, but none is approved or merged. No deployment or main-branch change has occurred. TASK-0021 through TASK-0024 require separate explicit authorization.

See [CMS live discovery](docs/CMS_LIVE_DISCOVERY.md), [historical archive inventory](docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md), [measure comparability](docs/CMS_MEASURE_COMPARABILITY.md), [source registry](docs/CMS_SOURCE_REGISTRY.md), [ingestion instructions and evidence](docs/CMS_INGESTION.md), and the [task checklist](tasks/todo.md).

See [architecture](docs/architecture.md), [risk register](docs/risk_register.md), [GitHub reference catalog](docs/GITHUB_REFERENCE_CATALOG.md), and [plan](tasks/plan.md).

## Local setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --dev
uv run pytest
uv run ruff check .
export PYTHONPATH="$PWD/src"
export SNF_QUALITY_DATABASE=../snf-quality-intelligence-data/duckdb/task-0014-trends/20261212T184652.440074Z/snf_quality_trends.duckdb
uv run python -m snf_quality_intelligence.dashboard_mvp_verification
uv run streamlit run app.py
```

The Executive Overview entry point is `app.py`. Set `SNF_QUALITY_DATABASE` to the accepted TASK-0014 external DuckDB file before launch; the app does not scan for or select a latest run. The verifier reads the same accepted artifact in read-only mode, checks all four distinct dashboard loader functions, source lineage, all-resolved trend history, and TASK-0020 suppression invariants, then verifies the database hash is unchanged across those reads. Because this repository keeps `package = false` and uses a `src/` layout, export `PYTHONPATH="$PWD/src"` in the shell before launching Streamlit or running the verifier.

## Governance

Work proceeds in small, reviewable increments on feature branches. Do not merge to `main`, publish a release, or expand scope without owner review. See [AGENTS.md](AGENTS.md).
