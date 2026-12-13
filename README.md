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

**Phase 5 — dashboard (TASK-0015 Executive Overview technically complete; owner acceptance pending).** TASK-0007's bounded historical comparability assessment, TASK-0008's immutable P0 acquisition, TASK-0009's offline validation, TASK-0010's Silver transformation, and TASK-0011's DuckDB analytical-store implementation is committed on its remote feature branch and its CI check passed; the plan-required live double-build/reproducibility evidence and explicit owner acceptance remain outstanding. TASK-0012 facility-profile verification was owner-accepted on 2026-12-12: 12 mapped fields matched the current CMS Provider Information record, with zero differences. Its evidence report is committed locally as `8b53339` on `phase-0/task-0012-facility-profile-verification` and is pending integration into the remote task branch. **TASK-0013 was owner-accepted on 2026-12-12.** Its live CMS State US Averages (`xcdc-v8bm`) capture, 21-field crosswalk, and separate benchmark-enriched DuckDB copy were verified: 20 mappings are context-only, one is suppressed, and none are comparable, so no benchmark deltas are produced. The original P0 database remained unchanged; 150 tests and Ruff passed. See the [TASK-0013 evidence report](docs/superpowers/evidence/2026-12-12-task-0013-state-us-benchmarks.md). TASK-0014's design and implementation plan were owner-approved on 2026-12-12. Its implementation and live validation are technically complete on `phase-0/task-0014-trend-engine-design`: the corrected three-vintage CMS history derivative contains 243 source versions and 151 resolved observations, with all 8 pre-existing TASK-0013 database tables unchanged. The final external database and source/configuration hashes, period coverage, annual footnote-28 handling, specification boundaries, claims overlaps, and verification results are recorded in the [TASK-0014 live evidence report](docs/superpowers/evidence/2026-12-12-task-0014-measure-trends.md). Focused tests passed (62), the full suite passed (200), Ruff passed, and `git diff --check` passed. **TASK-0014 was owner-accepted on 2026-12-12.** This acceptance closes TASK-0014 only. On 2026-12-12, the owner separately authorized TASK-0020 measure-specific deterioration definitions and eligibility screening only; that authorization excludes TASK-0021–TASK-0024 forecasting/model/decision-support work, new CMS acquisition, database mutation, merge, and deployment. TASK-0015's Executive Overview is technically complete on `phase-0/task-0015-executive-overview`. It reads the accepted TASK-0014 DuckDB derivative directly in read-only mode and displays provider ratings, source/history coverage, benchmark mapping dispositions, temporal caveats, and provenance. Codespaces live-data verification succeeded using the accepted external artifact; the Streamlit server started on port 8501 and the owner reported that the web preview opened. The dashboard database SHA-256 was unchanged before and after the session. The refreshed `uv.lock` is committed and pushed. Local verification passed (`uv lock --check`, 211 tests, Ruff, and `git diff --check`); GitHub Actions run [49015516618](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49015516618) also passed 211 tests and Ruff. See the [TASK-0015 live evidence report](docs/superpowers/evidence/2026-12-12-task-0015-executive-overview.md). TASK-0015 technical completion does not imply owner acceptance. TASK-0016 through TASK-0019 are in reconciled draft PRs #3 and #10–#12. Shared live database/browser rendering checks are complete (five views across four viewport widths, with an unchanged database hash); task-specific review and owner acceptance remain separate. TASK-0020 is authorized for definitions/eligibility only; all later predictive implementation remains separately gated. A read-only dashboard data-path verifier is on `phase-0/dashboard-mvp-verifier-reconciled` to validate the accepted TASK-0014 artifact across all four distinct loader functions. Owner-side live verification against the accepted external artifact passed; all five dashboard views rendered at 320px, 768px, 1024px, and 1440px, and the database SHA-256 was unchanged before and after the browser session. The owner has confirmed manual keyboard navigation and interactive controls work. All five views rendered at 320px, 768px, 1024px, and 1440px (20/20 combinations), and the accepted DuckDB hash was unchanged before and after the session. Browser-console cleanliness and network-request inspection were not assessed; task-specific interaction review and formal owner acceptance remain open. PR #14 remains draft and unmerged; task-specific and owner acceptance are separate gates.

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
