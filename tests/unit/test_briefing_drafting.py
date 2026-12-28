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
            "validation_status": "passed",
            "read_only": True,
            "source_tables_unchanged": True,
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
    second_measure["identity"]["measure_code"] = "404"
    second_measure["identity"]["label"] = "Measure 404"
    second_measure["identity"]["specification_reference"] = "N404.01"
    payload["measures"].append(second_measure)
    payload["included_measure_count"] = 2
    payload["included_observation_count"] = 4

    draft = _valid_draft(payload)
    second_section = copy.deepcopy(draft["measure_sections"][0])
    second_section["measure_key"]["measure_code"] = "404"
    draft["measure_sections"].append(second_section)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    markdown = briefing_drafting.render_briefing_markdown(payload, draft)

    assert markdown.index("Measure 401") < markdown.index("Measure 404")
    assert markdown.count("## Measure 401") == 1
    assert markdown.count("## Measure 404") == 1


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
    monkeypatch.setattr(cli, "verify_database", lambda *args: "b" * 64)
    monkeypatch.setattr(cli, "RUN_ID", "private-run-id")
    monkeypatch.setattr(cli, "DATABASE_SHA256", "b" * 64)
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

    result = cli.generate_briefing(database, provider="openai")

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
    monkeypatch.setattr(cli, "verify_database", lambda *args: "b" * 64)
    monkeypatch.setattr(cli, "RUN_ID", "private-run-id")
    monkeypatch.setattr(cli, "DATABASE_SHA256", "b" * 64)
    draft = _valid_draft(payload)
    monkeypatch.setattr(cli, "audit_measure_coverage", lambda path: {})
    monkeypatch.setattr(cli, "load_measure_explorer", lambda path, *, ccn: {})
    monkeypatch.setattr(cli, "load_measure_deterioration_policy", lambda: {})
    monkeypatch.setattr(cli, "build_synthesis_payload", lambda *args: payload)
    monkeypatch.setattr(cli, "draft_briefing", lambda value, *, model: draft)
    monkeypatch.setattr(cli, "render_briefing_markdown", lambda value, result: "DRAFT")

    result = cli.generate_briefing(database, output_path=output, provider="openai")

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

    with pytest.raises(briefing_drafting.BriefingDraftError):
        briefing_drafting.render_briefing_markdown(payload, draft)
    markdown = briefing_drafting._safe_prose(
        draft["title"] + draft["executive_summary"] + draft["measure_sections"][0]["wording"]
    )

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

    assert "context_only" not in " ".join(lines)
    assert "Context only" in " ".join(lines)
    assert "- Context: Overlapping claims periods are context only." in lines

def test_safe_prose_escapes_a_single_backslash_once() -> None:
    value = "a" + chr(92) + "b"

    assert briefing_drafting._safe_prose(value) == "a&#92;b"


def test_local_entry_point_and_audit(tmp_path):
    from hashlib import sha256
    from io import BytesIO
    from unittest.mock import patch

    cli = _load_cli()
    database = tmp_path / "synthetic.duckdb"
    database.write_bytes(b"synthetic fixture only")
    digest = sha256(database.read_bytes()).hexdigest()
    payload = _payload()
    payload["facility"] = {"name": "SYNTHETIC TEST ONLY", "ccn": "000000"}
    payload["source_snapshot"]["task_0014_run_id"] = "synthetic-fixture"
    payload["source_snapshot"]["accepted_derivative_sha256"] = digest
    output = tmp_path / "synthetic.md"
    args = ["--database", str(database)]
    stdout = BytesIO()
    with (
        patch.object(cli, "DATABASE_SHA256", digest),
        patch.object(cli, "TARGET_CCN", "000000"),
        patch.object(cli, "RUN_ID", "synthetic-fixture"),
        patch.object(cli, "audit_measure_coverage"),
        patch.object(cli, "load_measure_explorer"),
        patch.object(cli, "load_measure_deterioration_policy"),
        patch.object(cli, "build_synthesis_payload", return_value=payload),
        patch.object(cli, "draft_briefing", side_effect=AssertionError),
        patch.object(sys, "stdout", SimpleNamespace(buffer=stdout)),
    ):
        assert cli.main(args) == 0
        plain = stdout.getvalue()
        stdout.seek(0)
        stdout.truncate()
        custom = tmp_path / "stdout.json"
        assert cli.main([*args, "--audit-output", str(custom)]) == 0
        assert cli.main([*args, "--output", str(output)]) == 0
        other = tmp_path / "other.md"
        record = tmp_path / "separate.json"
        assert cli.main([*args, "--output", str(other), "--audit-output", str(record)]) == 0
    data = output.read_bytes()
    assert data == plain == stdout.getvalue() == other.read_bytes()
    assert record.read_bytes() == custom.read_bytes()
    assert not other.with_suffix(".audit.json").exists()
    assert "DRAFT — NOT APPROVED FOR DISTRIBUTION" in data.decode()
    audit = json.loads(output.with_suffix(".audit.json").read_bytes())
    assert audit == json.loads(custom.read_bytes())
    assert audit["facility"] == payload["facility"]
    assert audit["database"] == {"sha256_before": digest, "sha256_after": digest}
    assert audit["payload_schema_version"] == payload["schema_version"]
    assert audit["draft_schema_version"] == "1.0"
    assert audit["draft_sha256"] == compute_payload_sha256(briefing_drafting.local_draft(payload))
    assert audit["distribution_approved"] is False
    assert audit["artifact"] == {"sha256": sha256(data).hexdigest(), "bytes": len(data)}
    assert audit["payload_sha256"] == compute_payload_sha256(payload)
    assert audit["source_snapshot"] == payload["source_snapshot"]
    assert audit["provider"] == "local"
    assert audit["model"] is None
    assert audit["prompt_version"] == "local-template-v2"
    assert audit["schema_sha256"] == compute_payload_sha256(BRIEFING_DRAFT_SCHEMA)
    assert audit["human_review"] == "pending"
    assert audit["evaluation"] == "passed"


