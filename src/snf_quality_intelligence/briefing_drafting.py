from __future__ import annotations

import html
import re
from collections.abc import Mapping
from typing import Any

from .briefing_publication import (
    compute_payload_sha256,
    validate_briefing_draft,
)

_RANKING_LANGUAGE = re.compile(
    r"\b(?:rank(?:ed|ing)?|priorit(?:y|ies|ize|ized|izing|ization)|"
    r"highest|lowest|best|worst|better|worse|strongest|weakest|"
    r"superior|inferior|largest|smallest|top(?:[- ]performing)?|bottom(?:[- ]performing)?|"
    r"outperform\w*|underperform\w*|leading|lagging|"
    r"more concerning|less concerning|most concerning|least concerning)\b",
    re.IGNORECASE,
)


class BriefingDraftError(ValueError):
    """A local briefing draft cannot be validated against its source payload."""


def _require_complete_draft_coverage(
    payload: Mapping[str, Any],
    draft: Mapping[str, Any],
) -> None:
    expected_measures = {
        (
            measure["identity"]["source_family"],
            measure["identity"]["measure_code"],
            measure["identity"]["resident_type"],
        )
        for measure in payload["measures"]
    }
    sections = draft["measure_sections"]
    actual_measures = {
        (
            section["measure_key"]["source_family"],
            section["measure_key"]["measure_code"],
            section["measure_key"]["resident_type"],
        )
        for section in sections
    }
    if len(sections) != len(expected_measures) or actual_measures != expected_measures:
        raise BriefingDraftError(
            "Local briefing must contain exactly one section for every included measure"
        )

    measures_by_key = {
        (
            measure["identity"]["source_family"],
            measure["identity"]["measure_code"],
            measure["identity"]["resident_type"],
        ): measure
        for measure in payload["measures"]
    }
    for section in sections:
        key = (
            section["measure_key"]["source_family"],
            section["measure_key"]["measure_code"],
            section["measure_key"]["resident_type"],
        )
        measure = measures_by_key[key]
        expected_observations = {
            (item["grain"], item["period"]["label"])
            for item in measure["observations"]
        }
        actual_observations = {
            (item["grain"], item["period_label"])
            for item in section["observation_refs"]
        }
        if (
            len(section["observation_refs"]) != len(expected_observations)
            or actual_observations != expected_observations
        ):
            raise BriefingDraftError(
                "Local briefing must include every observation reference for each measure"
            )

        expected_comparisons = {
            item["grain"]
            for item in measure["comparisons"]
            if item["status"] == "comparison_available"
        }
        actual_comparisons = {
            item["grain"] for item in section["comparison_refs"]
        }
        if (
            len(section["comparison_refs"]) != len(expected_comparisons)
            or actual_comparisons != expected_comparisons
        ):
            raise BriefingDraftError(
                "Local briefing must include every available comparison reference"
            )


def _require_nonranking_prose(draft: Mapping[str, Any]) -> None:
    wording_fields = [
        ("title", draft["title"]),
        ("executive_summary", draft["executive_summary"]),
        ("closing_note", draft["closing_note"]),
    ]
    wording_fields.extend(
        (f"measure_sections[{index}].wording", section["wording"])
        for index, section in enumerate(draft["measure_sections"])
    )
    for label, wording in wording_fields:
        if _RANKING_LANGUAGE.search(wording):
            raise BriefingDraftError(
                f"Local template contains ranking or prioritization language in {label}"
            )


