# Dashboard MVP Data Verification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add one reproducible, read-only integration command for the exact accepted TASK-0014 DuckDB artifact.

**Architecture:** Reuse the five existing data-loader functions used by the four dashboard pages and verify their outputs against the target facility, accepted run/artifact identity, source-context boundaries, and the still-suppressed TASK-0020 contract. Hash the database before and after all reads. Run the command directly as a package module; no extra wrapper script.

**Tech Stack:** Python 3.12+ standard library, existing DuckDB/Streamlit application modules, pytest, Ruff. No dependency changes.

**Spec:** `docs/superpowers/specs/2026-12-12-dashboard-mvp-data-verification-design.md`

## Global Constraints

- Use only public facility-level CMS data for CCN `525554`.
- Use the exact accepted TASK-0014 artifact SHA-256 and run ID.
- Reuse existing loaders; do not duplicate SQL or bypass their `read_only=True` behavior.
- Do not download CMS sources, change database files, or change schemas.
- All 21 TASK-0020 measures remain forecast-suppressed; every numeric threshold remains null.
- No PHI, forecast, model, risk score, causal/compliance claim, or operational recommendation.
- Do not change dashboard UI or add dependencies.
- No merge or deployment; retain a draft PR.

## Review Focus

- Missing database path: fail with an actionable error and non-zero exit status.
- Wrong or changed accepted artifact: fail closed; never allow an override of the pinned hash.
- Inconsistent run ID, CCN, source totals, or benchmark lineage: fail with the mismatched contract identified.
- Any TASK-0020 measure forecast enabled or threshold set: fail closed.
- Any database hash change during loader execution: fail, even if a loader raises another error.

---

### Task 1: Failing integration tests

**Files:**
- Create: `tests/unit/test_dashboard_mvp_verification.py`
- Create: `src/snf_quality_intelligence/dashboard_mvp_verification.py`

**Interface:**
- `verify_dashboard_mvp(database_path: str | Path) -> dict[str, Any]`

- [x] Write tests for a valid read-only run, wrong artifact hash, incorrect provider/run identity, any forecast enabled, a non-null threshold, and database mutation during a loader call.
- [x] Add CLI coverage for invoking the package module without a configured database path.
- [x] Run the focused/full CI test workflow and confirm RED for the missing verifier function and then for the missing module `__main__` behavior.

### Task 2: Minimal verifier and CLI

**Files:**
- Modify: `src/snf_quality_intelligence/dashboard_mvp_verification.py`

- [x] Implement SHA-256 streaming using the standard library.
- [x] Verify the accepted TASK-0014 file hash and run ID.
- [x] Call the Executive Overview, measure explorer, Quality Measures benchmark-context, survey/deficiency, and staffing/benchmark loaders.
- [x] Validate CCN, canonical observation count, source family record totals, benchmark mapping dispositions, P1 lineage, 20 survey fields, 24 staffing mappings, six footnotes, and all 21 suppressed eligibility definitions.
- [x] Re-hash in a `finally` block and fail on any mutation.
- [x] Add JSON stdout/stderr CLI behavior with `--database` and `SNF_QUALITY_DATABASE`.
- [x] Expose the CLI through `python -m snf_quality_intelligence.dashboard_mvp_verification`; no extra `scripts/` package or wrapper.

### Task 3: Verification and evidence

**Files:**
- Modify: this plan.
- Create: `docs/superpowers/evidence/2026-12-12-dashboard-mvp-data-verification.md`.

- [x] Run full pytest and Ruff in GitHub Actions on the exact final implementation head.
- [x] Verify the exact pushed head and full CI job result before recording success.
- [ ] Run the command against the accepted external TASK-0014 artifact in the owner’s Codespaces/local workspace and confirm the live database hash remains unchanged.
- [ ] Complete live Streamlit browser, keyboard, and responsive viewport checks (320px, 768px, 1024px, 1440px).
- [x] Record that synthetic CI and AppTests do not substitute for the owner’s live artifact/browser checks.
- [x] Keep the draft PR unmerged and do not deploy.

---

## Verification record — 2026-12-12

- Implementation branch: `phase-0/dashboard-mvp-data-verification`.
- Final implementation head at CI verification: `1277f8c607bdcf62cf13de52c2ddd7c0371ac709`.
- GitHub Actions run [49039359511](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49039043044) passed on that exact head:
  - Python 3.12.16; `uv sync --dev`: passed.
  - `uv run pytest`: **316 passed**.
  - `uv run ruff check .`: **All checks passed**.
- No dependency, `pyproject.toml`, or `uv.lock` change.
- TDD RED evidence: GitHub Actions run [49036712028](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49036712028) showed the new verifier contract tests failing because the verifier function was absent; run [49037488048](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49037488048) showed the package-module CLI test failing because module execution returned 0 without the CLI guard. Review then added five fail-closed cases for missing or weakened TASK-0020 flags; run [49038062831](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49038062831) confirmed the verifier incorrectly accepted them before the guard was tightened. The final implementation passed all 316 tests, including benchmark run identity/crosswalk hash, processing-date, observed-row-disposition, malformed eligibility-config, and resolved-observation checks. The separate Quality Measures benchmark-context loader is included and validated for its P0 lineage, P1 dataset identity, 21 comparison rows, and 20/1/0 dispositions. TDD RED for those two benchmark-context safeguards is recorded in run [49038330166](https://github.com/ZeroMorphine/snf-quality-intelligence/actions/runs/49038330166).
- The CLI is invoked from the repository root with `PYTHONPATH="$PWD/src"`, for example:

```bash
export PYTHONPATH="$PWD/src"
SNF_QUALITY_DATABASE=../snf-quality-intelligence-data/duckdb/task-0014-trends/20261212T184652.440074Z/snf_quality_trends.duckdb \\
  uv run python -m snf_quality_intelligence.dashboard_mvp_verification
```

- Expected accepted artifact SHA-256 is pinned in the verifier: `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`; expected TASK-0014 run ID: `20261212T184652.440074Z`. The verifier also pins TASK-0013 benchmark run ID `20261212T070250.021077Z`, processing date `2026-11-01`, source database SHA-256 `bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3`, and crosswalk SHA-256 `30117335aa1c615480fe04c8958e84c88c8cc6e77f1c4583843f05bfec165eb8`.
- The verifier calls all five existing read-only loaders, including the separate Quality Measures benchmark-context path, and checks the target CCN, P0/P1 identity and lineage, 17 MDS and 4 claims source rows, 243 publication versions, 151 canonical observations (all resolved), benchmark dispositions (20 context-only / 1 suppressed / 0 comparable), 20 survey summary fields, 16 context-only and 8 facility-only staffing mappings, six staffing footnotes, and 21 suppressed TASK-0020 measure definitions with null thresholds, explicit owner-approval requirements, and the no-automatic-deterioration-label policy.
- It hashes the selected DuckDB before and after loader execution and raises if the file changes. CI tests use a temporary file and stubs to verify orchestration and mutation detection; they do not read the accepted external database.
- **Not verified here:** the accepted external DuckDB artifact is not mounted in this environment. The live command, live before/after database hash, live Streamlit rendering, keyboard checks, and responsive viewport checks remain owner-side acceptance steps.
- No live CMS acquisition, external database change, new dependency, merge, or deployment occurred.
- Owner acceptance remains separate from technical CI completion.