def test_local_excludes_context_delta():
    payload = _payload()
    comparison = payload["measures"][0]["comparisons"][0]
    comparison.update(status="context_only", message="Different periods.")
    comparison.update(previous_score=None, current_score=None, source_change=None)
    draft = briefing_drafting.local_draft(payload)
    assert draft["measure_sections"][0]["comparison_refs"] == []
    markdown = briefing_drafting.render_briefing_markdown(payload, draft)
    assert "Different periods." in markdown
    assert "2.3 percentage_points" not in markdown


def test_summary_and_evidence_are_separate():
    payload = _payload()
    draft = _valid_draft(payload)
    markdown = briefing_drafting.render_briefing_markdown(payload, draft)
    summary, evidence = markdown.split("## Detailed measure evidence")
    assert "## Executive summary" in summary
    assert "Available comparisons: 1" in summary
    assert "comparison_available" not in markdown
    assert "## How to read this briefing" in summary
    assert draft["executive_summary"] not in markdown
    assert "MDS quarterly observation" in evidence
    assert "False" not in evidence
    assert markdown.count("Synthetic test limitation.") == 1


def test_pair_rollback(tmp_path):
    from unittest.mock import patch

    from snf_quality_intelligence.briefing_provenance import write_pair

    output = tmp_path / "draft.md"
    audit = tmp_path / "draft.audit.json"
    payload = _payload()

    def save():
        write_pair(
            output, audit, b"draft", payload=payload, draft=_valid_draft(payload), model=None,
            before="b" * 64, after="b" * 64,
        )

    output.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        save()
    assert not audit.exists()
    assert output.read_bytes() == b"existing"
    output.unlink()
    original = Path.open

    def interrupt(path, mode):
        handle = original(path, mode)
        if path == output:
            handle.write(b"partial")
            handle.write = lambda data: 0
        return handle

    with patch.object(Path, "open", interrupt), pytest.raises(OSError, match="Incomplete"):
        save()
    assert not output.exists() and not audit.exists()


def test_provider_rejects_unsupported_plain_language(monkeypatch):
    payload = _payload()
    for wording in ("Care improved.", "Falls are increasing.", "Staffing explains the change."):
        draft = _valid_draft(payload)
        draft["measure_sections"][0]["wording"] = wording
        response = SimpleNamespace(status="completed", output_text=json.dumps(draft), output=[])
        _install_fake_client(monkeypatch, response)
        with pytest.raises(briefing_drafting.BriefingDraftError, match="unsupported"):
            briefing_drafting.draft_briefing(payload)


def test_malformed_draft_and_context_delta_fail_closed():
    payload = _payload()
    for draft in (None, [], {}, {"measure_sections": [None]}):
        with pytest.raises(briefing_drafting.BriefingDraftError):
            briefing_drafting.render_briefing_markdown(payload, draft)
    payload["measures"][0]["comparisons"][0]["status"] = "context_only"
    with pytest.raises(briefing_drafting.BriefingDraftError):
        briefing_drafting.render_briefing_markdown(payload, briefing_drafting.local_draft(payload))


def test_inventory_never_aggregates_movement():
    payload = _payload()
    expected = briefing_drafting._summary(payload)
    measure = payload["measures"][0]
    for change in ("-0.1", "0.0", "0.1"):
        measure["comparisons"][0]["source_change"] = change
        assert briefing_drafting._summary(payload) == expected
    for phrase in ("Adverse direction", "Opposite direction", "Unchanged"):
        assert phrase not in " ".join(expected)


