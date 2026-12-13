# Architecture

## Status
This document describes the target architecture and current implementation boundary. Phase 3 data foundation is active: TASK-0008 immutable Bronze acquisition, TASK-0009 offline validation, and TASK-0010 Silver transformation are complete; TASK-0010 was owner-accepted on 2026-12-11. TASK-0011 DuckDB analytical storage was owner-accepted on 2026-12-12 after CI and four-build live logical reproducibility verification. Dashboard pages and forecasts do not yet exist.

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
Phase 3 data foundation is active. Implemented foundations include bounded CMS live-source discovery, the three-vintage historical comparability assessment, immutable four-source Bronze acquisition, offline Bronze validation, and the accepted deterministic Silver transformation. TASK-0011 adds the accepted local DuckDB analytical store from the approved Silver run, preserving source-family separation, CCN string identifiers, value states, and full Bronze/Silver lineage. Four external live builds produced matching logical schemas and row-content fingerprints. Database artifacts remain outside Git. The database artifact remains outside Git. Gold descriptive measures, benchmarks, dashboards, and forecasts are later phases and remain outside TASK-0011.
