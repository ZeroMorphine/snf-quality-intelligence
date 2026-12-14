# TASK-0032 — Deterministic Descriptive Interpretation

**Date:** 2026-12-13  
**Status:** Owner-approved design; product implementation committed; CI technical verification passed; live/user-facing validation pending  
**Target:** Bethel Home — Miravida Living, Oshkosh, Wisconsin (CCN `525554`)  
**Parent context:** TASK-0017 Quality Measures Explorer; TASK-0020 owner-approved source-score directions  
**Implementation branch:** `phase-0/task-0032-descriptive-interpretation`, based on TASK-0014B head `c2b1a95e66c8532b544b885d1553253948aff13d`

## 1. Intent

Add a deterministic, measure-specific interpretation panel to the existing **Quality Measures** page. Help a DON, Administrator, or QAPI reviewer understand the latest observed movement, the approved direction in which the source score is adverse, and why a comparison may be unavailable.

The layer interprets observed values only. It does not predict future outcomes, classify clinically meaningful deterioration, explain causation, rate care quality, or prescribe an operational response.

## 2. User outcome

For one selected source family, measure, resident type, and reporting grain, the page should answer:

1. **What changed?** Show the latest comparable source-reported result, the immediately preceding comparable result, the exact reporting periods, and the numeric difference in the configured difference unit.
2. **How did the source score move?** State whether the source score moved in the measure's owner-approved adverse direction, moved opposite that direction, or had no numeric change. Show the direction rationale from the canonical policy.
3. **What limits this reading?** State why comparison is withheld, and explain that an observed difference is descriptive—not a meaningful-deterioration threshold, clinical conclusion, causal explanation, quality rating, or forecast.

## 3. Approaches considered

### A. Small pure interpretation module plus existing page — selected

Add `src/snf_quality_intelligence/measure_interpretation.py` with a pure function that consumes already-loaded canonical observations and the exact measure policy. Reuse the existing `load_measure_explorer()`, `load_measure_deterioration_policy()`, `orient_deterioration_change()`, and the risk-adjustment segmentation logic in `measure_coverage_audit.py`. The Quality Measures page renders the returned interpretation for its current filter selection.

**Why selected:** It keeps analytical rules testable outside Streamlit, does not duplicate SQL or policy, and adds no runtime dependency or data layer.

### B. Put comparison and direction logic directly in the Streamlit page — rejected

This would couple calculation rules to presentation, make edge-case testing harder, and encourage duplicated policy and time-boundary logic.

### C. Add a model, LLM, or external analytics service — rejected

The current task needs only deterministic arithmetic on two source observations. A model or LLM is unnecessary, would add unsupported inference, and is outside the approved local-first scope.

## 4. Comparison contract

### Supported comparisons

- **MDS quarterly:** Compare only the latest observed quarter with the immediately preceding calendar quarter. Both points must be resolved, present, numeric, unfootnoted, and in the same measure-definition segment and risk-adjustment era. They must not cross a known specification or recalibration boundary. A missing quarter, invalid latest observation, or boundary prevents the comparison; do not skip backward to an older valid pair.
- **MDS annual:** Compare only the latest annual reporting period with the immediately preceding available period when the date ranges are consecutive and non-overlapping, the specification segment matches, and both values pass the same resolved/present/numeric/unfootnoted requirements. Do not expand annual periods into quarters.
- **MDS four-quarter windows:** Context only. Do not calculate sequential differences or imply independence; rolling windows overlap.
- **Medicare claims reporting periods:** Context only. Preserve exact source date ranges and overlap annotations. Do not quarterize or calculate period deltas.

### Valid numeric pair

Both observations must have:
- `resolution_status = "resolved"`;
- `value_state = "present"`;
- a finite decimal source score;
- no source footnote;
- no `specification_boundary_status = "crosses_boundary"`;
- both have a non-empty canonical `specification_segment`, and the values match.

For quarterly comparisons, both `period_start` and `period_end` values must parse as dates and each period must have `period_start <= period_end`, even when that measure has no scheduled risk-adjustment update. Both observations must also resolve to the same risk-adjustment segment using the existing `RISK_ADJUSTMENT_UPDATES` schedule and segmentation semantics. Never rely only on the precomputed `score_change_from_prior_quarter`; it does not fully express the additional interpretation gates.

The latest observed period is authoritative for the panel. If it is missing, conflicting, footnoted, malformed, or non-comparable, show the reason and withhold the comparison. Do not present a stale comparison from earlier periods as though it represented the latest state.

### Directional interpretation

- Require an exact policy match on `source_family`, `measure_code`, and `resident_type`.
- Require `direction_status = "approved"` and a valid `higher_is_worse` or `lower_is_worse` direction before describing movement as adverse or opposite to adverse.
- Reuse `orient_deterioration_change()` for decimal direction orientation.
- Calculate and display the raw source-score difference without rounding away source precision. Label it with the unit in `meaningful_change_threshold.unit` (the configured difference unit), even while threshold approval remains unresolved.
- A positive oriented movement is described only as **"Source score moved in the owner-approved adverse direction."** A negative oriented movement is described only as **"Source score moved opposite the owner-approved adverse direction."** A zero movement is described as **"No numeric change."**
- Use the policy's `direction_basis` as the explanation of why the source-score direction is classified this way. Do not transform it into a causal claim or clinical interpretation.
- If policy disposition is `suppressed`, retain the source observations in the existing chart/table but withhold the interpretation.

