# SNF Quality Intelligence & Predictive Decision Support

A local-first analytics and research prototype for understanding skilled nursing facility (SNF) quality performance using public CMS data.

**Initial target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`). Facility identity and source identifiers must be revalidated against current CMS source data before any new acquisition or analytical run.

## Reproduce the offline demo

The [offline system card and demo](docs/superpowers/evidence/offline-system-card.md) covers the 542-test dashboard baseline,
nine synthetic cases, source lineage and historical acceptance records.
Dashboard CI passed. Final integration, real-data validation, representative
review and release decisions remain open.

## Dashboard presentation under review

Seven Streamlit views share a navy navigation panel, teal accents and a consistent
section header. Executive Overview separates CMS ratings from coverage and shows
exact counts beneath the chart. Briefing Evaluation leads with matched controls,
then separates safety checks from case-level attempts and outcomes.

For a local synthetic review without a facility database, use a provisioned
environment from the repository root and select **Briefing Evaluation**.

```sh
unset SNF_QUALITY_DATABASE
export PYTHONPATH="$PWD/src"
export SNF_BRIEFING_SCORECARD="$PWD/docs/superpowers/evidence/2026-12-29-synthetic-paired-eval-scorecard.json"
uv run --locked streamlit run app.py --server.address 127.0.0.1
```

The overview explains the missing database. The scorecard shows synthetic test
cases only. Independent locked verification passed **40 focused UI/presentation
tests** and **542 full tests** on unchanged rerun, plus Ruff, lock and diff. One
valid-card AppTest hit its existing three-second timeout on the first attempt;
the unchanged target, focused and full-suite reruns passed. Local Streamlit
health and all seven route HTTP requests returned 200 with the accepted database
unset. The original Codespaces link returned HTTP 404 while its workspace was
stopped. Full browser visual review at desktop/phone sizes and real-data
acceptance remain open; local HTTP responses are not a published live site.

## Offline briefing checks under review

The [paired evaluation](docs/superpowers/plans/paired-briefing-evals.md) checks both
unjustified comparisons and excessive refusal. In a synthetic local replay, both
434 and 452 answered with adjacent quarters and withheld the change with an endpoint
missing. Overlapping windows stayed context only. All four injections were blocked.
Independent locked verification on the combined QAPI and evaluation tree passed
23 focused tests (including seven Streamlit AppTests) and 540 full tests. Ruff,
lock and diff checks passed. The [synthetic scorecard snapshot](docs/superpowers/evidence/2026-12-29-synthetic-paired-eval-scorecard.json)
records two grounded answers, two safe withholds, one context-only overlap,
four deliberately injected blocks and zero detected escapes among five emitted
artifacts. It is a small regression fixture, not evidence of live model quality.

Set `SNF_BRIEFING_SCORECARD` to an absolute local v2 JSON path before starting
Streamlit. **Briefing Evaluation** reads the file and checks current source hashes.
It cannot run evaluations or authenticate who created a file. Reproduce the
offline scorecard using the commands in the paired evaluation plan.

These fixtures measure local behavior only. No clinical decision, forecast, live
model evaluation or distribution is authorized. See the [changelog](CHANGELOG.md)
for separate branch results and open review gates.

## Purpose

Demonstrate a rigorous, transparent workflow for facility-level quality measurement, contextual benchmarking, longitudinal analysis, and—only where measure-specific historical evidence and chronological evaluation justify it—deterioration forecasting.

The project has two distinct future decision-support paths:

1. **Deterministic analytics and predictive decision support:** what facility-level quality measures may deteriorate, with measure-specific uncertainty, eligibility, evaluation, and suppression.
2. **Grounded leadership synthesis:** what verified, non-suppressed findings mean when summarized for QAPI and clinical leadership. This is a separate optional workstream; the LLM does not determine measure direction, eligibility, thresholds, forecasts, or source truth.

This is a portfolio and decision-support prototype, not a clinical product, regulatory determination, or substitute for professional judgment.

## Product and data guardrails

- Public, facility-level data only. Do not add PHI, resident-level records, confidential facility records, credentials, or secrets.
- Human users retain all decision authority. Outputs are descriptive or decision-support signals, never autonomous decisions.
- No aggregate facility risk score. Each measure has its own source family, resident population, definition, direction, threshold, trajectory, eligibility, evaluation, and explanation.
- No causal claims, compliance claims, resident-level clinical advice, or claims of CMS endorsement.
- Preserve source snapshots, publication metadata, retrieval timestamps, source identifiers, processing dates, and SHA-256 hashes.
- Distinguish publication snapshots from independent reporting periods. Overlapping rolling periods and repeated release vintages are not independent observations.
- Preserve missing, blank, unavailable, zero, duplicate, conflicting, and footnoted states; never coerce them into a favorable numeric result.
- Segment or suppress incompatible measure definitions, risk-adjustment changes, resident populations, annual/quarterly grains, and claims windows.
- Suppress forecasts when history, comparability, thresholds, calibration, or validation evidence is inadequate.
- The accepted TASK-0014 database and other accepted source artifacts are read-only inputs to later analysis. New derivatives require separate task scope and immutable lineage.
- Keep the application local-first and intentionally small. No microservices, Kubernetes, hosted database, mandatory LLM, LangChain, React frontend, or resident-level prediction in the MVP.
- External integrations or data transmission require separate approval. Do not send database artifacts or project data to a cloud analytics/LLM service merely because a plugin is available.

### Leadership-facing usability standard

- Design leadership-facing pages and briefings for their actual users, including Directors of Nursing (DONs), Administrators, and QAPI/clinical quality leaders—not only developers or analysts.
- Define technical terms in plain language at the point of use. Explain what counts represent, the reporting period and unit, and whether periods overlap or are comparable.
- Distinguish data availability, definition comparability, descriptive chartability, policy status, and forecast eligibility; never collapse these into a single readiness or risk label.
- Explain what a status means, why it appears, what the user can and cannot conclude, and what evidence or approval remains necessary.
- Validate usability with representative user tasks and comprehension checks, not visual rendering alone. Keep human decision authority and avoid unsupported clinical, causal, regulatory, or predictive claims.

### Approved CMS source scope

- Four P0 datasets were owner-approved for initial source acquisition and data foundation work.
- **Owner-approved P1 exception (2026-12-12):** TASK-0013 acquired only CMS State US Averages (`xcdc-v8bm`) for Wisconsin and U.S. benchmark research. This is a narrow exception to the four-source P0 approval. It does not authorize Survey Summary (`tbry-pc2d`), Health Deficiencies (`r5ix-sfxw`), Penalties (`g6vv-u9sr`), P2 Ownership (`y2hd-n93e`), or any other P1/P2 source.
- The State US Averages source is cross-sectional context. A benchmark comparison requires an exact measure/units/population crosswalk and defensible temporal basis. Ambiguous fields are context-only or suppressed, never forced into a comparison.
- Existing source approvals do not authorize refreshes, new sources, or new acquisitions in later tasks without explicit scope approval.

## Technology and analytical method

The project uses Python, uv, Streamlit, DuckDB, pandas, Plotly, pytest, Ruff, and GitHub Actions. The repository prefers standard-library implementations and the smallest dependency set that satisfies a task. The downstream statistical method ladder and validation restrictions are recorded in the [TASK-0020 design](docs/superpowers/specs/2026-12-12-task-0020-measure-eligibility-design.md).

- Use `Decimal` for exact measure-direction arithmetic where values are represented as decimal strings.
- Use DuckDB for local analytical storage and SQL; keep source ingestion, analytical rules, and UI responsibilities separate.
- Use chronological evaluation (walk-forward or expanding-window where appropriate) for longitudinal forecasting. Random train/test splits are prohibited.
- Evaluate every candidate against a simple, measure-appropriate baseline before considering promotion.
- Model selection follows the observed statistical unit: published percentages are not binomial samples without denominators; risk-standardized claims rates are not raw counts; annual measures remain annual; overlapping claims windows are not regular independent quarters.
- Candidate ladder for later tasks: naive persistence; drift/simple trend if comparable periods support it; seasonal-naive or exponential smoothing only for regular series with repeated cycles; ARIMA/state-space only after enough stable observations and chronological holdouts. Binomial GLMs require numerator/denominator data; negative-binomial count models require event counts and exposure. Hierarchical/Bayesian models require a justified, owner-approved multi-facility cohort.
- Use expanding-window/rolling-origin evaluation. Report measure- and horizon-specific MAE/RMSE, MASE only with a valid scaling series, signed bias, and prediction-interval coverage/width when evidence supports them. Do not claim calibrated probabilities without adequate holdouts.
- scikit-learn, SciPy, or statsmodels may be introduced in a later, explicitly scoped modeling task only when measure history and evaluation design justify them. They are not required for TASK-0020.
- A probability is not displayed until calibration is evaluated and defensible.
- LLM synthesis, when separately authorized, receives only a validated payload of approved facts and references. It does not query DuckDB, source data, or decide which measures are suppressed.

### Optional research tools

Plugin discovery identified **Data** as a general-purpose analysis app, **Scite** as a scientific-literature/citation research app, and **Hex** as a connected-source analytics/notebook platform. Hex has been selected only as an optional read-only statistical research aid; its connection is pending and it is not a project runtime dependency, source of truth, policy evaluator, or replacement for the deterministic Python/DuckDB engine. No project database, source file, or data has been transmitted to Hex. Any future transfer requires separate explicit approval. Local, reproducible Python analysis remains authoritative.

## Current project status

**Phase 6 — Predictive decision-support foundations are active.** Dashboard tasks TASK-0015 through TASK-0019 are owner-accepted. TASK-0019 remains on PR #12, open and unmerged; acceptance does not authorize merge to `main`.

### Active task: TASK-0020 — Measure-Specific Deterioration and Forecast Eligibility

Implementation branch: `phase-0/task-0020-measure-eligibility`  
Base: accepted TASK-0019 head `b66d8e57da960230bf50c986c151101fe395fdff`.

TASK-0020 defines the policy and fail-closed rules for the 21 currently crosswalked MDS and Medicare claims measures. Its canonical artifacts are:

- [Measure deterioration policy](config/measure_deterioration_policy.json) — one explicit record per measure, including outcome direction, source unit, CMS specification lineage, threshold state, history requirement, lifecycle state, eligibility disposition, and evidence references.
- [TASK-0020 design](docs/superpowers/specs/2026-12-12-task-0020-measure-eligibility-design.md).
- [TASK-0020 implementation plan](docs/superpowers/plans/2026-12-12-task-0020-measure-eligibility.md).
- [Eligibility implementation](src/snf_quality_intelligence/measure_eligibility.py) and [tests](tests/unit/test_measure_eligibility.py).
- [Technical evidence and limitations](docs/superpowers/evidence/2026-12-12-task-0020-measure-eligibility.md).
- [Owner policy review matrix](docs/superpowers/reviews/2026-12-13-task-0020-owner-policy-review-matrix.md) — records the approved source-score directions for all 21 measures; numeric thresholds, minimum independent-history rules, and chronological validation remain open.
- [Merged TASK-0020 PR #20](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/20) — merged on 2026-12-13 into `phase-0/task-0019-staffing-benchmark-reconciled`, not `main`.

Current policy state after the owner decision (2026-12-13):

- 21 measure policies: 17 `descriptive_only` and four `suppressed` because of retirement or a series-definition transition.
- Source-score adverse direction is owner-approved for all 21 measures; this resolves only the direction gate, not forecast eligibility.
- Numeric meaningful-change thresholds are null and marked `owner_review_required`.
- Minimum independent reporting-period requirements are null and marked `owner_review_required`.
- Chronological validation is `not_started`; no measure is forecast-eligible. Descriptive-only measures retain reason codes for the unresolved threshold, minimum-history, and chronological-validation gates.
- PDC 409 and 472 are scheduled for removal from the NHQI measure set effective 2027-01-01; PDC 410 is scheduled for a hybrid Falls with Major Injury specification effective 2027-01-01; PDC 481 has a legacy-to-hybrid series boundary effective 2026-01-01.
- Annual influenza measures remain annual; claims reporting periods remain exact source date ranges and are not converted to quarters or treated as independent when overlapping.

TASK-0020 technical implementation and CI verification are complete. The owner approved the exact source-score adverse-direction mapping for all 21 measures on 2026-12-13; the canonical policy records all 21 directions as `approved`. The policy remains 17 `descriptive_only`, four `suppressed`, and zero forecast-eligible. Numeric meaningful-change thresholds and minimum independent-period requirements remain null / `owner_review_required`; chronological validation remains `not_started`. The TASK-0014A integration into the TASK-0020 feature branch passed [run 49157499757](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49157499757): 318 tests and Ruff. The subsequent owner-decision synchronization passed [run 49159193989](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49159193989): 319 tests and Ruff. PR #20 then merged into `phase-0/task-0019-staffing-benchmark-reconciled` by [merge commit `9e1f8f4`](https://github.com/ZeroMorphine/snf-quality-intelligence/commit/9e1f8f43f2e5e59f6aae6ebc814320eb36f41d19), not `main`. TASK-0007's bounded three-vintage feasibility assessment was separately owner-accepted for its sampled archives and stated limitations only. TASK-0021 remains gated on evidence-supported numeric thresholds, owner-approved minimum independent-period requirements, sufficient comparable history after definition/lifecycle/risk-adjustment boundaries, completed chronological validation, and separate authorization. TASK-0020 did not fit models, acquire data, modify accepted databases, or introduce statistical dependencies.

### Owner-reviewed milestone — TASK-0007 historical feasibility

TASK-0007's bounded three-vintage comparability assessment was **owner-accepted on 2026-12-13**, limited to the June 24, August 26, and October 28, 2026 CMS archive samples and the findings/limitations recorded in [CMS_MEASURE_COMPARABILITY.md](docs/CMS_MEASURE_COMPARABILITY.md). Only codes 454 and 472 had one exact repeated MDS reporting period between June and August, with compared score/footnote/description/Five-Star fields unchanged; no exact claims reporting periods repeated. The three-vintage sample does not establish sufficient independent history or forecasting eligibility.

The [TASK-0007 owner acceptance evidence](docs/superpowers/evidence/2026-12-13-task-0007-owner-acceptance.md) records its bounded scope and exclusions. The separate [TASK-0020 owner direction approval](docs/superpowers/evidence/2026-12-13-task-0020-owner-direction-approval.md) records the approved mapping. Thresholds, minimum independent-period rules, and chronological validation remain unresolved; TASK-0021 is not authorized.

### Prior accepted milestones

- **TASK-0011:** [DuckDB analytical store](docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md) accepted on its dedicated branch on 2026-12-12 with documented evidence limits. PR #15 remains unmerged.
- **TASK-0012:** [Facility profile](docs/superpowers/evidence/2026-12-12-task-0012-facility-profile-verification.md) accepted on 2026-12-12. All 12 mapped fields matched. Public evidence restored from `61f8aa3` as documentation only.
- **TASK-0013:** State/U.S. benchmark enrichment owner-accepted 2026-12-12; 21-field crosswalk, with contextual/suppressed handling rather than unsupported deltas.
- **TASK-0014:** Measure Trends owner-accepted 2026-12-12. The corrected three-vintage history derivative contains 243 source-occurrence versions and 151 resolved canonical observations while preserving all eight original tables. These counts span different measures and periods; they are not a per-measure independent sample size.
- **TASK-0015:** Executive Overview owner-accepted 2026-12-12.
- **TASK-0016:** Facility Profile owner-accepted 2026-12-12.
- **TASK-0017:** Interactive Quality Measures owner-accepted 2026-12-12.
- **TASK-0018:** Survey & Deficiency Summary owner-accepted 2026-12-12 after live Codespaces verification.
- **TASK-0019:** Staffing & Benchmark Analytics owner-accepted 2026-12-12 after independent crosswalk review, CI, and live Codespaces review. The accepted TASK-0014 DuckDB hash was unchanged before and after launch. [Evidence](docs/superpowers/evidence/2026-12-12-task-0019-staffing-benchmark-analytics.md).

### Descriptive-trend follow-up: TASK-0014A — Read-only Per-Measure Coverage Audit

The read-only audit and per-measure review have run against the accepted external TASK-0014 database. The audit processed all 21 policy measures and reconciled **151 canonical observations** across 90 MDS quarter points, 45 rolling four-quarter windows, four annual MDS periods, and 12 claims reporting periods; it also retained the 243 publication/source-occurrence versions as separate lineage records. All 151 observations were resolved and present, with no unmapped policy keys. The accepted database SHA-256 was identical before and after the audit.

The per-measure review found:
- 15 MDS measures with six displayable quarter points each, covering 2025Q1–2026Q2.
- 10 measures with one continuous six-quarter descriptive segment.
- Five measures split into separate specification-consistent segments: 401, 451, 479, and 480 at the V16-to-V18 boundary effective 2026-01-01; 481 at its legacy-to-hybrid boundary effective 2026-01-01. Each has four pre-boundary and two post-boundary quarter points; do not bridge those segments.
- Annual measures 454 and 472 each have two annual periods and no quarterly points.
- Claims measures 521, 522, 551, and 552 each have three exact reporting periods; all are overlapping and are not independent quarterly observations.

All 21 policy records retain their TASK-0020 states: 17 descriptive-only, four suppressed, and zero forecast-eligible. Approved source-score directions, owner-review-required threshold/history, and not-started chronological-validation states are preserved. The scheduled 2027-01-01 removals, hybrid respecification, and V19 risk-adjustment events for 406, 451, 479, and 480 remain explicit in the audit timeline. The audit keeps post-recalibration quarterly points in separate display runs. The current accepted history ends at 2026Q2, before V19 takes effect.

The reconciled TASK-0014A code head passed GitHub Actions [run 49151919958](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49151919958): Python 3.12.16, **317 tests passed in 11.36 seconds**, and Ruff **All checks passed**. A/T20 history was integrated through merge commit `af28356a196c93b0e26460cd9741ae84cffec2b2`; final A handoff head `3e8f73ae801fac676c5118851a3708d546f055f6` passed [integration run 49156126931](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49156126931). PR #21 was then merged into the TASK-0020 feature branch by `3dd588efb5bcce44e98a416a19dae879fe387b8d`; post-merge [run 49157499757](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49157499757) passed 318 tests and Ruff. This did not promote `main`. [Live evidence](docs/superpowers/evidence/2026-12-13-task-0014a-codespaces-coverage-audit.md) · [Merged PR #21](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/21).

TASK-0014A is accepted for the owner-directed read-only descriptive handoff. It does not set a minimum history count, change TASK-0020 gate states, approve deterioration classifications or forecasts, alter the accepted database, acquire data, or transmit data. TASK-0020 source-score direction approval is recorded separately; threshold/history and chronological-validation gates remain open and TASK-0021 remains gated. PR #21 was merged into the TASK-0020 feature branch via `3dd588efb5bcce44e98a416a19dae879fe387b8d`; this did not merge `main`.

### Descriptive dashboard follow-up: TASK-0014B — Measure Readiness

The **Measure Readiness** Streamlit page presents the TASK-0014A coverage audit as a per-measure matrix and specification/lifecycle timeline. It calls the existing `audit_measure_coverage()` function against the explicitly configured `SNF_QUALITY_DATABASE`; the audit remains the sole source of coverage counts and policy-gate states.

The updated page has a DON-facing at-a-glance summary, a plain-language interpretation guide, four explained summary metrics, and a collapsed detailed audit matrix. It distinguishes quarterly MDS results, rolling four-quarter windows, annual MDS results, and claims date ranges; explains when measure-definition or risk-adjustment changes split quarterly runs; and clarifies that descriptive-only/suppressed are forecast-policy statuses, not quality ratings. The new view does not change the canonical TASK-0020 policy or any analytical calculation.

The existing **Quality Measures** page remains the place to inspect source-reported values, selectable quarterly trajectories, annual/rolling/claims observations, and source lineage. TASK-0014B adds no duplicate chart logic, SQL, caching, dependency, or data abstraction.

The prior leadership-summary branch-head run [#640](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49146227974) passed 325 tests and Ruff. The later isolated-quarterly-point regression test and summary wording fix were verified on implementation commit `5cb3cae85805bdd021ba99e94b071bfcce7b86f6` by GitHub Actions [run 49154263733](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49154263733): Python 3.12.16, **327 tests passed in 11.71 seconds**, Ruff **All checks passed**. The earlier page version passed Codespaces startup, user visual review, full-suite verification, and an unchanged before/after database SHA-256 of `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. The owner accepted the current Codespaces visual review on 2026-12-14; the accepted TASK-0014 post-review hash matched the established baseline. A separate representative DON/QAPI comprehension validation remains unperformed. See [owner review evidence](docs/superpowers/evidence/2026-12-14-owner-codespaces-visual-review.md).

