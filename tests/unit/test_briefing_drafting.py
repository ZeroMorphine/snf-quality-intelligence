from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from snf_quality_intelligence import briefing_drafting
from snf_quality_intelligence.briefing_drafting import (
    BRIEFING_DRAFT_SCHEMA,
    _provider_projection,
)
from snf_quality_intelligence.briefing_publication import compute_payload_sha256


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


def test_provider_projection_contains_only_approved_facility_facts() -> None:
    payload = _payload()

    projection = _provider_projection(payload)

    assert projection["facility"] == payload["facility"]
    assert projection["payload_sha256"] == compute_payload_sha256(payload)
    assert projection["measures"][0]["identity"] == payload["measures"][0]["identity"]
    assert (
        projection["measures"][0]["source_score_direction"]
        == payload["measures"][0]["source_score_direction"]
    )
    assert projection["measures"][0]["coverage"]["by_grain"] == {"mds_quarter": 2}
    assert projection["measures"][0]["observations"][0]["value"]["decimal"] == "10.0"
    assert projection["measures"][0]["comparisons"][0]["source_change"] == "2.3"
    assert projection["limitations"] == [
        *payload["limitations"],
        *payload["measures"][0]["limitations"],
    ]

    serialized = str(projection)
    for forbidden in (
        "private-run-id",
        "private_run_id",
        "private/database.duckdb",
        "private/2026-08-26.csv",
        "private-version-id",
        "suppressed_measure_metadata",
        "unknown_private_field",
        "archive_hashes",
        "source_row_numbers",
        "accepted_derivative_sha256",
        "upstream_source_sha256",
    ):
        assert forbidden not in serialized


def test_provider_projection_uses_measure_limitations_without_top_level_field() -> None:
    payload = _payload()
    payload.pop("limitations")

    projection = _provider_projection(payload)

    assert projection["limitations"] == payload["measures"][0]["limitations"]


def test_briefing_draft_schema_matches_publication_contract() -> None:
    schema = BRIEFING_DRAFT_SCHEMA

    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {
        "schema_version",
        "payload_sha256",
        "title",
        "executive_summary",
        "measure_sections",
        "closing_note",
    }
    assert set(schema["properties"]) == set(schema["required"])

    section = schema["properties"]["measure_sections"]["items"]
    assert section["additionalProperties"] is False
    assert set(section["required"]) == {
        "measure_key",
        "observation_refs",
        "comparison_refs",
        "wording",
    }
    assert section["properties"]["measure_key"]["additionalProperties"] is False
    assert section["properties"]["observation_refs"]["items"]["additionalProperties"] is False
    assert section["properties"]["comparison_refs"]["items"]["additionalProperties"] is False


def _valid_draft(payload: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "payload_sha256": compute_payload_sha256(payload),
        "title": "QAPI quality measure briefing",
        "executive_summary": (
            "This briefing provides context for reviewing facility-level measures."
        ),
        "measure_sections": [
            {
                "measure_key": {
                    "source_family": "mds",
                    "measure_code": "401",
                    "resident_type": "Long Stay",
                },
                "observation_refs": [
                    {"grain": "mds_quarter", "period_label": "2025Q4"},
                    {"grain": "mds_quarter", "period_label": "2026Q1"},
                ],
                "comparison_refs": [{"grain": "mds_quarter"}],
                "wording": "The observations are presented with source-definition context.",
            }
        ],
        "closing_note": "This descriptive material is intended to support human review.",
    }


class _FakeResponses:
    def __init__(self, response: object = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, object]] = []

    def create(self, **kwargs: object) -> object:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


class _FakeClient:
    def __init__(self, responses: _FakeResponses) -> None:
        self.responses = responses


def _install_fake_client(monkeypatch, response: object, *, error=None):
    responses = _FakeResponses(response, error)
    client = _FakeClient(responses)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("SNF_SYNTHESIS_MODEL", raising=False)
    monkeypatch.setattr(
        briefing_drafting, "_create_openai_client", lambda api_key: client
    )
    return responses