def test_unapproved_direction_fails_closed():
    payload = _payload()
    payload["measures"][0]["source_score_direction"]["status"] = "pending"
    with pytest.raises(briefing_drafting.BriefingDraftError, match="approved direction"):
        briefing_drafting.render_briefing_markdown(payload, briefing_drafting.local_draft(payload))


def test_cli_preflight_protects_existing_audit_and_database(tmp_path):
    cli = _load_cli()
    database = tmp_path / "synthetic.duckdb"
    database.touch()
    output = tmp_path / "draft.md"
    audit = tmp_path / "draft.audit.json"
    audit.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        cli.generate_briefing(database, output_path=output)
    assert audit.read_bytes() == b"original"
    assert not output.exists()
    with pytest.raises(ValueError, match="SHA-256"):
        cli.generate_briefing(database)
    with pytest.raises(ValueError, match="requires --provider"):
        cli.generate_briefing(database, model="model")


def test_cli_rechecks_database_after_render(monkeypatch, tmp_path):
    from hashlib import sha256

    cli = _load_cli()
    database = tmp_path / "synthetic.duckdb"
    database.touch()
    output = tmp_path / "draft.md"
    payload = _payload()
    digest = sha256(b"").hexdigest()
    payload["source_snapshot"]["accepted_derivative_sha256"] = digest
    monkeypatch.setattr(cli, "DATABASE_SHA256", digest)
    monkeypatch.setattr(cli, "RUN_ID", "private-run-id")
    monkeypatch.setattr(cli, "audit_measure_coverage", lambda path: {})
    monkeypatch.setattr(cli, "load_measure_explorer", lambda path, *, ccn: {})
    monkeypatch.setattr(cli, "load_measure_deterioration_policy", lambda: {})
    monkeypatch.setattr(cli, "build_synthesis_payload", lambda *args: payload)

    def mutate(*args):
        database.write_bytes(b"changed")
        return "draft"

    monkeypatch.setattr(cli, "render_briefing_markdown", mutate)
    with pytest.raises(ValueError, match="SHA-256"):
        cli.generate_briefing(database, output_path=output)
    assert list(tmp_path.iterdir()) == [database]


@pytest.mark.parametrize(
    "text",
    [
        "Percentage of long stay residents who were physically restrained",
        "Falls with major injury",
        "Short-stay flu shots",
        "Antipsychotic use",
        "The facility exceeds the state benchmark.",
        "Staffing explains the change.",
        "The facility meets all requirements.",
    ],
)
def test_renderer_rejects_unsupported_wording(text):
    payload = _payload()
    draft = _valid_draft(payload)
    for field in ("title", "closing_note", "executive_summary"):
        with pytest.raises(briefing_drafting.BriefingDraftError):
            briefing_drafting.render_briefing_markdown(payload, {**draft, field: text})
    draft["measure_sections"][0]["wording"] = text
    with pytest.raises(briefing_drafting.BriefingDraftError):
        briefing_drafting.render_briefing_markdown(payload, draft)


def test_explicit_audit_path_preflight(tmp_path):
    cli = _load_cli()
    db = tmp_path / "db"
    db.touch()
    output = tmp_path / "draft.md"
    link = tmp_path / "link"
    link.symlink_to(tmp_path / "missing")
    for bad in (output, db, link, tmp_path / "missing" / "audit", cli.REPOSITORY_ROOT / "audit"):
        with pytest.raises((ValueError, OSError)) as error:
            cli.generate_briefing(db, output_path=output, audit_output=bad)
        assert "SHA-256" not in str(error)
    assert not output.exists() and link.is_symlink()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("processed_at_utc", "yesterday"),
        ("processed_at_utc", "2026-12-12"),
        ("upstream_source_sha256", "bad"),
        ("accepted_derivative_sha256", None),
        ("task_0014_run_id", ""),
    ],
)
def test_source_validation(field, value):
    cli = _load_cli()
    payload = _payload()
    payload["source_snapshot"][field] = value
    with pytest.raises(ValueError):
        cli.validate_source(payload, "525554", "private-run-id", "b" * 64)


def test_cli_rejects_unsafe_drafts_before_writing(monkeypatch, tmp_path):
    cli = _load_cli()
    database = tmp_path / "synthetic.duckdb"
    database.touch()
    payload = _payload()
    monkeypatch.setattr(cli, "verify_database", lambda *args: "b" * 64)
    monkeypatch.setattr(cli, "RUN_ID", "private-run-id")
    monkeypatch.setattr(cli, "audit_measure_coverage", lambda path: {})
    monkeypatch.setattr(cli, "load_measure_explorer", lambda path, *, ccn: {})
    monkeypatch.setattr(cli, "load_measure_deterioration_policy", lambda: {})
    monkeypatch.setattr(cli, "build_synthesis_payload", lambda *args: payload)
    draft = _valid_draft(payload)
    monkeypatch.setattr(cli, "local_draft", lambda value: draft)
    for phrase in ("Physical restraints", "Above the national average", "Caused by staffing"):
        draft["closing_note"] = phrase
        with pytest.raises(briefing_drafting.BriefingDraftError):
            cli.generate_briefing(database, output_path=tmp_path / "draft.md")
        assert list(tmp_path.iterdir()) == [database]


