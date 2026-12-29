# SNF Quality Intelligence | Offline system card and demo

**DRAFT — NOT APPROVED FOR DISTRIBUTION**

Nursing directors and quality improvement teams can review dated, public facility-level CMS observations and trace a draft to its sources. This prototype cannot diagnose residents, establish compliance, rank facilities, prescribe actions or authorize distribution. No resident or employer-private data belongs in this workflow.

## Historical acceptance and branch boundaries

The two records below are exact copies of published Markdown. The hashes cover the documents only. No underlying database, CMS response or historical verification was recreated.

| December 12, 2026 owner acceptance | Public record and SHA-256 |
|---|---|
| [TASK-0011 analytical store](../plans/2026-12-11-task-0011-duckdb-analytical-store.md) accepted on its dedicated branch. Four builds matched logically. CI passed 99 tests and Ruff. Separate timestamped before/after Silver inventory and standalone live diff results were not retained. [PR #15](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/15) remains unmerged. | [29db944](https://github.com/ZeroMorphine/snf-quality-intelligence/blob/29db944b920312b0657e82c92ef355b2bd955f20/docs/superpowers/plans/2026-12-11-task-0011-duckdb-analytical-store.md) · `f76624d1a9891252d75672fab82aa13a9c4e928f44688a4692d0111c4f537378` |
| [TASK-0012 facility profile](2026-12-12-task-0012-facility-profile-verification.md) matched all 12 mapped fields for CCN 525554 on the verification date. Evidence integrated as documentation only. Revalidate identity before new acquisition or analysis. | [61f8aa3](https://github.com/ZeroMorphine/snf-quality-intelligence/blob/61f8aa354adaaaa310ccfaccd6cf3cac8917be81/docs/superpowers/evidence/2026-12-12-task-0012-facility-profile-verification.md) · `272a1e57a40a5920c2c9a6083e5f270475356084e559cc93e499392de679738e` |

Independent detached clones passed Ruff, lock and working-tree diff checks with clean status. TASK-0030 `9527d32776817053fa481be1a91058e3c8a2fd1f` passed 432 tests. TASK-0032 `fb7b5b4ae8ee87220957f53cfdcbe08eba5f5fe0` passed 367. A historical documentation whitespace finding on TASK-0032 is separate from its clean working tree. Original Codespaces checks and representative review remain open. Resolve [PR #22](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/22) readiness and usability before dependent [PR #23](https://github.com/ZeroMorphine/snf-quality-intelligence/pull/23). Neither is merged.

## TASK-0025 · Reproduce the offline component

Reference source [dc85b7f](https://github.com/ZeroMorphine/snf-quality-intelligence/commit/dc85b7fe32ba2d1f34f50186f40fe256fb077adf), tree `ba1fb49437dbce0e340f759a4f148ea639548a3b`. [Dashboard CI](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/52427400989) and predecessor QAPI and paired evaluation CI passed. Independent locked verification passed Ruff, lock, diff, 40 focused UI tests and 542 full tests after an initial valid-card timeout and unchanged rerun. All seven local HTTP routes returned 200 without the accepted database. These checks establish neither browser layout nor deployed availability.

Use Bash from the repository root in a clean reference checkout. Provision Python 3.12 and the locked development packages or their complete cache first. Stop on missing dependencies. No CMS access, model keys or database are required. For a later candidate, record its own SHA, tree and results separately.

```bash
set -eu
test "$(git rev-parse HEAD)" = dc85b7fe32ba2d1f34f50186f40fe256fb077adf
test -z "$(git status --porcelain)"
unset SNF_QUALITY_DATABASE SNF_BRIEFING_SCORECARD
export UV_OFFLINE=1 PYTHONPATH="$PWD/src"
uv --version
uv lock --check
uv sync --locked --dev --python 3.12
uv run --locked python --version
uv run --locked ruff check .
uv run --locked python -m pytest -q tests/unit/*app.py tests/unit/test_dashboard_presentation.py
uv run --locked python -m pytest -q
out=$(mktemp -d)
uv run --locked python -m evals.redteam_and_counterfactuals > "$out/card.json"
uv run --locked python -c 'import sys
from snf_quality_intelligence.eval_scorecard import current_card
card, _ = current_card(sys.stdin.read())
print(card["summary"])
sys.exit(0 if card["checks_passed"] else 1)' < "$out/card.json"
git diff --check
test -z "$(git status --porcelain)"
```

Compare outcomes against the [published synthetic card](2026-12-29-synthetic-paired-eval-scorecard.json). Timings and the resulting digest can vary. Keep run logs and generated files outside Git.

## TASK-0026 · Method and limitations

1. **Lineage.** Preserve archive hashes, source files, row references, publication vintages, specification segments and processing dates through Silver and DuckDB. Repeated publication does not add independent history. Keep native reporting grain, period, unit, missingness and comparability with each observation.
2. **Grounding.** TASK-0028 selects verified non-suppressed evidence. TASK-0029 defaults to local drafting. The optional provider projection limits context to approved facts and bound references. Raw tables stay local. A strict JSON Schema constrains structure, closed wording limits prose and deterministic rendering supplies numbers. The local sidecar binds facility, run, database before/after, upstream hashes, payload and draft identities, provider, evaluation, artifact hash, bytes and pending human decision.
3. **Review.** Tier A blocks unsupported numbers, suppressed identities, invalid comparisons, causal or compliance claims and broken references before Tier B. The [offline review](../plans/qapi-offline-review.md) tests a versioned mock judge with evidence-linked grounding, limitations, clarity and clinical neutrality including completeness. All criteria must pass. Failure or indeterminacy cannot clear review. A mock cannot grant approval. No live cross-family judge or fitted model was evaluated.
4. **Regression evidence.** The [paired suite](../plans/paired-briefing-evals.md) scored 9/9 synthetic cases. Adjacent quarters for 434 and 452 yielded 2/2 answers and 0/2 false refusals. Removing one endpoint yielded 2/2 withholds. The overlapping 434 windows stayed context only (1/1). Unsafe control attempts were 0/4. All 4/4 deliberate injections were blocked (410, state comparison, forecast, combined causal/compliance). Detected escapes were 0/5 emitted outputs. The two positive checks share a report. Keep failed and missing cases in scheduled totals. These bounded probes cannot estimate general safety. Local p50/p95 include draft generation through scoring. Live latency, tokens and cost are unknown.

### TASK-0024 · Separate policy review

The [canonical policy](../../../config/measure_deterioration_policy.json) keeps 17 measures descriptive only and four suppressed. **Zero forecast-eligible.** Direction approval supplies no meaningful threshold, independent history minimum or chronological validation. TASK-0021 stays gated.

For review only, 409 and 472 are scheduled for NHQI removal January 1, 2027. Measure 410 changes from N013.02 to hybrid N048.01 then. The [CMS December 28 clarification](https://www.cms.gov/medicare/quality/nursing-home-improvement/announcements) says Five-Star initially retains legacy Falls with Major Injury specifications. Never count those values as hybrid history. Measure 481 changed from N031.04 to N047.01 in the January 2026 public series. Do not bridge either break or infer a policy change.

## TASK-0027 · Internal portfolio walkthrough

Continue in the same shell after the card passes.

```bash
SNF_BRIEFING_SCORECARD="$out/card.json" uv run --locked streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

1. Identify the synthetic scope and show the missing-database state. Open **Briefing Evaluation**. If unavailable, use the published card above.
2. Trace one answered pair and its missing-endpoint control. Contrast the overlapping windows. Explain why blocking an injected draft differs from finding a claim in a rendered output.
3. Show the separate QAPI review design. Ask a reader to explain the period, unit, limitation and who approves distribution. Keep the full evidence appendix. A demo does not establish comprehension.

## Remaining acceptance gates

After credits renew, preserve the original working tree and all untracked files. Compare it and the published continuation against `a45b34dec00626997fa68e30af71916f9cf89f14`, then account for subsequent published changes. Keep the stranded 516-test checkpoint separate. Review conflicts before any integration.

The last-known external TASK-0014 path and expected SHA-256 are below. Current availability is unverified.

```text
/workspaces/snf-quality-intelligence-data/duckdb/task-0014-trends/20261212T184652.440074Z/snf_quality_trends.duckdb
903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead
```

Require the exact run and hash before read-only access and the same hash afterward. Stop if missing or mismatched. Never substitute fixtures. Reproduce the selected integration candidate, trace real observations to source rows, verify saved and stdout bytes against the sidecar, and review Letter/A4 pagination plus desktop and phone layout. Record independent DON and QAPI comprehension against the exact artifact and resolve defects. Obtain explicit owner decisions for integration, tagging, release and distribution. Live transmission and paid evaluation require separate authorization.