The user reinforced the product-wide leadership-usability standard for DONs, Administrators, and QAPI/clinical quality leaders. The new page includes the first plain-language summary and interpretation guide. Representative DON/QAPI comprehension checks remain a separate validation need; visual rendering alone does not establish usability.

TASK-0014B remains presentation-only. Its code implementation and CI review are complete for the technical handoff. It does not alter the accepted database, acquire or refresh CMS data, change TASK-0020 policy, authorize forecasts, or transmit project data to Hex. TASK-0007's bounded review is accepted; TASK-0020 source-score directions are owner-approved, while threshold/history and chronological-validation gates remain open. The owner accepted the current Codespaces visual review on 2026-12-14; the accepted TASK-0014 database post-review SHA-256 matched the established baseline. A separate representative DON/QAPI comprehension exercise remains unperformed. See [owner visual-review evidence](docs/superpowers/evidence/2026-12-14-owner-codespaces-visual-review.md). PR #21 was merged into the TASK-0020 feature branch via `3dd588efb5bcce44e98a416a19dae879fe387b8d`; PR #22 remains open/draft/unmerged against the retained A branch. [Design](docs/superpowers/specs/2026-12-13-task-0014b-measure-readiness-presentation-design.md) · [Plan](docs/superpowers/plans/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Evidence](docs/superpowers/evidence/2026-12-13-task-0014b-measure-readiness-presentation.md) · [Draft PR #22](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/22).

