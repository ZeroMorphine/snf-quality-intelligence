from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

_PAYLOAD_SCHEMA_VERSION = "1.0"
_DRAFT_SCHEMA_VERSION = "1.0"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ROOT_FIELDS = {
    "schema_version",
    "payload_sha256",
    "title",
    "executive_summary",
    "measure_sections",
    "closing_note",
}
_SECTION_FIELDS = {
    "measure_key",
    "observation_refs",
    "comparison_refs",
    "wording",
}
_MEASURE_KEY_FIELDS = {"source_family", "measure_code", "resident_type"}
_OBSERVATION_REF_FIELDS = {"grain", "period_label"}
_COMPARISON_REF_FIELDS = {"grain"}

_CAUSAL_LANGUAGE = re.compile(
    r"\b(?:cause|caused|causes|causal)\b|"
    r"\b(?:because of|due to|resulted in|resulted from|driven by|leads? to)\b",
    re.IGNORECASE,
)
_COMPLIANCE_LANGUAGE = re.compile(
    r"\b(?:compliance|compliant|noncompliant|violation|violations)\b|"
    r"\b(?:cms|regulatory) requirements?\b",
    re.IGNORECASE,
)
_PRESCRIPTIVE_LANGUAGE = re.compile(
    r"\b(?:should|must|recommend\w*|intervention\w*|treatment|treat|"
    r"clinical action|notify|escalate|implement)\b",
    re.IGNORECASE,
)
_COMPLETE_DATA_LANGUAGE = re.compile(
    r"\b(?:complete data|complete coverage|all values are available|"
    r"all data are available|all observations are present|no missing data|"
    r"nothing is missing)\b",
    re.IGNORECASE,
)
_MISSING_DATA_LANGUAGE = re.compile(
    r"\b(?:missing data|data are missing|unavailable values|incomplete data|"
    r"incomplete coverage|unresolved observations)\b",
    re.IGNORECASE,
)
_NUMBER_WORD = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion)"
)
_WRITTEN_NUMERIC_CLAIM = re.compile(
    rf"\b{_NUMBER_WORD}(?:[\s-]+(?:and[\s-]+)?{_NUMBER_WORD})*\s+"
    r"(?:percent(?:age)?(?:\s+points?)?|points?|quarters?|years?|months?|weeks?|"
    r"days?|observations?|measures?|periods?|facilities?|residents?|scores?|"
    r"cases?|rates?|times?)\b",
    re.IGNORECASE,
)


