# Dashboard MVP Data Verification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (\`- [ ]\`) syntax for tracking.

**Goal:** Add one reproducible, read-only integration command for the exact accepted TASK-0014 DuckDB artifact.

**Architecture:** Reuse the four existing dashboard data loaders and verify their outputs against the target facility, accepted run/artifact identity, source-context boundaries, and the still-suppressed TASK-0020 contract. Hash the database before and after all reads.

**Tech Stack:** Python 3.12+ standard library, existing DuckDB/Streamlit application modules, pytest, Ruff. No dependency changes.

**Spec:** \`docs/superpowers/specs/2026-12-12-dashboard-mvp-data-verification-design.md\`

## Global Constraints

- Use only public facility-level CMS data for CCN \`525554\`.
- Use the exact accepted TASK-0014 artifact SHA-256 and run ID.
- Reuse existing loaders; do not duplicate SQL or bypass their \`read_only=True\` behavior.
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
- Create: \`tests/unit/test_dashboard_mvp_verification.py\`
- Create later: \`scripts/verify_dashboard_mvp.py\`

**Interface:**
- \`verify_dashboard_mvp(database_path: str | Path) -> dict[str, Any]\`

- [ ] Write tests for a valid read-only run, wrong artifact hash, incorrect provider/run identity, any forecast enabled, a non-null threshold, and database mutation during a loader call.
- [ ] Run the focused test module in GitHub Actions and confirm the expected RED failure because the verifier module/function does not yet exist.

### Task 2: Minimal verifier and CLI

**Files:**
- Create: \`scripts/verify_dashboard_mvp.py\`

- [ ] Implement SHA-256 streaming using the standard library.
- [ ] Verify the accepted TASK-0014 file hash and run ID.
- [ ] Call the existing Executive Overview, measure explorer, survey/deficiency, and staffing/benchmark loaders.
- [ ] Validate CCN, canonical observation count, source family record totals, benchmark mapping dispositions, P1 lineage, 20 survey fields, 24 staffing mappings, six footnotes, and all 21 suppressed eligibility definitions.
- [ ] Re-hash in a \`finally\` block and fail on any mutation.
- [ ] Add JSON stdout/stderr CLI behavior with \`--database\` and \`SNF_QUALITY_DATABASE\`.

### Task 3: Verification and evidence

**Files:**
- Modify: this plan.
- Create: \`docs/superpowers/evidence/2026-12-12-dashboard-mvp-data-verification.md\`.

- [ ] Run focused tests, full pytest, Ruff, and \`git diff --check\` in CI.
- [ ] Verify the exact pushed head and full CI job result before recording success.
- [ ] Record the live external-artifact command as **not run by this implementation** unless the accepted database is actually accessible. The owner must run the command in Codespaces/local workspace containing the file.
- [ ] Keep browser, keyboard, viewport, and visual checks open; this is a data-loader integration check only.
- [ ] Keep the draft PR unmerged and do not deploy.