def test_stdout_failure_removes_audit(tmp_path):
    from unittest.mock import Mock

    from snf_quality_intelligence.briefing_provenance import write_pair

    audit = tmp_path / "stdout.json"
    payload = _payload()
    stream = Mock()
    stream.write.return_value = 1
    with pytest.raises(OSError, match="stdout"):
        write_pair(
            None, audit, b"draft", payload=payload, draft=_valid_draft(payload),
            model=None, before="b" * 64, after="b" * 64, stdout=stream,
        )
    assert not audit.exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [("read_only", False), ("validation_status", "failed"), ("source_tables_unchanged", 1)],
)
def test_invalid_source_checks(field, value):
    cli = _load_cli()
    payload = _payload()
    payload["source_snapshot"][field] = value
    with pytest.raises(ValueError):
        cli.validate_source(payload, "525554", "private-run-id", "b" * 64)


def test_noncomparable_benchmark_delta_rejected():
    payload = _payload()
    comparison = payload["measures"][0]["comparisons"][0]
    comparison.update(
        status="comparison_withheld", previous_score=None, current_score=None,
        source_change=None, benchmark_delta="2.3",
    )
    with pytest.raises(briefing_drafting.BriefingDraftError):
        briefing_drafting.render_briefing_markdown(payload, briefing_drafting.local_draft(payload))


def test_suppressed_identities_blocked_before_projection_render_and_client(monkeypatch):
    from unittest.mock import Mock

    from snf_quality_intelligence.measure_eligibility import load_measure_deterioration_policy

    client = Mock()
    monkeypatch.setattr(briefing_drafting, "_create_openai_client", client)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    blocked = [
        row for row in load_measure_deterioration_policy()["measures"]
        if row["forecast_disposition"] == "suppressed"
    ]
    assert len(blocked) == 4
    for row in blocked:
        payload = _payload()
        identity = payload["measures"][0]["identity"]
        identity.update(
            source_family=row["source_family"],
            measure_code=row["measure_code"],
            resident_type=row["resident_type"],
            label=row["measure_label"],
        )
        draft = briefing_drafting.local_draft(payload)
        assert draft["payload_sha256"] == compute_payload_sha256(payload)
        with pytest.raises(briefing_drafting.BriefingDraftError, match="policy"):
            briefing_drafting.render_briefing_markdown(payload, draft)
        with pytest.raises(briefing_drafting.BriefingDraftError, match="policy"):
            _provider_projection(payload)
        with pytest.raises(briefing_drafting.BriefingDraftError, match="policy"):
            briefing_drafting.draft_briefing(payload)
    client.assert_not_called()


@pytest.mark.parametrize(
    "change",
    [
        {"measure_code": "999", "label": "Measure 999"},
        {"source_family": "claims"},
        {"resident_type": "Short Stay"},
        {"label": "Percentage of long stay residents who were physically restrained"},
        {"label": "Falls with major injury"},
        {"label": "Measure 409"},
    ],
)
def test_unknown_or_conflicting_identity_rejected(change):
    payload = _payload()
    payload["measures"][0]["identity"].update(change)
    draft = briefing_drafting.local_draft(payload)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="policy"):
        briefing_drafting.render_briefing_markdown(payload, draft)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="policy"):
        _provider_projection(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [("previous_score", "NaN"), ("current_score", "Infinity"), ("source_change", "about two")],
)
def test_digest_bound_invalid_comparison_never_projected_or_rendered(field, value):
    payload = _payload()
    payload["measures"][0]["comparisons"][0][field] = value
    draft = briefing_drafting.local_draft(payload)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="finite"):
        briefing_drafting.render_briefing_markdown(payload, draft)
    with pytest.raises(briefing_drafting.BriefingDraftError, match="finite"):
        _provider_projection(payload)


def test_policy_label_accepted_by_projection_and_renderer():
    from snf_quality_intelligence.measure_eligibility import load_measure_deterioration_policy

    payload = _payload()
    identity = payload["measures"][0]["identity"]
    row = next(
        row for row in load_measure_deterioration_policy()["measures"]
        if row["measure_code"] == identity["measure_code"]
    )
    identity["label"] = row["measure_label"]
    assert _provider_projection(payload)["measures"][0]["identity"] == identity
    assert row["measure_label"] in briefing_drafting.render_briefing_markdown(
        payload, briefing_drafting.local_draft(payload)
    )