### TASK-0032 — Deterministic Descriptive Interpretation

**Status:** Product-code implementation and CI technical verification and owner visual review are accepted; original Codespaces checks, representative DON/QAPI comprehension, and integration remain open.

TASK-0032 adds a deterministic, measure-specific interpretation panel to the existing Quality Measures page. It compares only adjacent, comparable MDS quarterly observations or consecutive, non-overlapping MDS annual periods, uses the owner-approved source-score direction and configured difference unit, and withholds interpretation for invalid or non-comparable observations. Claims periods and four-quarter rolling windows remain context-only. The page now displays the latest source-observation state when a comparison is withheld and explicitly states that meaningful-change thresholds remain unresolved and all displayed differences are descriptive only. It reuses canonical TASK-0014 observations and TASK-0020 policy; it adds no threshold, severity label, forecast, LLM, dependency, database write, or new data acquisition.

GitHub Actions [historical run 49204670794](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49204670794) passed **367 tests** and Ruff on commit `e58a08186b1e24ea5fc6fc2a99f3a48f3ab27c00` (Python 3.12.16). The owner subsequently launched the Codespaces application against the accepted TASK-0014 database, visually reviewed the dashboard, and accepted the visual result. The post-review SHA-256 matched the established accepted baseline (`903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`). The detached clone passed lock and working-tree diff checks. Original Codespaces checks remain open and no representative DON/QAPI comprehension exercise has been recorded. See [owner review evidence](docs/superpowers/evidence/2026-12-14-owner-codespaces-visual-review.md).

