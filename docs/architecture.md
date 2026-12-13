# Architecture

## Status

The data foundation and descriptive analytics phases have task-specific completion/acceptance records. TASK-0015 through TASK-0019 dashboard tasks are owner-accepted. TASK-0019's staffing page uses the accepted TASK-0014 DuckDB derivative; PR #12 remains open and unmerged.

**TASK-0020 technical implementation is complete** on `phase-0/task-0020-measure-eligibility`. The owner approved the exact source-score adverse-direction mapping for all 21 measures on 2026-12-13; all 21 canonical `direction_status` values are `approved`. The policy remains 17 descriptive-only, four suppressed, and zero forecast-eligible. Numeric meaningful-change thresholds and minimum independent-period requirements remain null / `owner_review_required`; chronological validation remains `not_started`. After PR #21 integrated TASK-0014A, the feature-branch head `3dd588efb5bcce44e98a416a19dae879fe387b8d` passed [run 49157499757](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49157499757): 318 tests and Ruff. The later owner-direction policy/docs synchronization passed 319 tests and Ruff in [run 49159193989](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49159193989). See the canonical policy at `config/measure_deterioration_policy.json` and the [owner decision evidence](docs/superpowers/evidence/2026-12-13-task-0020-owner-direction-approval.md).

TASK-0007's bounded historical-feasibility assessment was owner-accepted on 2026-12-13, and the 21-measure source-score direction mapping was separately owner-approved. The remaining TASK-0021 gates are evidence-supported numeric thresholds, owner-approved minimum independent-period requirements, sufficient comparable history after specification/lifecycle/risk-adjustment boundaries, completed chronological validation, and separate TASK-0021 authorization. TASK-0011 owner acceptance/evidence integration remains separately unresolved. See README.md, tasks/plan.md, and tasks/todo.md for the project-wide roadmap and gates.

## Architectural principles

1. **Local-first:** a developer can run the analytical workflow locally without a hosted database or distributed services.
2. **Provenance by construction:** every source-derived dataset can be traced to a source URL, publication/release metadata, retrieval timestamp, source identifiers, and content hash.
3. **Immutable raw layer:** source snapshots are retained as acquired; transformations write new derived artifacts.
4. **Explicit temporal semantics:** publication vintage and reporting period are separate fields. Overlapping rolling periods are not counted as independent observations.
5. **Measure-level analytical integrity:** definitions, directionality, thresholds, eligibility, forecasts, and evaluation remain specific to each quality measure.
6. **Human decision authority:** the product presents evidence and uncertainty; people decide what action, if any, is appropriate.
7. **Fail-closed policy:** missing or invalid direction approval, threshold, independent history, comparability, or chronological validation prevents forecast eligibility.
8. **Optional language synthesis:** any LLM may draft explanations only from an approved, validated fact payload; it never owns source truth, statistical eligibility, or operational decisions.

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
      +--> Descriptive analytics and WI / U.S. benchmark context
      |        |
      |        v
      |    Streamlit dashboards (read-only analytical access)
      |
      +--> Measure-specific history and feasibility assessment
               |
               v
         TASK-0020 policy and forecast eligibility
               |
        only if every gate passes
               |
               v
         Baseline forecast / candidate models
               |
               v
         Chronological holdout evaluation
               |
               v
         Calibration / explanation (only if justified)
               |
               v
         Human decision-support presentation

Verified, non-suppressed analytical summaries
      |
      v
TASK-0028 validated synthesis payload
      |
      v
TASK-0029 optional LLM wording only
      |
      v
TASK-0030 deterministic output checks
      |
      v
TASK-0031 provenance / audit / human review
      |
      v