## 5. User experience

Place a compact **Descriptive interpretation** section on the existing Quality Measures page, synchronized to the selected source family, measure, resident type, and grain.

For a valid comparison, show:
- previous reporting period and source score;
- latest reporting period and source score;
- raw numeric change and configured difference unit;
- source-score movement relative to the owner-approved adverse direction;
- policy direction rationale;
- a persistent limitation statement that thresholds are unresolved and the reading is descriptive only.

For a withheld comparison, show the latest available observation state and a plain-language reason, such as a missing adjacent quarter, source footnote, conflicting/blank value, specification or risk-adjustment boundary, overlapping reporting windows, or suppressed lifecycle/series status.

Use neutral presentation. Do not add traffic-light statuses, red/amber/green badges, severity tiers, priority ranks, alerts, or risk scores. The chart and source table remain visible and authoritative for the source-reported record.

## 6. Technical boundaries

- Add only one focused pure-logic module: `src/snf_quality_intelligence/measure_interpretation.py`.
- Modify `pages/2_Quality_Measures.py` only to load the canonical policy, call the pure function, and render its result.
- Reuse existing canonical observations from `load_measure_explorer()`; do not add SQL, database tables, migrations, caches, ETL, or a second loader.
- Reuse `load_measure_deterioration_policy()` and `orient_deterioration_change()`; do not create a second policy format or direction map.
- Promote the existing risk-adjustment segmentation helper to a reusable public function only if required to share the audit's exact logic; do not duplicate effective dates or segmentation rules.
- Use `Decimal` for source-score arithmetic and reject booleans, invalid values, NaN, and infinity.
- Keep DuckDB read-only and use only the explicitly configured `SNF_QUALITY_DATABASE`.
- No new dependency, CMS acquisition/refresh, external transmission, external LLM, model fitting, forecasting, benchmark comparison, schema change, deployment, release, or merge to `main`.

## 7. Explicit non-goals

- No approved meaningful-change threshold or minimum-history requirement is created or inferred.
- No "meaningful deterioration", "stable performance", "clinical improvement", "high risk", or "low risk" labels.
- No statistical significance, confidence intervals, causal attribution, intervention recommendation, or compliance determination.
- No forecast, probability, model explanation, or task-gate change.
- No aggregate facility score or cross-measure ranking.

## 8. Acceptance criteria

1. The selected measure and resident type map to exactly one canonical policy record; missing or mismatched policy fails closed.
2. Only an approved source-score direction can produce an adverse/opposite-adverse movement statement.
3. MDS quarter comparisons use the latest period and its immediately preceding calendar quarter; they do not skip missing or invalid periods.
4. Quarterly comparisons cannot cross specification or risk-adjustment segments.
5. Annual comparisons require consecutive, non-overlapping source date ranges and one specification segment.
6. Four-quarter windows and claims reporting periods remain context-only; no sequential delta is generated.
7. Unresolved, blank, conflicting, duplicate-ambiguous, footnoted, non-finite, and boundary-crossing observations withhold comparison with a plain-language reason.
15. Quarterly and annual comparisons withhold when either observation lacks a non-empty canonical specification segment; quarterly comparisons also withhold unparseable or reversed period date ranges, regardless of risk-adjustment schedule.
8. Suppressed measures retain chart/table values but do not receive an interpretation.
9. The difference is displayed in the configured unit and preserves decimal precision; no numeric threshold is applied.
10. Unit tests cover directional orientation, equality, adjacency, missing/invalid observations, footnotes, definition/recalibration boundaries, annual periods, claims/rolling context, suppression, and malformed values.
11. Streamlit AppTests verify the interpretation panel is synchronized to the active filters and always states the descriptive-only limitations.
12. Full pytest, Ruff, `uv lock --check`, and `git diff --check` pass.
13. Codespaces visual review confirms the panel and chart/table render correctly; the accepted TASK-0014 DuckDB SHA-256 is identical before and after launch.
14. Representative DON/QAPI review confirms the user can explain the displayed change, its direction basis, and what it does not establish.

## 9. Owner and task boundaries

This design was approved by the repository owner on 2026-12-13. The owner separately authorized Native implementation on 2026-12-13. Product code is committed on the dedicated TASK-0032 branch; GitHub Actions [run 49201900447](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49201900447) passed 367 tests and Ruff. This status is technical verification, not owner-facing acceptance.

PR #22 (TASK-0014B) remains open/draft/unmerged. Its fresh visual review and representative DON/QAPI comprehension check remain open and separate; this task does not mark TASK-0014B end-user acceptance complete. Draft PR #23 carries TASK-0032 against the TASK-0014B branch; do not merge until the integration dependency and owner-facing usability gates are resolved. TASK-0032's implementation branch retains that dependency transparently.

TASK-0021 remains unauthorized and gated. The 21 source-score directions are approved, but numeric meaningful-change thresholds and minimum independent-history requirements remain unresolved, chronological validation has not started, and no measure is forecast-eligible. TASK-0032 does not change those states.
