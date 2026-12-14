from __future__ import annotations

import hashlib
import json

import pytest

from snf_quality_intelligence.briefing_publication import (
    compute_payload_sha256,
    validate_briefing_draft,
)

ARCHIVE_SHA = "a" * 64
PAYLOAD_SCHEMA = "1.0"


def _observation(
    *,
    period: str,
    score: str | None,
    value_state: str = "present",
    row_number: int = 2,
) -> dict[str, object]:
    return {
        "grain": "mds_quarter",
        "period": {
            "label": period,
            "start_date": "2025-10-01" if period == "2025Q4" else "2026-01-01",
            "end_date": "2025-12-31" if period == "2025Q4" else "2026-03-31",
        },
        "specification": {
            "reference": "N401.01",
            "version": "V18",
            "segment": "N401.01|V18",
            "boundary_status": "after",
        },
        "quality": {
            "resolution_status": "resolved",
            "value_state": value_state,
            "quarter_value_state": value_state,
            "occurrence_count": 1,
            "within_publication_duplicate": False,
            "has_cross_publication_conflict": False,
            "source_footnote": None,
        },
        "value": {
            "display_status": "displayable" if value_state == "present" else "not_displayable",
            "decimal": score if value_state == "present" else None,
            "unit": "percentage",
            "basis": "source_score",
        },
        "source_lineage": {
            "version_ids": [f"version-{period}"],
            "source_vintages": ["2026-08-26"],
            "archive_hashes": [ARCHIVE_SHA],
            "source_files": ["mds/2026-08-26.csv"],
            "source_row_numbers": [
                {
                    "filename": "mds/2026-08-26.csv",
                    "vintage": "2026-08-26",
                    "row_number": row_number,
                }
            ],
        },
        "overlapping_period_labels": [],
    }


def _payload() -> dict[str, object]:
    observations = [
        _observation(period="2025Q4", score="10.0", row_number=2),
        _observation(period="2026Q1", score="12.3", row_number=3),
    ]
    return {
        "schema_version": PAYLOAD_SCHEMA,
        "payload_type": "facility_measure_synthesis",
        "facility": {"ccn": "525554", "name": "Bethel Home — Miravida Living"},
        "source_snapshot": {
            "task_0014_run_id": "task-0014-run",
            "processed_at_utc": "2026-12-12T18:46:52.440074+00:00",
            "validation_status": "passed",
            "read_only": True,
            "source_tables_unchanged": True,
            "accepted_derivative_sha256": "b" * 64,
            "upstream_source_sha256": ARCHIVE_SHA,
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
                    "by_grain_detail": {
                        "mds_quarter": {
                            "observation_count": 2,
                            "resolved_count": 2,
                            "displayable_value_count": 2,
                            "footnoted_observation_count": 0,
                            "specification_boundary_crossing_count": 0,
                        }
                    },
                },
                "observations": observations,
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
                    },
                    {
                        "grain": "claims_reporting_period",
                        "status": "context_only",
                        "message": "Claims reporting periods are context only.",
                        "previous_period": None,
                        "current_period": None,
                        "previous_score": None,
                        "current_score": None,
                        "source_change": None,
                        "change_unit": None,
                        "direction_basis": None,
                        "limitation": "Overlapping reporting periods are not independent.",
                    },
                ],
                "limitations": ["Synthetic test fixture."],
            }
        ],
    }


def _draft(payload: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "payload_sha256": compute_payload_sha256(payload),
        "title": "QAPI quality measure briefing",
        "executive_summary": (
            "This briefing provides context for reviewing published facility-level "
            "quality measures."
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
                "wording": (
                    "The selected observations are presented with their reporting "
                    "period and source-definition context."
                ),
            }
        ],
        "closing_note": (
            "This descriptive material is intended to support human review."
        ),
    }


def test_compute_payload_sha256_uses_canonical_json() -> None:
    payload = {"z": 1, "a": {"two": 2, "one": 1}}
    expected = hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()

    assert compute_payload_sha256(payload) == expected
    assert compute_payload_sha256({"a": {"one": 1, "two": 2}, "z": 1}) == expected


def test_accepts_valid_reference_only_briefing() -> None:
    payload = _payload()

    assert validate_briefing_draft(payload, _draft(payload)) is None


