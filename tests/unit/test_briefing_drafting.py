from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

from snf_quality_intelligence import briefing_drafting


def _payload() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "payload_type": "facility_measure_synthesis",
        "facility": {"ccn": "525554", "name": "Bethel Home — Miravida Living"},
        "source_snapshot": {
            "task_0014_run_id": "private-run-id",
            "processed_at_utc": "2026-12-12T18:46:52+00:00",
            "accepted_derivative_sha256": "b" * 64,
            "upstream_source_sha256": "a" * 64,
        },
        "included_measure_count": 1,
        "included_observation_count": 2,
        "measures": [
            {
                "identity": {
                    "source_family": "mds",
                    "measure_code": "401",
                    "label": "Measure 401",
                    "resident_type": "Long Stay",
                    "value_unit": "percentage",
                    "specification_reference": "N401.01",
                    "specification_version": "V18",
                },
                "source_score_direction": {
                    "status": "approved",
                    "value": "higher_is_worse",
                    "basis": "An increase in this source score is adverse.",
                },
                "coverage": {
                    "state": "observations_present",
                    "observation_count": 2,
                    "by_grain": {"mds_quarter": 2},
                    "by_resolution_status": {"resolved": 2},
                    "by_value_state": {"present": 2},
                    "private_detail": {"source_paths": ["/private/path.csv"]},
                },
                "observations": [
                    {
                        "grain": "mds_quarter",
                        "period": {
                            "label": "2025Q4",
                            "start_date": "2025-10-01",
                            "end_date": "2025-12-31",
                        },
                        "specification": {
                            "reference": "N401.01",
                            "version": "V18",
                            "segment": "N401.01|V18",
                            "boundary_status": "after",
                        },
                        "quality": {
                            "resolution_status": "resolved",
                            "value_state": "present",
                            "quarter_value_state": "present",
                            "occurrence_count": 1,
                            "within_publication_duplicate": False,
                            "has_cross_publication_conflict": False,
                            "source_footnote": None,
                        },
                        "value": {
                            "display_status": "displayable",
                            "decimal": "10.0",
                            "unit": "percentage",
                            "basis": "source_score",
                        },
                        "source_lineage": {
                            "archive_hashes": ["a" * 64],
                            "source_files": ["private/2026-08-26.csv"],
                            "source_row_numbers": [
                                {
                                    "filename": "private/2026-08-26.csv",
                                    "vintage": "2026-08-26",
                                    "row_number": 2,
                                }
                            ],
                            "source_vintages": ["2026-08-26"],
                            "version_ids": ["private-version-id"],
                        },
                        "overlapping_period_labels": [],
                    },
                    {
                        "grain": "mds_quarter",
                        "period": {
                            "label": "2026Q1",
                            "start_date": "2026-01-01",
                            "end_date": "2026-03-31",
                        },
                        "specification": {
                            "reference": "N401.01",
                            "version": "V18",
                            "segment": "N401.01|V18",
                            "boundary_status": "after",
                        },
                        "quality": {
                            "resolution_status": "resolved",
                            "value_state": "present",
                            "quarter_value_state": "present",
                            "occurrence_count": 1,
                            "within_publication_duplicate": False,
                            "has_cross_publication_conflict": False,
                            "source_footnote": None,
                        },
                        "value": {
                            "display_status": "displayable",
                            "decimal": "12.3",
                            "unit": "percentage",
                            "basis": "source_score",
                        },
                        "source_lineage": {
                            "archive_hashes": ["a" * 64],
                            "source_files": ["private/2026-08-26.csv"],
                            "source_row_numbers": [
                                {
                                    "filename": "private/2026-08-26.csv",
                                    "vintage": "2026-08-26",
                                    "row_number": 3,
                                }
                            ],
                            "source_vintages": ["2026-08-26"],
                            "version_ids": ["private-version-id-2"],
                        },
                        "overlapping_period_labels": [],
                    },
                ],
                "comparisons": [
                    {
                        "grain": "mds_quarter",
                        "status": "comparison_available",
                        "message": "A descriptive source-score comparison is available.",
                        "previous_period": "2025Q4",
                        "current_period": "2026Q1",
                        "previous_score": "10.0",
                        "current_score": "12.3",
                        "source_change": "2.3",
                        "change_unit": "percentage_points",
                        "direction_basis": "An increase in this source score is adverse.",
                        "limitation": "This describes source-score movement, not its cause.",
                    }
                ],
                "limitations": ["Synthetic test limitation."],
                "suppressed_measure_metadata": {"measure_code": "481"},
            }
        ],
        "limitations": ["Public facility-level descriptive data only."],
        "private_run_id": "must-not-leave-local",
        "unknown_private_field": {"database_path": "/private/database.duckdb"},
    }