The dedicated implementation branch is based on TASK-0014B head `c2b1a95e66c8532b544b885d1553253948aff13d`. Draft [PR #23](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/23) targets that same TASK-0014B branch; resolve the PR #22 integration and usability dependency before merging TASK-0032. [Approved design](docs/superpowers/specs/2026-12-13-task-0032-descriptive-interpretation-design.md) · [Implementation plan](docs/superpowers/plans/2026-12-13-task-0032-descriptive-interpretation.md) · [Technical evidence](docs/superpowers/evidence/2026-12-13-task-0032-descriptive-interpretation.md) · [Branch](https://github.com/ZeroMorphine/snf-quality-intelligence/tree/phase-0/task-0032-descriptive-interpretation).

## Forward roadmap

### Descriptive interpretation follow-up (pre-forecast)

- **TASK-0032:** Deterministic Descriptive Interpretation — implementation and CI technical verification are complete (367 tests and Ruff; historical CI run 49204670794); draft PR #23 targets the TASK-0014B branch. Owner Codespaces visual review and the accepted-database post-review hash check are recorded as accepted; Detached `fb7b5b4` passed 367 tests, Ruff, lock and working-tree diff with clean status. Historical documentation whitespace was flagged. Original Codespaces checks and representative DON/QAPI comprehension remain open. This extends the existing Quality Measures page and does not open the forecasting gate.

### Phase 6 — Predictive decision support

- **TASK-0020:** Measure-specific deterioration direction, threshold state, lifecycle and forecast eligibility (active).
- **TASK-0021:** Simple baseline forecasts, only for measures that satisfy approved eligibility gates.
- **TASK-0022:** Candidate models and chronological validation, only where sufficient history exists.
- **TASK-0023:** Calibration and feature explanations, only if supported by model type and evidence.
- **TASK-0024:** Measure-level status and suppression logic, preserving uncertainty and human decision authority.

### Phase 7 — Portfolio reproducibility and release

- **TASK-0025:** Offline reproducibility verified on `dc85b7f` (542 tests). Final integration and accepted-data replay pending. See the [offline system card and demo](docs/superpowers/evidence/offline-system-card.md).
- **TASK-0026:** Methodology, evaluation and limits documented. Representative validation and final review pending.
- **TASK-0027:** Internal demo procedure ready. Presentation review, tagged release and distribution require separate approval.

### Phase 8 — Grounded Intelligence and Leadership Synthesis

This is a separate optional path, not part of the predictive model. It may use descriptive findings before any forecast is approved, but it must not make predictions or conclusions beyond the verified analytical payload.

- **TASK-0028:** Validated synthesis payload from verified, non-suppressed DuckDB summaries, source lineage, processing dates, comparability status, missingness, and limitations. Codespaces verification on 2026-12-14: **368 tests passed**, `uv lock --check` passed, project Ruff passed, and `git diff --check` completed without a reported error; the accepted DuckDB SHA-256 matched `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. The earlier unrelated dashboard Streamlit AppTest timeout did not reproduce in this later full-suite run. Representative DON/QAPI comprehension remains explicitly deferred. See [TASK-0028 evidence](docs/superpowers/evidence/2026-12-14-task-0028-validated-synthesis-payload.md).
- **TASK-0029:** Local drafting is the CLI default. Review the deterministic summary, source evidence and limitations together. Independent locked verification of revision two passed 119 focused and 486 full pytest cases and Ruff. Revision three adds policy checks before rendering and provider projection. Independent locked verification of revision three on Python 3.12.16 passed 130 focused tests in 0.44s and 497 full-suite tests in 13.42s. Ruff, lock, diff and protected-file checks passed. Accepted-data, print and DON/QAPI reviews remain open. See [continuation evidence](docs/superpowers/evidence/2026-12-28-briefing-continuation.md).
- **TASK-0030:** Deterministic publication gate implemented on `phase-0/task-0030-briefing-publication-gate`; final branch CI passed 432 tests and Ruff (run [49336139860](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49336139860)). The gate validates payload-bound references, lineage, values, aggregate/coverage counts, comparability, prohibited claims, and missingness. Local Codespaces lock/diff/clean-state checks remain open; automated wording checks do not replace human review. See [TASK-0030 evidence](docs/superpowers/evidence/2026-12-14-task-0030-briefing-publication-gate.md). Detached `9527d32` passed 432 tests, Ruff, lock and working-tree diff with clean status.
- **TASK-0031:** Saved drafts include a generation audit with human review pending. Owner approval and distribution remain separate.

Use a new path outside the repository. The command checks the accepted database SHA-256 before and after generation. Omit `--output` for exact UTF-8 Markdown on stdout. Add `--audit-output PATH` with either mode to save the audit at a new explicit path. Without either option no files are created.

```sh
uv sync --locked --dev --python 3.12
PYTHONPATH=src uv run --locked python scripts/draft_leadership_briefing.py \
  --database "$TASK_0014_DB" --output "$HOME/leadership-draft.md"
```

The default replaces the Markdown extension with `.audit.json`, correcting the first continuation patch’s appended suffix. Keep the adjacent `leadership-draft.audit.json` with the draft. Treat a missing or mismatched pair as unusable. The optional `llm` extra and explicit `--provider openai` select remote wording from a fixed vocabulary. A model flag alone cannot enable transmission. Separate authorization is required before any live request. No automatic distribution or operational action is authorized.

### Offline QAPI review proof

The [offline review design and evidence](docs/superpowers/plans/qapi-offline-review.md) describe a one-page leadership summary linked by SHA-256 to the payload and full Markdown appendix. Deterministic checks run before a synthetic judge assesses grounding, limitations, clarity and clinical neutrality. A mock pass cannot authorize distribution.

Run the focused checks from the repository root with locked development dependencies installed.

```sh
uv run --locked pytest -q tests/unit/test_briefing_drafting.py
```

The proof runs in memory. The drafting CLI remains unchanged. Live cross-family judging, accepted-database verification, real-data pagination and DON/QAPI review remain open. No release or distribution is authorized.

## Project records

- [CMS live discovery](docs/CMS_LIVE_DISCOVERY.md)
- [Historical archive inventory](docs/CMS_HISTORICAL_ARCHIVE_INVENTORY.md)
- [Measure comparability](docs/CMS_MEASURE_COMPARABILITY.md)
- [CMS source registry](docs/CMS_SOURCE_REGISTRY.md)
- [Ingestion instructions and evidence](docs/CMS_INGESTION.md)
- [Architecture](docs/architecture.md)
- [Risk register](docs/risk_register.md)
- [Task checklist](tasks/todo.md)
- [Implementation plan](tasks/plan.md)
- [Contributor/agent rules](AGENTS.md)

## Local setup

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --dev
uv run pytest
uv run ruff check .
export PYTHONPATH="$PWD/src"
SNF_QUALITY_DATABASE=../snf-quality-intelligence-data/duckdb/task-0014-trends/<run-id>/snf_quality_trends.duckdb uv run streamlit run app.py
```

The Executive Overview entry point is `app.py`. Set `SNF_QUALITY_DATABASE` to the accepted TASK-0014 external DuckDB file before launch; the app does not scan for or select the latest run. Because this repository keeps `package = false` and uses a `src/` layout, export `PYTHONPATH="$PWD/src"` in the shell before launching Streamlit.

## Governance

Work proceeds in small, reviewable increments on dedicated feature branches. The repository owner retains final decision authority. Do not bypass required owner review or task gates, merge pull requests, change repository settings, deploy, publish releases, acquire new CMS sources, or expand scope without explicit authorization. See [AGENTS.md](AGENTS.md).
