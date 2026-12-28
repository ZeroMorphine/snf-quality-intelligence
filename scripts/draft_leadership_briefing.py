from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import BinaryIO

from snf_quality_intelligence.briefing_drafting import (
    DEFAULT_MODEL,
    draft_briefing,
    local_draft,
    render_briefing_markdown,
)
from snf_quality_intelligence.briefing_provenance import (
    validate_source,
    verify_database,
    write_pair,
)
from snf_quality_intelligence.measure_coverage_audit import audit_measure_coverage
from snf_quality_intelligence.measure_eligibility import load_measure_deterioration_policy
from snf_quality_intelligence.measure_explorer_data import load_measure_explorer
from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DATABASE_SHA256 = "903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead"
RUN_ID = "20261212T184652.440074Z"
TARGET_CCN = "525554"


def _validate_output_path(
    database_path: str | Path,
    output_path: str | Path,
) -> Path:
    database = Path(database_path).expanduser().resolve()
    candidate = Path(output_path).expanduser()
    output = candidate.resolve()

    if output == database:
        raise ValueError("Briefing output path cannot overwrite the source database")
    if output.is_relative_to(REPOSITORY_ROOT.resolve()):
        raise ValueError("Briefing output path must remain outside the Git repository")
    if candidate.exists() or candidate.is_symlink():
        raise FileExistsError(f"Briefing output already exists: {output}")
    if not output.parent.is_dir():
        raise FileNotFoundError(f"Briefing output directory does not exist: {output.parent}")
    return output


def generate_briefing(
    database_path: str | Path,
    *,
    output_path: str | Path | None = None,
    audit_output: str | Path | None = None,
    stdout: BinaryIO | None = None,
    provider: str = "local",
    model: str | None = None,
) -> str:
    """Build and optionally save one locally reviewable, non-approved briefing."""
    database = Path(database_path).expanduser().resolve()
    if not database.is_file():
        raise FileNotFoundError(f"TASK-0014 trend database does not exist: {database}")
    output = (
        _validate_output_path(database, output_path)
        if output_path is not None
        else None
    )

    if audit_output is None and output is not None:
        audit_output = output.with_suffix(".audit.json")
    sidecar = _validate_output_path(database, audit_output) if audit_output is not None else None
    if output is not None and output == sidecar:
        raise ValueError("Markdown and audit paths must be distinct")
    if provider not in {"local", "openai"} or (provider == "local" and model is not None):
        raise ValueError("Choose local or openai. --model requires --provider openai")
    before = verify_database(database, DATABASE_SHA256)
    audit_report = audit_measure_coverage(database)
    explorer_data = load_measure_explorer(database, ccn=TARGET_CCN)
    policy_document = load_measure_deterioration_policy()
    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)
    validate_source(payload, TARGET_CCN, RUN_ID, before)
    if provider == "local":
        draft = local_draft(payload)
    else:
        if model is None:
            model = os.environ.get("SNF_SYNTHESIS_MODEL", DEFAULT_MODEL)
        model = model.strip()
        draft = draft_briefing(payload, model=model)
    markdown = render_briefing_markdown(payload, draft)
    after = verify_database(database, before)
    write_pair(
        output, sidecar, markdown.encode(), payload=payload, draft=draft,
        model=model, before=before, after=after, stdout=stdout,
    )
    return markdown


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Draft a source-grounded facility leadership briefing."
    )
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--audit-output", type=Path)
    parser.add_argument("--provider", choices=("local", "openai"), default="local")
    parser.add_argument("--model")
    args = parser.parse_args(argv)

    try:
        generate_briefing(
            args.database,
            output_path=args.output,
            audit_output=args.audit_output,
            stdout=sys.stdout.buffer if args.output is None else None,
            provider=args.provider,
            model=args.model,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