def test_local_draft_is_deterministic_and_needs_no_api_key(monkeypatch) -> None:
    payload = _payload()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SNF_SYNTHESIS_MODEL", raising=False)

    first = briefing_drafting.draft_briefing(payload)
    second = briefing_drafting.draft_briefing(payload)

    assert first == second
    assert first["schema_version"] == "1.0"
    assert first["payload_sha256"]
    assert first["title"] == "Facility Quality Measures: Leadership Review"
    assert len(first["measure_sections"]) == len(payload["measures"])
    section = first["measure_sections"][0]
    assert section["measure_key"] == {
        "source_family": "mds",
        "measure_code": "401",
        "resident_type": "Long Stay",
    }
    assert section["observation_refs"] == [
        {"grain": "mds_quarter", "period_label": "2025Q4"},
        {"grain": "mds_quarter", "period_label": "2026Q1"},
    ]
    assert section["comparison_refs"] == [{"grain": "mds_quarter"}]


def test_local_draft_covers_every_measure_in_payload_order() -> None:
    payload = _payload()
    second_measure = copy.deepcopy(payload["measures"][0])
    second_measure["identity"]["measure_code"] = "402"
    second_measure["identity"]["label"] = "Measure 402"
    payload["measures"].append(second_measure)
    payload["included_measure_count"] = 2
    payload["included_observation_count"] = 4

    draft = briefing_drafting.draft_briefing(payload)

    assert [section["measure_key"]["measure_code"] for section in draft["measure_sections"]] == [
        "401",
        "402",
    ]


def test_local_renderer_uses_payload_values_and_complete_source_lineage() -> None:
    payload = _payload()
    draft = briefing_drafting.draft_briefing(payload)

    markdown = briefing_drafting.render_briefing_markdown(payload, draft)

    assert "DRAFT — NOT APPROVED FOR DISTRIBUTION" in markdown
    assert "Bethel Home — Miravida Living" in markdown
    assert "Measure 401" in markdown
    assert "2025Q4" in markdown
    assert "2026Q1" in markdown
    assert "10.0 percentage" in markdown
    assert "12.3 percentage" in markdown
    assert "2.3 percentage_points" in markdown
    assert "a" * 64 in markdown
    assert "private/2026-08-26.csv" in markdown
    assert "row 2 in private/2026-08-26.csv (vintage 2026-08-26)" in markdown
    assert "row 3 in private/2026-08-26.csv (vintage 2026-08-26)" in markdown
    assert "Synthetic test limitation." in markdown
    assert "private-run-id" not in markdown
    assert "/private/database.duckdb" not in markdown


def test_local_renderer_retains_publication_validation() -> None:
    payload = _payload()
    draft = briefing_drafting.draft_briefing(payload)

    draft["payload_sha256"] = "0" * 64
    with pytest.raises(briefing_drafting.BriefingDraftError, match="digest"):
        briefing_drafting.render_briefing_markdown(payload, draft)

    draft = briefing_drafting.draft_briefing(payload)
    draft["measure_sections"][0]["wording"] = "The result is 999."
    with pytest.raises(briefing_drafting.BriefingDraftError, match="numeric claims"):
        briefing_drafting.render_briefing_markdown(payload, draft)