def compute_payload_sha256(payload: Mapping[str, Any]) -> str:
    """Return the SHA-256 digest of canonical JSON for a synthesis payload."""
    if not isinstance(payload, Mapping):
        raise ValueError("Payload must be a mapping")

    try:
        serialized = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Payload must contain only finite JSON-compatible values") from exc

    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _require_mapping(value: Any, *, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be a mapping")
    return value


def _require_list(value: Any, *, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list")
    return value


def _require_text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be non-empty text")
    return value.strip()


def _require_exact_keys(
    value: Mapping[str, Any],
    expected: set[str],
    *,
    label: str,
) -> None:
    actual = set(value)
    if actual != expected:
        unexpected = sorted(actual - expected, key=str)
        missing = sorted(expected - actual, key=str)
        detail = []
        if unexpected:
            detail.append(f"unexpected keys: {', '.join(map(str, unexpected))}")
        if missing:
            detail.append(f"missing keys: {', '.join(map(str, missing))}")
        raise ValueError(f"{label} has invalid fields ({'; '.join(detail)})")


def _require_finite_decimal(value: Any, *, label: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a finite decimal string")
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"{label} must be a finite decimal string") from exc
    if not number.is_finite():
        raise ValueError(f"{label} must be finite")


def _measure_key(value: Any, *, label: str) -> tuple[str, str, str]:
    key = _require_mapping(value, label=label)
    _require_exact_keys(key, _MEASURE_KEY_FIELDS, label=label)
    return (
        _require_text(key.get("source_family"), label=f"{label}.source_family"),
        _require_text(key.get("measure_code"), label=f"{label}.measure_code"),
        _require_text(key.get("resident_type"), label=f"{label}.resident_type"),
    )


def _coverage_has_missingness(coverage_value: Any, *, label: str) -> bool:
    coverage = _require_mapping(coverage_value, label=label)
    observation_count = coverage.get("observation_count")
    if (
        isinstance(observation_count, bool)
        or not isinstance(observation_count, int)
        or observation_count < 0
    ):
        raise ValueError(f"{label}.observation_count must be a non-negative integer")

    coverage_state = coverage.get("state")
    if (
        not isinstance(coverage_state, str)
        or coverage_state not in {"observations_present", "no_observations"}
    ):
        raise ValueError(f"{label} has an unsupported coverage state")
    if (coverage_state == "no_observations") != (observation_count == 0):
        raise ValueError(f"{label} coverage state and counts do not reconcile")

    distributions = {}
    for field in ("by_grain", "by_resolution_status", "by_value_state"):
        counts = _require_mapping(coverage.get(field), label=f"{label}.{field}")
        total = 0
        for state, count in counts.items():
            if (
                not isinstance(state, str)
                or isinstance(count, bool)
                or not isinstance(count, int)
                or count < 0
            ):
                raise ValueError(f"{label}.{field} must contain non-negative integer counts")
            total += count
        if total != observation_count:
            raise ValueError(f"{label} coverage counts do not reconcile")
        distributions[field] = counts

    if coverage_state == "no_observations":
        return True

    return any(
        count > 0 and state != complete_state
        for field, complete_state in (
            ("by_value_state", "present"),
            ("by_resolution_status", "resolved"),
        )
        for state, count in distributions[field].items()
    )


def _validate_wording(
    value: Any,
    *,
    label: str,
    has_missingness: bool,
) -> None:
    wording = _require_text(value, label=label)
    if re.search(r"\d", wording) or _WRITTEN_NUMERIC_CLAIM.search(wording):
        raise ValueError(
            f"{label} must not contain numeric claims; values are payload-derived"
        )
    if _CAUSAL_LANGUAGE.search(wording):
        raise ValueError(f"{label} contains prohibited causal language")
    if _COMPLIANCE_LANGUAGE.search(wording):
        raise ValueError(f"{label} contains prohibited compliance language")
    if _PRESCRIPTIVE_LANGUAGE.search(wording):
        raise ValueError(f"{label} contains prohibited prescriptive language")
    if has_missingness and _COMPLETE_DATA_LANGUAGE.search(wording):
        raise ValueError(f"{label} contradicts payload missingness")
    if not has_missingness and _MISSING_DATA_LANGUAGE.search(wording):
        raise ValueError(f"{label} contradicts payload missingness")


def _validated_measures(payload: Mapping[str, Any]) -> dict[
    tuple[str, str, str], Mapping[str, Any]
]:
    if payload.get("payload_type") != "facility_measure_synthesis":
        raise ValueError("Payload type is not facility_measure_synthesis")
    if payload.get("schema_version") != _PAYLOAD_SCHEMA_VERSION:
        raise ValueError("Unsupported synthesis payload schema version")

    measures = _require_list(payload.get("measures"), label="payload.measures")
    included_measure_count = payload.get("included_measure_count")
    if (
        isinstance(included_measure_count, bool)
        or not isinstance(included_measure_count, int)
        or included_measure_count != len(measures)
    ):
        raise ValueError("Payload included measure count does not reconcile")

    by_key: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    observation_total = 0
    for index, raw_measure in enumerate(measures):
        measure = _require_mapping(raw_measure, label=f"payload.measures[{index}]")
        identity = _require_mapping(
            measure.get("identity"),
            label=f"payload.measures[{index}].identity",
        )
        key = (
            _require_text(identity.get("source_family"), label="measure.source_family"),
            _require_text(identity.get("measure_code"), label="measure.measure_code"),
            _require_text(identity.get("resident_type"), label="measure.resident_type"),
        )
        if key in by_key:
            raise ValueError(f"Payload contains duplicate measure key: {key}")

        observations = _require_list(
            measure.get("observations"),
            label=f"payload.measures[{index}].observations",
        )
        _require_list(measure.get("comparisons"), label=f"payload.measures[{index}].comparisons")
        coverage = _require_mapping(
            measure.get("coverage"),
            label=f"payload.measures[{index}].coverage",
        )
        _coverage_has_missingness(coverage, label=f"payload.measures[{index}].coverage")
        coverage_count = coverage.get("observation_count")
        if (
            isinstance(coverage_count, bool)
            or not isinstance(coverage_count, int)
            or coverage_count != len(observations)
        ):
            raise ValueError(f"Measure {key} observation count does not match coverage")
        observation_total += len(observations)
        by_key[key] = measure

    included_observation_count = payload.get("included_observation_count")
    if (
        isinstance(included_observation_count, bool)
        or not isinstance(included_observation_count, int)
        or included_observation_count != observation_total
    ):
        raise ValueError("Payload included observation count does not reconcile")
    return by_key


def _validate_citation_lineage(observation: Mapping[str, Any], *, label: str) -> None:
    lineage = _require_mapping(
        observation.get("source_lineage"),
        label=f"{label}.source_lineage",
    )
    vintages = _require_list(
        lineage.get("source_vintages"),
        label=f"{label}.source_lineage.source_vintages",
    )
    hashes = _require_list(
        lineage.get("archive_hashes"),
        label=f"{label}.source_lineage.archive_hashes",
    )
    source_files = _require_list(
        lineage.get("source_files"),
        label=f"{label}.source_lineage.source_files",
    )
    row_numbers = _require_list(
        lineage.get("source_row_numbers"),
        label=f"{label}.source_lineage.source_row_numbers",
    )

    if not vintages or not hashes or not source_files or not row_numbers:
        raise ValueError(f"{label} has incomplete source lineage for citation")
    if any(not isinstance(vintage, str) or not vintage.strip() for vintage in vintages):
        raise ValueError(f"{label} has invalid source vintage lineage")
    if any(not isinstance(digest, str) or _SHA256.fullmatch(digest) is None for digest in hashes):
        raise ValueError(f"{label} has invalid archive hash lineage")
    for source_file in source_files:
        if not isinstance(source_file, str) or not source_file.strip():
            raise ValueError(f"{label} has invalid source-file lineage")
        posix_path = PurePosixPath(source_file)
        windows_path = PureWindowsPath(source_file)
        parts = set(posix_path.parts) | set(windows_path.parts)
        if (
            posix_path.is_absolute()
            or windows_path.is_absolute()
            or bool(windows_path.drive)
            or ".." in parts
        ):
            raise ValueError(f"{label} has an unsafe source-file path")

    valid_vintages = set(vintages)
    valid_source_files = set(source_files)
    for row in row_numbers:
        row_ref = _require_mapping(row, label=f"{label}.source_row_numbers[]")
        if set(row_ref) != {"filename", "vintage", "row_number"}:
            raise ValueError(f"{label} has invalid source row-number lineage")
        filename = row_ref.get("filename")
        row_vintage = row_ref.get("vintage")
        row_number = row_ref.get("row_number")
        if not isinstance(filename, str) or filename not in valid_source_files:
            raise ValueError(f"{label} has invalid source row-number filename lineage")
        if (
            not isinstance(row_vintage, str)
            or row_vintage not in valid_vintages
            or isinstance(row_number, bool)
            or not isinstance(row_number, int)
            or row_number < 1
        ):
            raise ValueError(f"{label} has invalid source row-number lineage")


def _resolve_observation(
    measure: Mapping[str, Any],
    *,
    grain: str,
    period_label: str,
    label: str,
) -> None:
    observations = measure["observations"]
    matches = []
    for raw_observation in observations:
        observation = _require_mapping(raw_observation, label=f"{label}.payload_observation")
        period = _require_mapping(observation.get("period"), label=f"{label}.period")
        if (
            observation.get("grain") == grain
            and period.get("label") == period_label
        ):
            matches.append(observation)

    if len(matches) != 1:
        raise ValueError(f"{label} is an unknown or ambiguous observation reference")
    observation = matches[0]
    _validate_citation_lineage(observation, label=label)
    quality = _require_mapping(observation.get("quality"), label=f"{label}.quality")
    value = _require_mapping(observation.get("value"), label=f"{label}.value")
    if quality.get("resolution_status") == "resolved" and quality.get("value_state") == "present":
        if value.get("display_status") != "displayable" or value.get("decimal") is None:
            raise ValueError(f"{label} has inconsistent displayable-value state")
        _require_finite_decimal(value.get("decimal"), label=f"{label}.value.decimal")
    elif value.get("display_status") != "not_displayable" or value.get("decimal") is not None:
        raise ValueError(f"{label} has inconsistent missing-value state")


def _resolve_comparison(
    measure: Mapping[str, Any],
    *,
    grain: str,
    label: str,
) -> Mapping[str, Any]:
    comparisons = []
    for index, raw_comparison in enumerate(measure["comparisons"]):
        comparison = _require_mapping(
            raw_comparison,
            label=f"{label}.payload_comparisons[{index}]",
        )
        comparison_grain = _require_text(
            comparison.get("grain"),
            label=f"{label}.payload_comparison.grain",
        )
        status = comparison.get("status")
        if (
            not isinstance(status, str)
            or status not in {"comparison_available", "comparison_withheld", "context_only"}
        ):
            raise ValueError(f"{label} payload contains an unsupported comparison status")

        numeric_fields = ("previous_score", "current_score", "source_change")
        for field in numeric_fields:
            value = comparison.get(field)
            if value is not None:
                _require_finite_decimal(value, label=f"{label}.comparison.{field}")

        if status == "comparison_available":
            if any(comparison.get(field) is None for field in numeric_fields):
                raise ValueError(
                    f"{label} available comparison is missing finite numeric values"
                )
        elif any(comparison.get(field) is not None for field in numeric_fields):
            raise ValueError(f"{label} withheld comparison contains numeric values")

        if comparison_grain == grain:
            comparisons.append(comparison)

    if len(comparisons) != 1:
        raise ValueError(f"{label} is an unknown or ambiguous comparison reference")

    comparison = comparisons[0]
    if comparison.get("status") != "comparison_available":
        raise ValueError(f"{label} comparison is not available")
    return comparison


def validate_briefing_draft(
    payload: Mapping[str, Any],
    draft: Mapping[str, Any],
) -> None:
    """Reject a briefing draft that cannot be grounded in its synthesis payload."""
    payload_measures = _validated_measures(
        _require_mapping(payload, label="payload")
    )
    draft = _require_mapping(draft, label="draft")
    _require_exact_keys(draft, _ROOT_FIELDS, label="draft")
    if draft.get("schema_version") != _DRAFT_SCHEMA_VERSION:
        raise ValueError("Unsupported briefing draft schema version")

    expected_digest = compute_payload_sha256(payload)
    supplied_digest = _require_text(draft.get("payload_sha256"), label="draft.payload_sha256")
    if _SHA256.fullmatch(supplied_digest) is None or supplied_digest != expected_digest:
        raise ValueError("Briefing payload digest does not match the supplied payload")

    has_any_missingness = any(
        _coverage_has_missingness(
            measure.get("coverage"),
            label="payload measure coverage",
        )
        for measure in payload_measures.values()
    )
    _validate_wording(
        draft.get("title"),
        label="draft.title",
        has_missingness=has_any_missingness,
    )
    _validate_wording(
        draft.get("executive_summary"),
        label="draft.executive_summary",
        has_missingness=has_any_missingness,
    )
    _validate_wording(
        draft.get("closing_note"),
        label="draft.closing_note",
        has_missingness=has_any_missingness,
    )

    sections = _require_list(draft.get("measure_sections"), label="draft.measure_sections")
    if not sections:
        raise ValueError("Briefing draft must contain at least one measure section")

    used_measure_keys: set[tuple[str, str, str]] = set()
    for index, raw_section in enumerate(sections):
        section_label = f"draft.measure_sections[{index}]"
        section = _require_mapping(raw_section, label=section_label)
        _require_exact_keys(section, _SECTION_FIELDS, label=section_label)
        key = _measure_key(section.get("measure_key"), label=f"{section_label}.measure_key")
        if key in used_measure_keys:
            raise ValueError(f"Briefing contains duplicate measure section: {key}")
        used_measure_keys.add(key)

        measure = payload_measures.get(key)
        if measure is None:
            raise ValueError(
                f"{section_label} measure reference is absent from the synthesis payload"
            )

        coverage = measure.get("coverage")
        has_missingness = _coverage_has_missingness(
            coverage,
            label=f"{section_label}.coverage",
        )
        observations = _require_list(
            section.get("observation_refs"),
            label=f"{section_label}.observation_refs",
        )
        available_observations = _require_list(
            measure.get("observations"),
            label=f"{section_label}.payload_observations",
        )
        if not observations and available_observations:
            raise ValueError(f"{section_label} must reference its observations")
        if observations and not available_observations:
            raise ValueError(f"{section_label} cannot reference absent observations")

        resolved_observation_refs: set[tuple[str, str]] = set()
        for ref_index, raw_ref in enumerate(observations):
            ref_label = f"{section_label}.observation_refs[{ref_index}]"
            ref = _require_mapping(raw_ref, label=ref_label)
            _require_exact_keys(ref, _OBSERVATION_REF_FIELDS, label=ref_label)
            grain = _require_text(ref.get("grain"), label=f"{ref_label}.grain")
            period_label = _require_text(
                ref.get("period_label"),
                label=f"{ref_label}.period_label",
            )
            ref_key = (grain, period_label)
            if ref_key in resolved_observation_refs:
                raise ValueError(
                    f"{section_label} has duplicate observation reference: {ref_key}"
                )
            _resolve_observation(
                measure,
                grain=grain,
                period_label=period_label,
                label=ref_label,
            )
            resolved_observation_refs.add(ref_key)

        comparisons = _require_list(
            section.get("comparison_refs"),
            label=f"{section_label}.comparison_refs",
        )
        used_comparison_grains: set[str] = set()
        for ref_index, raw_ref in enumerate(comparisons):
            ref_label = f"{section_label}.comparison_refs[{ref_index}]"
            ref = _require_mapping(raw_ref, label=ref_label)
            _require_exact_keys(ref, _COMPARISON_REF_FIELDS, label=ref_label)
            grain = _require_text(ref.get("grain"), label=f"{ref_label}.grain")
            if grain in used_comparison_grains:
                raise ValueError(f"{section_label} has duplicate comparison reference: {grain}")
            used_comparison_grains.add(grain)
            comparison = _resolve_comparison(measure, grain=grain, label=ref_label)
            for period_field in ("previous_period", "current_period"):
                period_label = comparison.get(period_field)
                if (
                    not isinstance(period_label, str)
                    or (grain, period_label) not in resolved_observation_refs
                ):
                    raise ValueError(
                        f"{ref_label} comparison periods must have cited observation references"
                    )

        _validate_wording(
            section.get("wording"),
            label=f"{section_label}.wording",
            has_missingness=has_missingness,
        )
