from __future__ import annotations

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
                                {"vintage": "2026-08-26", "row_number": 2}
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
                                {"vintage": "2026-08-26", "row_number": 3}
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
    assert projection["limitations"] == payload["limitations"]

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