def test_rejects_measure_key_absent_from_payload() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["measure_key"]["measure_code"] = "481"

    with pytest.raises(ValueError, match="measure reference"):
        validate_briefing_draft(payload, draft)


def test_rejects_unknown_observation_reference() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["observation_refs"][0]["period_label"] = "2024Q1"

    with pytest.raises(ValueError, match="observation reference"):
        validate_briefing_draft(payload, draft)


def test_rejects_duplicate_observation_references() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["observation_refs"].append(
        {"grain": "mds_quarter", "period_label": "2026Q1"}
    )

    with pytest.raises(ValueError, match="duplicate observation reference"):
        validate_briefing_draft(payload, draft)


def test_rejects_observation_reference_without_citation_lineage() -> None:
    payload = _payload()
    payload["measures"][0]["observations"][0]["source_lineage"]["source_row_numbers"] = []
    draft = _draft(payload)
    draft["measure_sections"][0]["observation_refs"] = [
        {"grain": "mds_quarter", "period_label": "2025Q4"}
    ]

    with pytest.raises(ValueError, match="source lineage"):
        validate_briefing_draft(payload, draft)



def test_rejects_row_filename_outside_source_file_lineage() -> None:
    payload = _payload()
    payload["measures"][0]["observations"][0]["source_lineage"][
        "source_row_numbers"
    ] = [
        {
            "filename": "different-source.csv",
            "vintage": "2026-08-26",
            "row_number": 2,
        }
    ]
    draft = _draft(payload)
    draft["measure_sections"][0]["observation_refs"] = [
        {"grain": "mds_quarter", "period_label": "2025Q4"}
    ]

    with pytest.raises(ValueError, match="filename"):
        validate_briefing_draft(payload, draft)


def test_rejects_non_comparable_comparison_reference() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["comparison_refs"] = [
        {"grain": "claims_reporting_period"}
    ]

    with pytest.raises(ValueError, match="comparison is not available"):
        validate_briefing_draft(payload, draft)


def test_rejects_model_authored_values_or_citations() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["score"] = "12.3"

    with pytest.raises(ValueError, match="unexpected"):
        validate_briefing_draft(payload, draft)


@pytest.mark.parametrize(
    "field",
    ["title", "executive_summary", "closing_note"],
)
def test_rejects_numeric_literals_in_authored_wording(field: str) -> None:
    payload = _payload()
    draft = _draft(payload)
    draft[field] = "The score was 12.3 percent."

    with pytest.raises(ValueError, match="numeric"):
        validate_briefing_draft(payload, draft)


@pytest.mark.parametrize(
    "wording",
    [
        "The result was caused by staffing changes.",
        "The facility is compliant with CMS requirements.",
        "Leaders should implement a clinical intervention.",
    ],
)
def test_rejects_causal_compliance_or_prescriptive_language(wording: str) -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["wording"] = wording

    with pytest.raises(ValueError, match="prohibited"):
        validate_briefing_draft(payload, draft)


def test_rejects_false_complete_data_claim_when_missingness_exists() -> None:
    payload = _payload()
    measure = payload["measures"][0]
    measure["coverage"]["by_value_state"] = {"present": 1, "missing": 1}
    measure["coverage"]["by_resolution_status"] = {"resolved": 2}
    measure["coverage"]["observation_count"] = 2
    measure["observations"][1]["quality"]["value_state"] = "missing"
    measure["observations"][1]["quality"]["quarter_value_state"] = "missing"
    measure["observations"][1]["value"]["display_status"] = "not_displayable"
    measure["observations"][1]["value"]["decimal"] = None
    draft = _draft(payload)
    draft["measure_sections"][0]["wording"] = (
        "All values are available and the measure has complete data."
    )
    draft["measure_sections"][0]["observation_refs"] = [
        {"grain": "mds_quarter", "period_label": "2025Q4"}
    ]
    draft["measure_sections"][0]["comparison_refs"] = []
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="missingness"):
        validate_briefing_draft(payload, draft)


def test_rejects_false_missing_data_claim_when_all_records_are_present() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["wording"] = "The measure has missing data."

    with pytest.raises(ValueError, match="missingness"):
        validate_briefing_draft(payload, draft)


