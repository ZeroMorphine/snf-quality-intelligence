# Dashboard MVP Read-Only Data Verification

**Date:** 2026-12-12  
**Status:** Implementation design for the dashboard MVP validation gap  
**Target:** Bethel Home — Miravida Living, CCN `525554`

## Intent

Provide one reproducible command that verifies the exact accepted TASK-0014 DuckDB artifact through the four distinct data-loader functions used by the Streamlit entry point and four dashboard pages (Executive Overview and Facility Profile share one loader). The current unit tests cover each loader with synthetic DuckDB fixtures and each page with fixture-backed Streamlit AppTests; this command adds a single integration check against the pinned external artifact.

## Goals

- Require the explicitly supplied `SNF_QUALITY_DATABASE` path (or an explicit CLI path).
- Verify the file SHA-256 against the accepted TASK-0014 artifact before reading.
- Exercise the Executive Overview/Facility Profile loader, Quality Measures loader, Survey & Deficiencies loader, and Staffing & Benchmarks loader.
- Check target CCN, TASK-0014 run identity/integrity and resolved observation counts, TASK-0013 benchmark run/source/crosswalk hashes, observed row counts, P1/P0 context boundaries, and fail-closed TASK-0020 suppression invariants.
- Re-hash the file after all reads and fail if it changed.
- Emit a concise JSON report to stdout and a non-zero exit code on failure.
- Add no dependency and no database writes.

## Non-goals

- No Streamlit server, browser, screenshot, keyboard, or viewport automation. Those remain separate live UI acceptance checks.
- No CMS requests, source refresh, archive acquisition, database mutation, forecast, model, alert, ranking, or decision recommendation.
- No local artifact copying or report-file creation.

## Approaches considered

1. **One read-only integration command (selected).** Calls the five existing data-loader functions, including the separate Quality Measures benchmark-context loader, validates the pinned artifact and shared invariants, and checks hash immutability. It reuses existing application code and dependencies.
2. **Another synthetic DuckDB test suite.** Useful for logic isolation, but it would repeat the tests already present and still would not validate the accepted external artifact.
3. **Browser automation.** Could exercise rendered pages, but it requires a browser runtime and UI-specific dependencies; it is not necessary to close the current data-loader integration gap and is not available through the repository connector.

## Design

Implement `verify_dashboard_mvp(database_path: str | Path) -> dict[str, Any]` in `src/snf_quality_intelligence/dashboard_mvp_verification.py`. Add a module entry point so the command runs as `python -m snf_quality_intelligence.dashboard_mvp_verification`; its CLI accepts `--database` or reads `SNF_QUALITY_DATABASE`. The command checks the fixed accepted TASK-0014 SHA-256 and run ID, invokes the existing read-only loader functions, validates the 21 TASK-0020 measure definitions remain suppressed with null thresholds, and verifies the file hash is unchanged.

The JSON result reports only counts and source/run identifiers, not the filesystem path or source values. Errors are written to stderr as JSON. The accepted TASK-0014 database, accepted TASK-0013 source database hash, and expected source record totals are constants in the verification module so a different artifact cannot silently pass. Updating those constants requires a separately owner-accepted data artifact and matching evidence.

The test suite uses a temporary file and stubbed loader return values to prove orchestration, artifact pinning, eligibility suppression, and post-read immutability; existing loader tests continue to exercise their SQL contracts against synthetic DuckDB files.

## Constraints and acceptance

- All source/database reads remain through existing `read_only=True` loader implementations.
- Only public facility-level CMS data for CCN `525554` is in scope.
- No PHI, credentials, private facility data, or operational records.
- No forecast or meaningful-change threshold may be enabled. TASK-0013 run ID, processing date, source database hash, and source crosswalk hash are validated from Staffing & Benchmarks run metadata; Executive Overview supplies the persisted benchmark disposition counts.
- Full pytest and Ruff CI must pass.
- The command must be run by the owner in the workspace that contains the accepted external DuckDB artifact. CI and synthetic fixtures do not replace that live-artifact run.
- This command is not evidence of a successful browser, keyboard, or responsive-layout review.
