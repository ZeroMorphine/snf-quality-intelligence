# Leadership briefing continuation verification

New implementation on `phase-0/codex-task-0029-0031-continuation`, from clean `work` at `a45b34dec00626997fa68e30af71916f9cf89f14`. GitHub briefing PR search returned no matches. Local history ends with the single-backslash fix. The saved renderer handoff and plan, December text excerpts and owner checkpoint supplied context. The linked conversations were not available in full. No exact working-tree export or accepted database was located. No old Codespace changes or integration of divergent branch code.

## Reconciliation

All six former tracked paths overlap (README, CLI, drafting module, plan, todo and drafting tests). The provenance module also overlaps. Six formerly untracked renderer and audit specs, plans and evidence records are represented by three new combined continuation documents. Preserve both sets. Compare each tree to the pinned SHA including untracked paths, then compare changes to CLI options, wording, hash fields, status handling and file naming before any integration. December's 516-test result belongs only to that other tree.

## Revision two

The December 19 checkpoint clarification supersedes the earlier saved renderer plan. This revision removes direction rollups and raw comparison status codes. Direction and change remain scoped to individual measures. The renderer and provider enforce the same closed vocabulary. An unrecognized comparison field, including a benchmark delta, fails closed. The validated TASK-0028 builder remains the source of policy filtering and source facts.

The default for briefing.md is briefing.audit.json. Use --audit-output PATH for another destination, including with stdout. The sidecar records facility, snapshot, verified before/after file hashes, separate payload and draft schema versions and digests, schema hash, requested provider/model, prompt or template version, evaluation, artifact bytes and initial review state. Local model is null. Source time is the payload processing time. No generation timestamp or resolved remote model is inferred.

The parent independently verified the first patch (SHA-256 4ff6ae5c38a1c220155066e2b20a55deaae1b39a1285aa1ad76d2f5c627353c7) on Python 3.12.16 with locked sync, 103 focused and 470 full pytest cases passing, Ruff, lock and diff checks passing.

For revision two, the parent independently replayed patch SHA-256 `59187b3fb1e810b7a46809349caa7704cb3f83a29dc09afea00993fb7d1155a6` from ZIP SHA-256 `8f1e3a210613c25d750a1c7e346f973f9cd59f61f4b316fa46203e69d3fa4bd6` on a fresh pinned checkout. All ten hashes matched. Python 3.12.16 locked sync succeeded. Focused pytest passed 119 in 0.48 seconds and full pytest passed 486 in 13.34 seconds. Ruff, lock, diff and protected-file checks passed.

## Revision three

Independent review reproduced a digest-consistent suppressed 409 measure reaching the revision-two renderer. Validating the digest alone cannot establish policy eligibility. The renderer and pre-client projection now check the full identity against the existing validated policy loader. Only descriptive keys with the canonical label or a neutral matching “Measure CODE” label pass. The ordering fixture now uses policy-listed 404 instead of unknown 402. Projection runs the existing publication validator with complete local references before creating a provider client, including finite score and change checks. No protected module changed.

Ten new direct cases failed before the fix. After the fix all passed, including a loop checking every suppressed policy key with a mock client that must never be constructed. A positive canonical-label check also passed. The independent reviewer then verified revision three in a fresh clone of the pinned baseline. ZIP SHA-256 `2dfb6a446b093c71e61f1a90069d037691f6783c577d78c4de7bb8741ca4d5e0`, patch SHA-256 `ce1f10e3fae5ba5d082654e6d6bd2c654319c914e7c312116b5254f9c0a64a70` and all ten file hashes matched.

With locked dependencies on Python 3.12.16, independent pytest passed 130 focused tests in 0.44s and 497 full-suite tests in 13.42s. Ruff, `uv lock --check`, `git diff --check` and protected-file invariance passed. The original 409 reproduction raised `BriefingDraftError: Measure identity or label is not allowed by policy`. A patch scan found no likely credential patterns. Verification used no live API, CMS acquisition or accepted database.

