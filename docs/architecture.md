# Architecture

## Status
This document describes the target architecture and current implementation boundary. The Phase 3 data foundation and Phase 4 descriptive analytics have recorded task-specific completion states; TASK-0014 was owner-accepted on 2026-12-12. TASK-0015's first Streamlit Executive Overview is technically complete on its dedicated feature branch. It reads the selected accepted TASK-0014 DuckDB derivative through a read-only data layer; Codespaces live verification demonstrated successful loading and an unchanged database hash. The remaining dashboard pages and all forecasts are separate future tasks requiring their own authorization.

## Architectural principles
1. **Local-first:** a developer can run the analytical workflow locally without a hosted database or distributed services.
2. **Provenance by construction:** every source-derived dataset can be traced to a source URL, publication/release metadata, retrieval timestamp, and content hash.
3. **Immutable raw layer:** source snapshots are retained as acquired; transformations write new derived artifacts.
4. **Explicit temporal semantics:** publication vintage and reporting period are separate fields. Overlapping rolling periods are not counted as independent observations.
5. **Measure-level analytical integrity:** definitions, directionality, thresholds, eligibility, forecasts, and evaluation remain specific to each quality measure.
6. **Human decision authority:** the product presents evidence and uncertainty; people decide what action, if any, is appropriate.

## Target data flow

```text
CMS public sources
      |
      v
Bronze: immutable source snapshots + manifest + SHA-256
      |
      v
Silver: schema-validated, typed, normalized records
      |
      v
Gold: facility / measure / survey / staffing analytical tables
      |
      +--> Descriptive analytics and WI / U.S. benchmarks
      |
      +--> Measure-specific history and feasibility assessment
                    |
                    v
             Baseline forecasts
                    |
             Chronological evaluation
                    |
             Calibration / explanation (only if justified)
                    |
                    v
             Human decision-support presentation

Streamlit presentation layer reads analytical outputs; it does not own
business logic or source-ingestion logic.
```

## Target technology
- Python and uv for environment and dependency management.
- pandas and Pandera for transformation and schema validation.
- DuckDB for local analytical storage and SQL.
- Plotly and Streamlit for presentation.
- pytest and Ruff for quality gates.
- GitHub Actions for repeatable CI.
- scikit-learn only in the predictive phase, after historical feasibility is demonstrated.

## Planned data layers
- **Bronze:** immutable CMS files/snapshots, exact source URL, dataset identifier, publication date/vintage, retrieval timestamp, file format, SHA-256, and acquisition status.
- **Silver:** validated and normalized records, CCN stored as a string, explicit reporting-period fields, controlled null handling, and lineage to Bronze artifacts.
- **Gold:** provider profile, quality measures, survey/deficiency, penalties, staffing, state/national benchmarks, longitudinal trajectories, and measure-specific prediction features/evaluation.
- **Presentation:** Streamlit pages for executive overview, facility profile, quality measures, survey intelligence, and staffing/benchmark analytics.

## Predictive unit and eligibility
The prediction unit is `facility + measure_code + resident_type + forecast_period`. Each measure must have its own deterioration direction, meaningful-change threshold, trajectory, forecast, eligibility/suppression decision, evaluation, and explanation. A probability is displayed only after suitable calibration. No aggregate facility risk score is permitted.

Before forecasting, the project must establish that archived releases contain comparable distinct reporting periods, identify definition changes, and avoid treating repeated/overlapping snapshots as independent samples. Candidate models must beat an appropriate simple baseline on chronological holdout periods before promotion. Insufficient history means explicit suppression, not fabricated precision.

## Planned dashboard
1. Executive Overview (default target facility)
2. Facility Profile
3. Quality Measures
4. Survey & Deficiency Intelligence
5. Staffing & Benchmark Analytics

Where data supports it, charts should identify target facility value, Wisconsin and U.S. benchmark, relative position in available distributions, reporting period, source freshness, and provenance.

## Current implementation boundary
The accepted data foundations include bounded CMS live-source discovery, immutable Bronze acquisition, offline validation, deterministic Silver transformation, the local DuckDB analytical store, CMS benchmark context, and the TASK-0014 descriptive history derivative. The generated database artifacts remain outside Git. TASK-0015's Executive Overview reads the selected TASK-0014 derivative in read-only mode; ingestion and analytical logic remain outside the presentation layer. Facility Profile, Quality Measures, Survey & Deficiency Intelligence, Staffing & Benchmark Analytics, and all predictive work remain separate tasks.