def test_uses_openai_responses_with_strict_schema_and_minimized_input(monkeypatch) -> None:
    payload = _payload()
    draft = _valid_draft(payload)
    response = SimpleNamespace(
        status="completed", output_text=json.dumps(draft), output=[]
    )
    calls = _install_fake_client(monkeypatch, response)

    result = briefing_drafting.draft_briefing(payload)

    assert result == draft
    assert len(calls.calls) == 1
    request = calls.calls[0]
    assert request["model"] == "gpt-6.2-sol"
    assert request["store"] is False
    assert request["text"]["format"]["type"] == "json_schema"
    assert request["text"]["format"]["strict"] is True
    assert request["text"]["format"]["schema"] == BRIEFING_DRAFT_SCHEMA
    assert "tools" not in request
    user_content = request["input"][1]["content"]
    assert "private-run-id" not in user_content
    assert "private/2026-08-26.csv" not in user_content
    assert "/private/database.duckdb" not in user_content


def test_requires_api_key_and_valid_model_before_client_creation(monkeypatch) -> None:
    payload = _payload()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(
        briefing_drafting,
        "_create_openai_client",
        lambda api_key: pytest.fail("client must not be created"),
    )

    with pytest.raises(briefing_drafting.BriefingDraftError, match="OPENAI_API_KEY"):
        briefing_drafting.draft_briefing(payload)

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("SNF_SYNTHESIS_MODEL", " ")
    with pytest.raises(briefing_drafting.BriefingDraftError, match="model"):
        briefing_drafting.draft_briefing(payload)


def test_rejects_refusal_and_incomplete_responses(monkeypatch) -> None:
    payload = _payload()
    refusal = SimpleNamespace(
        status="completed",
        output_text="",
        output=[SimpleNamespace(content=[SimpleNamespace(type="refusal")])],
    )
    _install_fake_client(monkeypatch, refusal)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="refusal"):
        briefing_drafting.draft_briefing(payload)

    incomplete = SimpleNamespace(status="incomplete", output_text="{}", output=[])
    _install_fake_client(monkeypatch, incomplete)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="incomplete"):
        briefing_drafting.draft_briefing(payload)


def test_rejects_missing_or_invalid_response_text(monkeypatch) -> None:
    payload = _payload()
    missing = SimpleNamespace(status="completed", output_text="", output=[])
    _install_fake_client(monkeypatch, missing)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="empty"):
        briefing_drafting.draft_briefing(payload)

    malformed = SimpleNamespace(status="completed", output_text="{", output=[])
    _install_fake_client(monkeypatch, malformed)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="JSON"):
        briefing_drafting.draft_briefing(payload)


def test_rejects_digest_and_measure_coverage_drift(monkeypatch) -> None:
    payload = _payload()
    draft = _valid_draft(payload)
    draft["payload_sha256"] = "0" * 64
    response = SimpleNamespace(
        status="completed", output_text=json.dumps(draft), output=[]
    )
    _install_fake_client(monkeypatch, response)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="digest"):
        briefing_drafting.draft_briefing(payload)

    valid_section = _valid_draft(payload)["measure_sections"][0]
    duplicate_sections = [copy.deepcopy(valid_section), copy.deepcopy(valid_section)]
    extra_section = copy.deepcopy(valid_section)
    extra_section["measure_key"]["measure_code"] = "481"

    for sections in ([], duplicate_sections, [extra_section]):
        draft = _valid_draft(payload)
        draft["measure_sections"] = sections
        response = SimpleNamespace(
            status="completed", output_text=json.dumps(draft), output=[]
        )
        _install_fake_client(monkeypatch, response)
        with pytest.raises(briefing_drafting.BriefingDraftError):
            briefing_drafting.draft_briefing(payload)


def test_surfaces_provider_api_errors_without_retry(monkeypatch) -> None:
    payload = _payload()
    error = RuntimeError("provider unavailable")
    calls = _install_fake_client(monkeypatch, None, error=error)

    with pytest.raises(RuntimeError, match="provider unavailable"):
        briefing_drafting.draft_briefing(payload)

    assert len(calls.calls) == 1


def test_openai_client_disables_sdk_retries_and_sets_timeout(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class FakeOpenAI:
        def __init__(self, **kwargs: object) -> None:
            captured.update(kwargs)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))

    briefing_drafting._create_openai_client("secret")

    assert captured == {"api_key": "secret", "timeout": 30.0, "max_retries": 0}


def test_renderer_uses_payload_values_and_lineage_not_model_authored_facts() -> None:
    payload = _payload()
    draft = _valid_draft(payload)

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
    assert "The observations are presented with source-definition context." in markdown
    assert "private-run-id" not in markdown
    assert "/private/database.duckdb" not in markdown