def test_rejects_mismatched_payload_digest() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["payload_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="payload digest"):
        validate_briefing_draft(payload, draft)


def test_rejects_unexpected_draft_fields() -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["citations"] = ["invented citation"]

    with pytest.raises(ValueError, match="unexpected"):
        validate_briefing_draft(payload, draft)


def test_rejects_context_only_or_withheld_comparison_with_numbers() -> None:
    payload = _payload()
    comparison = payload["measures"][0]["comparisons"][1]
    comparison["status"] = "comparison_withheld"
    comparison["source_change"] = "2.0"
    draft = _draft(payload)
    draft["measure_sections"][0]["comparison_refs"] = [
        {"grain": "claims_reporting_period"}
    ]

    with pytest.raises(ValueError, match="comparison"):
        validate_briefing_draft(payload, draft)


def test_rejects_invalid_payload_json_values() -> None:
    payload = _payload()
    payload["unexpected_nan"] = float("nan")

    with pytest.raises(ValueError, match="JSON"):
        compute_payload_sha256(payload)



def test_rejects_unsafe_source_file_paths() -> None:
    payload = _payload()
    payload["measures"][0]["observations"][0]["source_lineage"]["source_files"] = [
        "../private.csv"
    ]
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="source-file path"):
        validate_briefing_draft(payload, draft)


def test_rejects_malformed_comparison_records_even_when_unreferenced() -> None:
    payload = _payload()
    payload["measures"][0]["comparisons"].append({"unexpected": True})
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="comparison"):
        validate_briefing_draft(payload, draft)


def test_rejects_non_finite_comparison_values() -> None:
    payload = _payload()
    payload["measures"][0]["comparisons"][0]["source_change"] = "NaN"
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="finite"):
        validate_briefing_draft(payload, draft)


def test_rejects_non_finite_observation_values() -> None:
    payload = _payload()
    payload["measures"][0]["observations"][0]["value"]["decimal"] = "Infinity"
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="finite"):
        validate_briefing_draft(payload, draft)



@pytest.mark.parametrize(
    "wording",
    [
        "The source score increased by five percentage points.",
        "The briefing covers two measures.",
    ],
)
def test_rejects_written_numeric_claims_in_authored_wording(wording: str) -> None:
    payload = _payload()
    draft = _draft(payload)
    draft["measure_sections"][0]["wording"] = wording

    with pytest.raises(ValueError, match="numeric"):
        validate_briefing_draft(payload, draft)



def test_rejects_coverage_counts_that_do_not_reconcile() -> None:
    payload = _payload()
    payload["measures"][0]["coverage"]["observation_count"] = 3
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="coverage counts"):
        validate_briefing_draft(payload, draft)



def test_rejects_non_text_coverage_state_with_value_error() -> None:
    payload = _payload()
    payload["measures"][0]["coverage"]["state"] = []
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="coverage state"):
        validate_briefing_draft(payload, draft)


def test_rejects_non_text_comparison_status_with_value_error() -> None:
    payload = _payload()
    payload["measures"][0]["comparisons"][0]["status"] = []
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="comparison status"):
        validate_briefing_draft(payload, draft)


def test_rejects_non_text_source_row_vintage_with_value_error() -> None:
    payload = _payload()
    payload["measures"][0]["observations"][0]["source_lineage"]["source_row_numbers"][0][
        "vintage"
    ] = []
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="row-number lineage"):
        validate_briefing_draft(payload, draft)



def test_rejects_payload_observation_total_that_does_not_reconcile() -> None:
    payload = _payload()
    payload["included_observation_count"] = 3
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="observation count"):
        validate_briefing_draft(payload, draft)


def test_rejects_coverage_count_that_does_not_match_observation_rows() -> None:
    payload = _payload()
    coverage = payload["measures"][0]["coverage"]
    coverage["observation_count"] = 1
    coverage["by_grain"] = {"mds_quarter": 1}
    coverage["by_resolution_status"] = {"resolved": 1}
    coverage["by_value_state"] = {"present": 1}
    draft = _draft(payload)
    draft["payload_sha256"] = compute_payload_sha256(payload)

    with pytest.raises(ValueError, match="observation count"):
        validate_briefing_draft(payload, draft)