Human-reviewed QAPI / leadership briefing
```

The grounded-synthesis path is separate from the forecast path. It may describe verified descriptive analytics before any forecast is eligible. It may not query raw sources or DuckDB, invent findings, expose suppressed measures, or infer causal/compliance conclusions. External LLM transmission remains separately gated. The deterministic dashboard and analytical system must work without an LLM.

Streamlit presentation reads analytical outputs; it does not own source-ingestion logic or the underlying measure policy.

## Technology and dependencies

- Python and uv for environment and dependency management.
- pandas and Pandera for transformation and schema validation where justified by the existing pipeline.
- DuckDB for local analytical storage and SQL.
- Plotly and Streamlit for presentation.
- pytest and Ruff for quality gates.
- GitHub Actions for repeatable CI.
- Use standard-library `Decimal` for TASK-0020 adverse-direction arithmetic.
- scikit-learn, SciPy, or statsmodels may be added in a later modeling task only after measure-specific history and evaluation design justify them. No statistical package is required for TASK-0020.
- No cloud warehouse or external mathematics plugin is part of the authoritative computation path.

## Planned data layers

- **Bronze:** immutable CMS files/snapshots, exact source URL, dataset identifier, publication date/vintage, retrieval timestamp, file format, SHA-256, and acquisition status.
- **Silver:** validated and normalized records, CCN stored as a string, explicit reporting-period fields, controlled null handling, and lineage to Bronze artifacts.
- **Gold:** provider profile, quality measures, survey/deficiency, staffing, state/national benchmark context, longitudinal trajectories, and measure-specific prediction features/evaluation.
- **Policy:** versioned per-measure definitions, direction, unit, threshold approval state, history requirement, specification/lifecycle boundary, and forecast disposition.
- **Presentation:** Streamlit executive overview, facility profile, quality measures, survey/deficiency intelligence, and staffing/benchmark analytics.

## Predictive unit and eligibility

The prediction unit is `facility + measure_code + resident_type + forecast_period`. Each measure must have its own direction, meaningful-change threshold, comparable history, trajectory, forecast, eligibility/suppression decision, evaluation, and explanation. A probability is displayed only after suitable calibration. No aggregate facility risk score is permitted.

The score direction describes the direction of the source-reported measure, not the CMS star rating:

- `higher_is_worse`: an increase in the published measure value is adverse.
- `lower_is_worse`: a decrease in the published measure value is adverse.

This orientation comes from each measure's meaning and CMS documentation. It is not a clinical interpretation of an individual resident. The owner-approved source-score mapping is recorded in `config/measure_deterioration_policy.json` and the linked decision evidence; it does not approve thresholds or forecast eligibility.

A measure becomes forecast-eligible only after all policy gates pass: approved direction, approved measure-specific meaningful-change threshold, approved minimum independent reporting-period requirement, adequate comparable history, completed chronological validation, and no lifecycle/specification suppression. TASK-0020 does not approve numeric thresholds or minimum sample counts. Its initial policy leaves those values null. Publication vintages, rolling periods, annual/quarterly values, and overlapping claims windows must not be mistaken for independent observations.

Before forecasting, the project must establish that archived releases contain comparable distinct reporting periods, identify definition changes, and avoid temporal leakage. Candidate models must beat an appropriate simple baseline on chronological holdout periods before promotion. Insufficient history means explicit suppression, not fabricated precision.

## Planned dashboard

1. Executive Overview (default target facility)
2. Facility Profile
3. Quality Measures
4. Survey & Deficiency Intelligence
5. Staffing & Benchmark Analytics

Where data supports it, charts should identify target facility value, Wisconsin and U.S. benchmark context, reporting period, source freshness, and provenance. A benchmark context must not be converted into a delta or ranking without the required comparability contract.

## Current implementation boundary

The accepted data foundations include bounded CMS live-source discovery, immutable Bronze acquisition, offline validation, deterministic Silver transformation, the local DuckDB analytical store, CMS benchmark context, and the TASK-0014 descriptive history derivative. Generated archive/database artifacts remain outside Git. All five dashboard tasks through TASK-0019 are owner-accepted and use existing analytical outputs.

TASK-0020 adds a versioned 21-measure policy and small pure-Python helper module on a dedicated feature branch. It does not alter accepted data artifacts, acquire new CMS sources, add dependencies, or change the Streamlit pages. TASK-0021 and later predictive tasks remain gated. Phase 8 synthesis remains an optional separate workstream.