def _load_cli():
    path = Path(__file__).resolve().parents[2] / "scripts" / "draft_leadership_briefing.py"
    spec = importlib.util.spec_from_file_location("draft_leadership_briefing", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cli_runs_only_local_read_only_builders(monkeypatch, tmp_path) -> None:
    cli = _load_cli()
    database = tmp_path / "accepted.duckdb"
    database.touch()
    payload = _payload()
    calls: list[str] = []

    monkeypatch.setattr(
        cli, "audit_measure_coverage",
        lambda path: calls.append("audit") or {"audit": "synthetic"},
    )
    monkeypatch.setattr(
        cli, "load_measure_explorer",
        lambda path, *, ccn: calls.append("explorer") or {"explorer": "synthetic"},
    )
    monkeypatch.setattr(
        cli, "load_measure_deterioration_policy",
        lambda: calls.append("policy") or {"policy": "synthetic"},
    )
    monkeypatch.setattr(
        cli, "build_synthesis_payload",
        lambda audit, explorer, policy: calls.append("payload") or payload,
    )
    monkeypatch.setattr(
        cli, "draft_briefing",
        lambda value: calls.append("local_draft") or {"draft": "synthetic"},
    )
    monkeypatch.setattr(
        cli, "render_briefing_markdown",
        lambda value, result: calls.append("render") or "LOCAL DRAFT",
    )

    result = cli.generate_briefing(database)

    assert result == "LOCAL DRAFT"
    assert calls == ["audit", "explorer", "policy", "payload", "local_draft", "render"]


def test_cli_output_path_safety_and_no_overwrite(monkeypatch, tmp_path) -> None:
    cli = _load_cli()
    repository = tmp_path / "repository"
    repository.mkdir()
    monkeypatch.setattr(cli, "REPOSITORY_ROOT", repository)
    database = tmp_path / "accepted.duckdb"
    database.touch()

    output = tmp_path / "briefing.md"
    assert cli._validate_output_path(database, output) == output
    with pytest.raises(ValueError, match="outside the Git repository"):
        cli._validate_output_path(database, repository / "briefing.md")
    with pytest.raises(ValueError, match="database"):
        cli._validate_output_path(database, database)
    output.touch()
    with pytest.raises(FileExistsError, match="already exists"):
        cli._validate_output_path(database, output)


def test_renderer_neutralizes_markup_in_locally_generated_text() -> None:
    payload = _payload()
    draft = briefing_drafting.draft_briefing(payload)
    draft["title"] = "QAPI <script>blocked</script>"
    draft["executive_summary"] = "[link](https://example.invalid)"
    draft["measure_sections"][0]["wording"] = "**bold text**"

    markdown = briefing_drafting.render_briefing_markdown(payload, draft)

    assert "<script>" not in markdown
    assert "https://example.invalid" not in markdown
    assert "[link]" not in markdown
    assert "**bold text**" not in markdown
    assert "&lt;script&gt;" in markdown


def test_local_renderer_uses_measure_limitations_when_payload_has_no_root_list() -> None:
    payload = _payload()
    payload.pop("limitations")

    markdown = briefing_drafting.render_briefing_markdown(
        payload,
        briefing_drafting.draft_briefing(payload),
    )

    assert "Synthetic test limitation." in markdown
    assert "Overall limitations" in markdown
    assert "Public facility-level descriptive data only." not in markdown


def test_local_renderer_deduplicates_aggregate_limitations() -> None:
    payload = _payload()
    payload["measures"][0]["limitations"].append(payload["limitations"][0])

    markdown = briefing_drafting.render_briefing_markdown(
        payload,
        briefing_drafting.draft_briefing(payload),
    )

    overall_limitations = markdown.split("## Overall limitations", 1)[1]
    assert overall_limitations.count("- Public facility-level descriptive data only.") == 1


def test_local_renderer_rejects_invalid_measure_limitations() -> None:
    payload = _payload()
    payload["measures"][0]["limitations"] = [" ", None]

    with pytest.raises(briefing_drafting.BriefingDraftError, match="Measure limitations"):
        briefing_drafting.render_briefing_markdown(
            payload,
            briefing_drafting.draft_briefing(payload),
        )


def test_context_only_comparison_renders_status_once() -> None:
    comparison = {
        "grain": "mds_four_quarter_window",
        "status": "context_only",
        "message": "Rolling windows are context only.",
        "previous_period": None,
        "current_period": None,
        "previous_score": None,
        "current_score": None,
        "source_change": None,
        "change_unit": None,
        "direction_basis": None,
        "limitation": "Do not interpret as sequential independent periods.",
    }

    lines = briefing_drafting._render_comparison(comparison)

    assert [line for line in lines if line.startswith("- Status:")] == [
        "- Status: context_only."
    ]


def test_renderer_does_not_print_null_quarter_value_state() -> None:
    payload = _payload()
    payload["measures"][0]["observations"][0]["quality"][
        "quarter_value_state"
    ] = None
    markdown = briefing_drafting.render_briefing_markdown(
        payload,
        briefing_drafting.draft_briefing(payload),
    )

    assert "quarter value None" not in markdown
    assert "quarter value state not supplied" in markdown


def test_renderer_labels_occurrence_count_as_contributing_source_rows() -> None:
    payload = _payload()
    markdown = briefing_drafting.render_briefing_markdown(
        payload,
        briefing_drafting.draft_briefing(payload),
    )

    assert "source rows contributing to this observation: 1" in markdown
    assert "occurrences 1" not in markdown


def test_renderer_emits_shared_limitations_once_and_keeps_measure_specific_items() -> None:
    payload = _payload()
    first = payload["measures"][0]
    first["limitations"] = ["Shared limitation.", "Measure 401-specific limitation."]
    second = copy.deepcopy(first)
    second["identity"]["measure_code"] = "402"
    second["identity"]["label"] = "Measure 402"
    second["limitations"] = ["Shared limitation.", "Measure 402-specific limitation."]
    payload["measures"].append(second)
    payload["included_measure_count"] = 2
    payload["included_observation_count"] = 4
    payload.pop("limitations")

    markdown = briefing_drafting.render_briefing_markdown(
        payload,
        briefing_drafting.draft_briefing(payload),
    )

    assert markdown.count("- Shared limitation.") == 1
    assert markdown.count("- Measure 401-specific limitation.") == 1
    assert markdown.count("- Measure 402-specific limitation.") == 1
    assert markdown.index("- Measure 401-specific limitation.") < markdown.index(
        "## Measure 402"
    )
    assert markdown.index("- Measure 402-specific limitation.") < markdown.index(
        "## Overall limitations"
    )