def draft_briefing(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Build a deterministic, wording-only draft from the validated local payload."""
    sections = []
    for measure in payload["measures"]:
        identity = measure["identity"]
        sections.append(
            {
                "measure_key": {
                    "source_family": identity["source_family"],
                    "measure_code": identity["measure_code"],
                    "resident_type": identity["resident_type"],
                },
                "observation_refs": [
                    {
                        "grain": observation["grain"],
                        "period_label": observation["period"]["label"],
                    }
                    for observation in measure["observations"]
                ],
                "comparison_refs": [
                    {"grain": comparison["grain"]}
                    for comparison in measure["comparisons"]
                    if comparison["status"] == "comparison_available"
                ],
                "wording": (
                    "This section presents the source-reported observations and any "
                    "comparison supported by the available source periods. Reporting "
                    "windows, specification context, data-quality states, and stated "
                    "limitations are presented below for interpretation."
                ),
            }
        )

    draft = {
        "schema_version": "1.0",
        "payload_sha256": compute_payload_sha256(payload),
        "title": "Facility Quality Measures: Leadership Review",
        "executive_summary": (
            "This briefing organizes verified, non-suppressed facility-level observations "
            "by measure and reporting period. Values, units, comparison statuses, "
            "specification details, and source references are reproduced from the validated "
            "synthesis payload. Each measure is presented separately; an unavailable "
            "comparison is not treated as evidence of stability."
        ),
        "measure_sections": sections,
        "closing_note": (
            "Use this briefing alongside the original source records and facility context. "
            "It is descriptive decision support for human review, not a forecast or an "
            "operational instruction."
        ),
    }

    try:
        validate_briefing_draft(payload, draft)
        _require_complete_draft_coverage(payload, draft)
        _require_nonranking_prose(draft)
    except (TypeError, ValueError, KeyError) as exc:
        raise BriefingDraftError(
            f"Local briefing draft failed publication validation: {exc}"
        ) from exc
    return draft


def _aggregate_limitations(payload: Mapping[str, Any]) -> list[str]:
    """Collect root-level and genuinely shared measure limitations in stable order."""
    limitations: list[str] = []
    root_limitations = payload.get("limitations", [])
    if not isinstance(root_limitations, list):
        raise BriefingDraftError("Payload limitations must be a list")
    for limitation in root_limitations:
        if not isinstance(limitation, str) or not limitation.strip():
            raise BriefingDraftError("Payload limitations must contain non-empty text")
        if limitation not in limitations:
            limitations.append(limitation)

    measure_limitations: list[list[str]] = []
    for measure in payload["measures"]:
        items = measure["limitations"]
        if not isinstance(items, list) or any(
            not isinstance(item, str) or not item.strip()
            for item in items
        ):
            raise BriefingDraftError(
                "Measure limitations must be a list of non-empty text values"
            )
        measure_limitations.append(items)

    if measure_limitations:
        shared = set(measure_limitations[0]).intersection(
            *(set(items) for items in measure_limitations[1:])
        )
        for limitation in measure_limitations[0]:
            if limitation in shared and limitation not in limitations:
                limitations.append(limitation)
    return limitations


def _safe_prose(value: str) -> str:
    """Keep generated text plain and safe inside the Markdown artifact."""
    text = " ".join(value.split())
    text = re.sub(r"(?i)\b(?:https?://|www\.)\S+", "[external link omitted]", text)
    text = html.escape(text, quote=False)
    for character, entity in (
        ("\\", "&#92;"),
        ("\x60", "&#96;"),
        ("*", "&#42;"),
        ("_", "&#95;"),
        ("[", "&#91;"),
        ("]", "&#93;"),
        ("!", "&#33;"),
        ("|", "&#124;"),
        ("#", "&#35;"),
        ("~", "&#126;"),
    ):
        text = text.replace(character, entity)
    return text

def _format_distribution(counts: Mapping[str, int]) -> str:
    return ", ".join(f"{key}: {counts[key]}" for key in sorted(counts))


def _render_source_lineage(observation: Mapping[str, Any]) -> str:
    lineage = observation["source_lineage"]
    parts = [f"vintage {vintage}" for vintage in lineage["source_vintages"]]
    parts.extend(f"archive SHA-256 {digest}" for digest in lineage["archive_hashes"])
    parts.extend(f"file {_safe_prose(path)}" for path in lineage["source_files"])
    parts.extend(
        f"row {row['row_number']} in {_safe_prose(row['filename'])} "
        f"(vintage {row['vintage']})"
        for row in lineage["source_row_numbers"]
    )
    return "; ".join(parts)


def _render_observation(observation: Mapping[str, Any]) -> list[str]:
    period = observation["period"]
    specification = observation["specification"]
    quality = observation["quality"]
    value = observation["value"]
    lines = [
        f"### {period['label']} — {observation['grain']}",
        f"- Reporting period: {period['start_date']} through {period['end_date']}.",
        (
            f"- Specification: {specification['reference']} "
            f"({specification['version']}; {specification['boundary_status']})."
        ),
        (
            f"- Data quality: resolution {quality['resolution_status']}; "
            f"value {quality['value_state']}; "
            f"quarter value state {quality['quarter_value_state'] or 'not supplied'}; "
            f"source rows contributing to this observation: {quality['occurrence_count']}; "
            f"within-publication duplicate {quality['within_publication_duplicate']}; "
            f"cross-publication conflict {quality['has_cross_publication_conflict']}."
        ),
    ]
    if value["display_status"] == "displayable" and value["decimal"] is not None:
        lines.append(
            f"- Source-reported value: {value['decimal']} {value['unit']} "
            f"(basis: {value['basis']})."
        )
    else:
        lines.append(
            f"- Source-reported value: not displayable ({value['display_status']})."
        )
    if quality["source_footnote"]:
        lines.append(f"- Source footnote: {quality['source_footnote']}.")
    if observation["overlapping_period_labels"]:
        overlaps = ", ".join(observation["overlapping_period_labels"])
        lines.append(f"- Overlapping reporting periods: {overlaps}.")
    lines.append(f"- Source lineage: {_render_source_lineage(observation)}.")
    return lines


def _render_comparison(comparison: Mapping[str, Any]) -> list[str]:
    lines = [f"### Comparison — {comparison['grain']}"]
    lines.append(f"- Status: {comparison['status']}.")
    if comparison["status"] == "comparison_available":
        lines.append(
            f"- Periods: {comparison['previous_period']} to "
            f"{comparison['current_period']}."
        )
        lines.append(
            f"- Source values: {comparison['previous_score']} to "
            f"{comparison['current_score']}."
        )
        lines.append(
            f"- Source-reported change: {comparison['source_change']} "
            f"{comparison['change_unit']}."
        )
        if comparison["direction_basis"]:
            lines.append(f"- Direction basis: {comparison['direction_basis']}")
    else:
        lines.append(f"- Context: {comparison['message']}")
    if comparison["limitation"]:
        lines.append(f"- Limitation: {comparison['limitation']}")
    return lines


def render_briefing_markdown(
    payload: Mapping[str, Any],
    draft: Mapping[str, Any],
) -> str:
    """Render a local briefing using payload facts and lineage, never model-authored facts."""
    try:
        validate_briefing_draft(payload, draft)
        _require_complete_draft_coverage(payload, draft)
        _require_nonranking_prose(draft)
    except (TypeError, ValueError, KeyError) as exc:
        raise BriefingDraftError(
            f"Briefing draft failed publication validation: {exc}"
        ) from exc

    sections = {
        (
            section["measure_key"]["source_family"],
            section["measure_key"]["measure_code"],
            section["measure_key"]["resident_type"],
        ): section
        for section in draft["measure_sections"]
    }
    overall_limitations = _aggregate_limitations(payload)
    overall_limitation_set = set(overall_limitations)
    lines = [
        f"# {_safe_prose(draft['title'])}",
        "",
        "> **DRAFT — NOT APPROVED FOR DISTRIBUTION**",
        "",
        f"**Facility:** {payload['facility']['name']} "
        f"(CCN {payload['facility']['ccn']})",
        "",
        _safe_prose(draft["executive_summary"]),
        "",
    ]

    for measure in payload["measures"]:
        identity = measure["identity"]
        key = (
            identity["source_family"],
            identity["measure_code"],
            identity["resident_type"],
        )
        section = sections[key]
        lines.extend(
            [
                f"## {identity['label']} "
                f"({identity['source_family']} / {identity['measure_code']} — "
                f"{identity['resident_type']})",
                "",
                _safe_prose(section["wording"]),
                "",
                (
                    f"**Source-score direction:** "
                    f"{measure['source_score_direction']['value']} "
                    f"({measure['source_score_direction']['status']})."
                ),
                f"**Direction basis:** {measure['source_score_direction']['basis']}",
                "",
                (
                    f"**Coverage:** {measure['coverage']['state']}; "
                    f"{measure['coverage']['observation_count']} observations."
                ),
                (
                    f"- By grain: "
                    f"{_format_distribution(measure['coverage']['by_grain'])}"
                ),
                (
                    f"- By resolution: "
                    f"{_format_distribution(measure['coverage']['by_resolution_status'])}"
                ),
                (
                    f"- By value state: "
                    f"{_format_distribution(measure['coverage']['by_value_state'])}"
                ),
                "",
                "### Observations",
                "",
            ]
        )
        for observation in measure["observations"]:
            lines.extend(_render_observation(observation))
            lines.append("")

        if measure["comparisons"]:
            lines.extend(["### Comparisons", ""])
            for comparison in measure["comparisons"]:
                lines.extend(_render_comparison(comparison))
                lines.append("")
        else:
            lines.extend(["No comparison records are available.", ""])

        measure_specific_limitations = [
            item for item in measure["limitations"] if item not in overall_limitation_set
        ]
        if measure_specific_limitations:
            lines.extend(["**Measure-specific limitations:**", ""])
            lines.extend(f"- {item}" for item in measure_specific_limitations)
            lines.append("")

    lines.extend(["## Overall limitations", ""])
    lines.extend(f"- {item}" for item in overall_limitations)
    lines.extend(["", _safe_prose(draft["closing_note"]), ""])
    return "\n".join(lines)