def test_renderer_preserves_payload_measure_order_and_renders_each_once() -> None:
    payload = _payload()
    second_measure = copy.deepcopy(payload["measures"][0])
    second_measure["identity"]["measure_code"] = "402"
    second_measure["identity"]["label"] = "Measure 402"
    second_measure["identity"]["specification_reference"] = "N402.01"
    payload["measures"].append(second_measure)
    payload["included_measure_count"] = 2
    payload["included_observation_count"] = 4

    draft = _valid_draft(payload)
    second_section = copy.deepcopy(draft["measure_sections"][0])
    second_section["measure_key"]["measure_code"] = "402"
    draft["measure_sections"].append(second_section)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    markdown = briefing_drafting.render_briefing_markdown(payload, draft)

    assert markdown.index("Measure 401") < markdown.index("Measure 402")
    assert markdown.count("## Measure 401") == 1
    assert markdown.count("## Measure 402") == 1


def test_renderer_revalidates_digest_wording_and_complete_references() -> None:
    payload = _payload()
    draft = _valid_draft(payload)
    draft["payload_sha256"] = "0" * 64
    with pytest.raises(briefing_drafting.BriefingDraftError, match="digest"):
        briefing_drafting.render_briefing_markdown(payload, draft)

    draft = _valid_draft(payload)
    draft["measure_sections"][0]["wording"] = "The result is 999."
    with pytest.raises(briefing_drafting.BriefingDraftError, match="numeric claims"):
        briefing_drafting.render_briefing_markdown(payload, draft)

    draft = _valid_draft(payload)
    draft["measure_sections"][0]["observation_refs"].pop()
    with pytest.raises(briefing_drafting.BriefingDraftError, match="observation references"):
        briefing_drafting.render_briefing_markdown(payload, draft)

    draft = _valid_draft(payload)
    draft["measure_sections"][0]["comparison_refs"] = []
    with pytest.raises(briefing_drafting.BriefingDraftError, match="comparison references"):
        briefing_drafting.render_briefing_markdown(payload, draft)



