# TASK-0028 — Validated Synthesis Payload (Implementation Evidence)

**Status:** Implementation and adversarial CI verification complete; repository-level owner validation gates remain open.  
**Branch:** `phase-0/task-0028-synthesis-payload`  
**Latest recorded implementation CI commit:** `8ffd0eecac8835930e54b3aaaa33e6c82d144897`  
**Documentation update:** `416bb3ef1452918139ddda238a50531b1443d616`

## Implemented contract

- A pure Python builder projects verified, non-suppressed measure information into a JSON-compatible versioned payload.
- Reconciles Explorer observation counts and distributions against the read-only coverage audit; mismatch fails closed.
- Uses the existing TASK-0032 descriptive interpretation helper for quarterly/annual comparison semantics. Rolling MDS and claims grains remain context-only.
- Includes source-run identity, facility CCN, database SHA-256, source lineage/vintage/hash/row references, period and specification comparability, value/resolution state, coverage/missingness and explicit limitations.
- Strictly validates policy keys/disposition, audit state/read-only mode, run IDs and source hashes, timezone-aware source timestamps, dates, archive hashes, source row-number lineage, exact finite Decimal values and precision-preserving canonical formatting.
- Excludes suppressed-measure records and metadata, absolute database paths, audit wall-clock timestamps, forecast disposition/threshold/history/validation fields, provider prompts, and internal audit-only fields.
- Deterministic output for identical inputs; standard-library implementation; no new dependency.

## Verification observed

GitHub Actions run **49209922475** completed successfully on commit `8ffd0eecac8835930e54b3aaaa33e6c82d144897`:
- Test step: passed (400 tests, as reflected in the job log summary).
- Ruff step: passed.

Adversarial tests were first run RED for malformed source row-number records and Decimal precision loss; implementation then corrected both. Additional tests cover audit/read-only state, database/source identity and hash mismatch, timezone and period validation, duplicate policy keys, unsupported dispositions, malformed/non-finite score values, deterministic JSON serialization and leakage exclusion.

## Boundaries and outstanding checks

- Local-only payload construction. No LLM/provider calls, external transmission, CMS acquisition/refresh, DB write/schema migration, automated distribution, operational action, forecast/model fitting, release, deployment, or merge to `main`.
- Accepted TASK-0014 database remains an immutable read-only input. This implementation's unit tests do not require it. Database hash verification in the prescribed Codespaces validation remains to be recorded.
- `uv lock --check`, `git diff --check`, focused/full tests from the current checkout, and final clean working-tree check remain outstanding as Codespaces-owner environment gates. CI evidence is not represented as a substitute for these local commands.
- Representative DON/QAPI comprehension exercise is explicitly deferred and unperformed per owner instruction. Do not claim TASK-0014B/TASK-0032 usability acceptance based on it.
- TASK-0028 should not be marked fully closed until the remaining repository/environment checks are evidenced. PRs remain unmerged; no main-branch promotion.
