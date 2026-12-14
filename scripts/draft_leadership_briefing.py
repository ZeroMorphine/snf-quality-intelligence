from __future__ import annotations

import argparse
from pathlib import Path
from collections.abc import Sequence
from typing import Any

from snf_quality_intelligence.briefing_drafting import (
    draft_briefing,
    render_briefing_markdown,
)
from snf_quality_intelligence.measure_coverage_audit import audit_measure_coverage
from snf_quality_intelligence.measure_eligibility import load_measure_deterioration_policy
from snf_quality_intelligence.measure_explorer_data import load_measure_explorer
from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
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

    audit_report = audit_measure_coverage(database)
    explorer_data = load_measure_explorer(database, ccn=TARGET_CCN)
    policy_document = load_measure_deterioration_policy()
    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)
    draft = draft_briefing(payload, model=model)
    markdown = render_briefing_markdown(payload, draft)

    if output is not None:
        with output.open("x", encoding="utf-8") as handle:
            handle.write(markdown)

    return markdown


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Draft a source-grounded facility leadership briefing."
    )
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--model")
    args = parser.parse_args(argv)

    try:
        markdown = generate_briefing(
            args.database,
            output_path=args.output,
            model=args.model,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    if args.output is None:
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
