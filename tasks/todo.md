# Task Checklist

## Phase 0 — Repository foundation
- [x] TASK-0001: Establish repository charter, rules, and initial structure.
- [x] TASK-0002: Establish Python quality gates and CI (GitHub Actions pass confirmed by owner).
- [x] Verify local uv lockfile generation and commit the resulting `uv.lock`.

### Phase 0 checkpoint
- [x] `uv sync --dev --locked` completes with committed lockfile.
- [x] `uv run pytest` passes locally.
- [x] `uv run ruff check .` passes locally.
- [x] GitHub Actions workflow passes on the feature branch (owner-confirmed).
- [x] Owner authorized continuation into Phase 1.

## Phase 1 — CMS source discovery and first live-data slice
- [x] TASK-0003: Revalidate CMS catalog and candidate dataset identifiers; document findings in [CMS_SOURCE_DISCOVERY.md](../docs/CMS_SOURCE_DISCOVERY.md).
- [x] TASK-0004: Publish machine-readable source registry and curated GitHub reference catalog; see [CMS_SOURCE_REGISTRY.md](../docs/CMS_SOURCE_REGISTRY.md).
- [x] Implement bounded CMS discovery client, response parsing, pagination, error handling, and mocked tests.
- [x] TASK-0005 live acceptance: verified current P0 metadata/query behavior, actual CCN property, target-facility sample counts, and MDS offset pagination. See [CMS_LIVE_DISCOVERY.md](../docs/CMS_LIVE_DISCOVERY.md).
- [x] Owner reviewed and approved the four P0 source contracts for TASK-0008 on 2026-12-11; P1/P2 excluded.

## Phase 2 — Historical feasibility
- [x] TASK-0006: Bounded CMS archive inventory and Bethel target-row verification across 2026-06-24, 2026-08-26, and 2026-10-28 vintages. See [CMS_HISTORICAL_ARCHIVE_INVENTORY.md](../docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md).
- [x] TASK-0007: Complete bounded three-vintage same-period, interval, specification, and per-measure descriptive comparability assessment. See [CMS_MEASURE_COMPARABILITY.md](../docs/CMS_MEASURE_COMPARABILITY.md). Forecast eligibility remains unassessed and requires TASK-0020 plus owner review.
- [ ] Owner reviews feasibility findings before predictive development.

## Phase 3 — Data foundation
- [x] TASK-0008: Implement and live-verify immutable acquisition and manifests for the four owner-approved P0 sources. Four-source snapshot and integrity evidence: [CMS_INGESTION.md](../docs/CMS_INGESTION.md).
- [ ] TASK-0009: Plan schema validation and data-quality checks; implementation awaits owner approval of [the validation plan](../docs/superpowers/plans/2026-12-11-task-0009-cms-snapshot-validation.md).
- [ ] TASK-0010: Normalize records and preserve lineage.
- [ ] TASK-0011: DuckDB analytical tables and join-integrity checks.

## Phase 4 — Descriptive analytics
- [ ] TASK-0012: Verify facility profile.
- [ ] TASK-0013: Wisconsin and U.S. benchmarks.
- [ ] TASK-0014: Measure-specific descriptive trend engine.

## Phase 5 — Dashboard
- [ ] TASK-0015: Executive Overview.
- [ ] TASK-0016: Facility Profile.
- [ ] TASK-0017: Quality Measures.
- [ ] TASK-0018: Survey & Deficiency Intelligence.
- [ ] TASK-0019: Staffing & Benchmark Analytics.

## Phase 6 — Predictive decision support
- [ ] TASK-0020: Measure-specific deterioration definitions and eligibility.
- [ ] TASK-0021: Baseline forecasts.
- [ ] TASK-0022: Candidate models and chronological validation.
- [ ] TASK-0023: Calibration and explanations.
- [ ] TASK-0024: Measure-level decision support and suppression.

## Phase 7 — Portfolio release
- [ ] TASK-0025: Reproducibility and regression tests.
- [ ] TASK-0026: Methodology, model cards, evaluation, limitations documentation.
- [ ] TASK-0027: Portfolio presentation and owner-approved release
