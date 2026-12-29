# Changelog

## Unreleased — offline evaluation

Added matched synthetic controls, deliberate faulty outputs and a validated local
scorecard to catch unsafe claims and missed answers. Two pairs passed and four
injections were blocked in the [direct run](docs/superpowers/plans/paired-briefing-evals.md).
Added a context-only rolling-window probe and read-only Streamlit viewer.
Independent locked combined replay on parent `ef33034` passed 23 focused
tests (including seven Streamlit AppTests) and 540 full tests; Ruff, lock and diff
checks passed. The nine-case synthetic scorecard records five expected artifacts
and four blocked injections, with no detected escapes or unjustified refusals.
Actual live model performance, token usage and cost remain unmeasured.

## Published branch milestones

- **ef330343c7892ebb5e0f785ec1c2b2757cb6c24b** — One-page synthetic QAPI demo
  and structured mock judge on top of 426b395. Independent locked suite passed
  517 tests after an unchanged rerun following a Streamlit timeout. CLI integration
  and actual cross-family judging remain open. This proof lives on a separate branch.
- **426b3957c5f0444fc014836d7555a1a8ab32aeee** — Deterministic local briefing
  with suppression checks and audit sidecars. Independent locked suite passed 497 tests.

Neither milestone establishes accepted-database verification of the new artifacts,
clinical comprehension, forecast eligibility or approval for distribution.