## Final documentation handoff

Only README.md, tasks/plan.md, tasks/todo.md and this evidence record changed after independent verification. The final patch includes the entire continuation against the pinned baseline. Its Python and test files match revision three byte for byte. The independent suite results above belong to revision three. The local harness results below are separate.

Proposed local commit subject is `feat: draft policy-checked leadership briefings locally with audit sidecars`. Scope is the ten paths in the handoff manifest. Exclude generated samples, databases and packaging tools. Commit authorization is pending. No push, merge, release or distribution is authorized.

Arrange authorized local read-only access to the accepted derivative outside Git. No external transfer is assumed. When the old working tree becomes available, preserve it and compare both trees against the pinned baseline before integration. Complete the separate real-data, print and human review steps below.

## Code-only checks

Python 3.12.14, uv 0.13.9. Lock check passed. The download proxy refused locked wheel downloads including watchdog and Jinja2 on retry. The environment lacked pytest, Ruff and DuckDB. Focused and full pytest and Ruff could not start. No dependency substitutions were made in the project.

The portable handoff includes a limited standard-library harness. It directly calls test functions with unittest assertions, temporary paths, environment patches, parameter expansion and an inert DuckDB import substitute. It does not exercise pytest collection, fixtures outside the harness, database reads, Streamlit or the full suite. On a Git archive of the baseline, direct synthesis/publication/drafting checks passed 34/33/23. On revision three they passed 34/33/63 (130 direct cases). Initial failures included absent local drafting, missing snapshot pin and summary, unsupported prose and a context-only delta. The CLI main function was exercised with plain stdout, stdout plus explicit audit, saved Markdown plus default audit and saved Markdown plus explicit audit using synthetic inputs and mocked data loading. A separate synthetic check exercised the actual synthesis builder through rendering. No external call or refresh.

Reproduce from the repository root with the harness path set to the extracted file.

```sh
for suite in synthesis_payload briefing_publication briefing_drafting; do
  PYTHONPATH=src python3.12 "$HARNESS" "$suite" || exit 1
done
uv lock --check
uv sync --locked --dev --python 3.12
uv run --locked pytest tests/unit/test_{synthesis_payload,briefing_publication,briefing_drafting}.py
uv run --locked pytest
uv run --locked ruff check .
git diff --check
```

Protected files unchanged against HEAD include synthesis_payload.py, briefing_publication.py and config/measure_deterioration_policy.json. Forecasting remains closed with 17 descriptive-only and four suppressed measures. No TASK-0021 work.

## Real-data and review procedure, pending

1. Confirm run `20261212T184652.440074Z` and database SHA-256 `903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead`. Use the README local CLI. Repeat the database hash check afterward. Match the sidecar snapshot, artifact SHA-256 and byte count using sha256sum and wc -c. Compare stdout bytes with the saved Markdown using cmp. Reject incomplete pairs.
2. Trace a quarterly and rolling observation to vintage, file, row, archive hash, exact score, unit and period. Confirm all included observations and limitations, no suppressed measures, no deltas for withheld or context-only records and pending review.
3. Ask a representative DON and QAPI reader independently to explain what changed, what cannot be inferred, why overlapping windows matter, how to locate the source and who may approve distribution. Record misunderstandings and corrections. Automated checks cannot establish comprehension.
4. Print preview the complete accepted-data draft on Letter and A4 at 100% with standard margins. Record viewer, paper, margins, page count and where the evidence begins. Check the warning, headings, wrapped hashes, rows and limitation scope for clipping or orphaning. Aim for a first-page summary. Preserve every citation even if the summary spills. Record issues and repeat after fixes.

No real-data, visual, print, owner acceptance or distribution result is claimed. All outputs remain **DRAFT — NOT APPROVED FOR DISTRIBUTION**.
