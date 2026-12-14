from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .briefing_publication import compute_payload_sha256

BRIEFING_DRAFT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schema_version",
        "payload_sha256",
        "title",
        "executive_summary",
        "measure_sections",
        "closing_note",
    ],
    "properties": {
        "schema_version": {"type": "string", "enum": ["1.0"]},
        "payload_sha256": {"type": "string"},
        "title": {"type": "string"},
        "executive_summary": {"type": "string"},
        "measure_sections": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "measure_key",
                    "observation_refs",
                    "comparison_refs",
                    "wording",
                ],
                "properties": {
                    "measure_key": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["source_family", "measure_code", "resident_type"],
                        "properties": {
                            "source_family": {"type": "string"},
                            "measure_code": {"type": "string"},
                            "resident_type": {"type": "string"},
                        },
                    },
                    "observation_refs": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["grain", "period_label"],
                            "properties": {
                                "grain": {"type": "string"},
                                "period_label": {"type": "string"},
                            },
                        },
                    },
                    "comparison_refs": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["grain"],
                            "properties": {"grain": {"type": "string"}},
                        },
                    },
                    "wording": {"type": "string"},
                },
            },
        },
        "closing_note": {"type": "string"},
    },
}


def _provider_projection(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Build an allowlisted, facility-level view for wording-only drafting."""
    measures = []
    for measure in payload["measures"]:
        identity = measure["identity"]
        coverage = measure["coverage"]
        observations = [
            {
                "grain": observation["grain"],
                "period": {
                    "label": observation["period"]["label"],
                    "start_date": observation["period"]["start_date"],
                    "end_date": observation["period"]["end_date"],
                },
                "specification": {
                    "reference": observation["specification"]["reference"],
                    "version": observation["specification"]["version"],
                    "boundary_status": observation["specification"]["boundary_status"],
                },
                "quality": {
                    "resolution_status": observation["quality"]["resolution_status"],
                    "value_state": observation["quality"]["value_state"],
                    "quarter_value_state": observation["quality"]["quarter_value_state"],
                    "occurrence_count": observation["quality"]["occurrence_count"],
                    "within_publication_duplicate": observation["quality"][
                        "within_publication_duplicate"
                    ],
                    "has_cross_publication_conflict": observation["quality"][
                        "has_cross_publication_conflict"
                    ],
                    "source_footnote": observation["quality"]["source_footnote"],
                },
                "value": {
                    "display_status": observation["value"]["display_status"],
                    "decimal": observation["value"]["decimal"],
                    "unit": observation["value"]["unit"],
                    "basis": observation["value"]["basis"],
                },
                "overlapping_period_labels": list(
                    observation["overlapping_period_labels"]
                ),
            }
            for observation in measure["observations"]
        ]
        comparisons = [
            {
                field: comparison[field]
                for field in (
                    "grain",
                    "status",
                    "message",
                    "previous_period",
                    "current_period",
                    "previous_score",
                    "current_score",
                    "source_change",
                    "change_unit",
                    "direction_basis",
                    "limitation",
                )
            }
            for comparison in measure["comparisons"]
        ]
        measures.append(
            {
                "identity": {
                    field: identity[field]
                    for field in (
                        "source_family",
                        "measure_code",
                        "label",
                        "resident_type",
                        "value_unit",
                        "specification_reference",
                        "specification_version",
                    )
                },
                "source_score_direction": {
                    field: measure["source_score_direction"][field]
                    for field in ("status", "value", "basis")
                },
                "coverage": {
                    "state": coverage["state"],
                    "observation_count": coverage["observation_count"],
                    "by_grain": dict(coverage["by_grain"]),
                    "by_resolution_status": dict(coverage["by_resolution_status"]),
                    "by_value_state": dict(coverage["by_value_state"]),
                },
                "observations": observations,
                "comparisons": comparisons,
                "limitations": list(measure["limitations"]),
            }
        )

    return {
        "facility": {
            "ccn": payload["facility"]["ccn"],
            "name": payload["facility"]["name"],
        },
        "payload_sha256": compute_payload_sha256(payload),
        "measures": measures,
        "limitations": list(payload["limitations"]),
    }