def _load_cli():
    path = Path(__file__).resolve().parents[2] / "scripts" / "draft_leadership_briefing.py"
    spec = importlib.util.spec_from_file_location("draft_leadership_briefing", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_cli_orchestrates_existing_read_only_loaders_in_order(monkeypatch, tmp_path) -> None:
    cli = _load_cli()

    database = tmp_path / "accepted.duckdb"
    database.touch()
    payload = _payload()
    draft = _valid_draft(payload)
    calls: list[str] = []

    monkeypatch.setattr(
        cli,
        "audit_measure_coverage",
        lambda path: calls.append("audit") or {"audit": "synthetic"},
    )
    monkeypatch.setattr(
        cli,
        "load_measure_explorer",
        lambda path, *, ccn: calls.append("explorer") or {"explorer": "synthetic"},
    )
    monkeypatch.setattr(
        cli,
        "load_measure_deterioration_policy",
        lambda: calls.append("policy") or {"policy": "synthetic"},
    )
    monkeypatch.setattr(
        cli,
        "build_synthesis_payload",
        lambda audit, explorer, policy: calls.append("payload") or payload,
    )
    monkeypatch.setattr(
        cli,
        "draft_briefing",
        lambda value, *, model: calls.append("draft") or draft,
    )
    monkeypatch.setattr(
        cli,
        "render_briefing_markdown",
        lambda value, result: calls.append("render") or "DRAFT MARKDOWN",
    )

    result = cli.generate_briefing(database)

    assert result == "DRAFT MARKDOWN"
    assert calls == ["audit", "explorer", "policy", "payload", "draft", "render"]


def test_cli_writes_only_new_output_outside_repository(monkeypatch, tmp_path) -> None:
    cli = _load_cli()

    repository = tmp_path / "repository"
    repository.mkdir()
    monkeypatch.setattr(cli, "REPOSITORY_ROOT", repository)
    database = tmp_path / "accepted.duckdb"
    database.touch()

    assert cli._validate_output_path(database, tmp_path / "briefing.md") == (
        tmp_path / "briefing.md"
    )
    with pytest.raises(ValueError, match="outside the Git repository"):
        cli._validate_output_path(database, repository / "briefing.md")
    with pytest.raises(ValueError, match="database"):
        cli._validate_output_path(database, database)
    existing = tmp_path / "existing.md"
    existing.touch()
    with pytest.raises(FileExistsError, match="already exists"):
        cli._validate_output_path(database, existing)


def test_cli_writes_rendered_markdown_without_overwriting(monkeypatch, tmp_path) -> None:
    cli = _load_cli()

    database = tmp_path / "accepted.duckdb"
    database.touch()
    output = tmp_path / "briefing.md"
    payload = _payload()
    draft = _valid_draft(payload)
    monkeypatch.setattr(cli, "audit_measure_coverage", lambda path: {})
    monkeypatch.setattr(cli, "load_measure_explorer", lambda path, *, ccn: {})
    monkeypatch.setattr(cli, "load_measure_deterioration_policy", lambda: {})
    monkeypatch.setattr(cli, "build_synthesis_payload", lambda *args: payload)
    monkeypatch.setattr(cli, "draft_briefing", lambda value, *, model: draft)
    monkeypatch.setattr(cli, "render_briefing_markdown", lambda value, result: "DRAFT")

    result = cli.generate_briefing(database, output_path=output)

    assert result == "DRAFT"
    assert output.read_text(encoding="utf-8") == "DRAFT"
    with pytest.raises(FileExistsError, match="already exists"):
        cli.generate_briefing(database, output_path=output)


def test_renderer_neutralizes_markdown_and_html_in_model_prose() -> None:
    payload = _payload()
    draft = _valid_draft(payload)
    draft["title"] = "QAPI <script>blocked</script>"
    draft["executive_summary"] = (
        "[link](https://example.invalid) and "
        "![image](https://example.invalid/image.png)"
    )
    draft["measure_sections"][0]["wording"] = "**bold text**\n# injected heading"

    markdown = briefing_drafting.render_briefing_markdown(payload, draft)

    assert "<script>" not in markdown
    assert "https://example.invalid" not in markdown
    assert "[link]" not in markdown
    assert "![image]" not in markdown
    assert "**bold text**" not in markdown
    assert "&lt;script&gt;" in markdown
    assert "injected heading" in markdown


def test_renderer_rejects_ranking_or_prioritization_language() -> None:
    payload = _payload()
    for summary in (
        "This is the highest priority measure.",
        "This measure is better than the others.",
        "This is the strongest measure.",
    ):
        draft = _valid_draft(payload)
        draft["executive_summary"] = summary
        with pytest.raises(briefing_drafting.BriefingDraftError, match="ranking"):
            briefing_drafting.render_briefing_markdown(payload, draft)


def test_renderer_collects_measure_limitations_without_root_limitations() -> None:
    payload = _payload()
    payload.pop("limitations")
    draft = _valid_draft(payload)

    markdown = briefing_drafting.render_briefing_markdown(payload, draft)

    assert "Synthetic test limitation." in markdown
    assert "## Overall limitations" in markdown


def test_renderer_neutralizes_untrusted_source_text() -> None:
    payload = _payload()
    payload.pop("limitations")
    payload["measures"][0]["observations"][0]["quality"]["source_footnote"] = (
        "<script>alert(1)</script> **untrusted** [external](https://example.test)"
    )
    payload["measures"][0]["limitations"] = [
        "**untrusted limitation** [external](https://example.test)"
    ]
    draft = _valid_draft(payload)

    markdown = briefing_drafting.render_briefing_markdown(payload, draft)

    assert "<script>" not in markdown
    assert "**untrusted**" not in markdown
    assert "**untrusted limitation**" not in markdown
    assert "[external](" not in markdown


def test_safe_prose_escapes_original_characters_without_remangling_entities() -> None:
    assert briefing_drafting._safe_prose("a_b | c&d <tag>") == (
        "a&#95;b &#124; c&amp;d &lt;tag&gt;"
    )


def test_context_only_comparison_renders_status_once() -> None:
    comparison = {
        "grain": "claims_reporting_period",
        "status": "context_only",
        "message": "Overlapping claims periods are context only.",
        "limitation": "These periods are not independent observations.",
        "previous_period": None,
        "current_period": None,
        "previous_score": None,
        "current_score": None,
        "source_change": None,
        "change_unit": None,
        "direction_basis": None,
    }

    lines = briefing_drafting._render_comparison(comparison)

    assert lines.count("- Status: context_only.") == 1
    assert "- Context: Overlapping claims periods are context only." in lines

def test_safe_prose_escapes_a_single_backslash_once() -> None:
    value = "a" + chr(92) + "b"

    assert briefing_drafting._safe_prose(value) == "a&#92;b"
