from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

from .measure_interpretation import build_descriptive_interpretation

TARGET_CCN = "525554"
FACILITY_NAME = "Bethel Home — Miravida Living"
PAYLOAD_SCHEMA_VERSION = "1.0"
SUPPORTED_FAMILY_GRAINS = {
    ("mds", "mds_quarter"),
    ("mds", "mds_annual_period"),
    ("mds", "mds_four_quarter_window"),
    ("claims", "claims_reporting_period"),
}
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")

_LIMITATIONS = [
    "Values and comparisons are descriptive public facility-level source data.",
    "Source-score direction is the owner-approved mapping, not a CMS star-rating interpretation.",
    "Observed movement is not a clinical threshold or statistically meaningful change.",
    "Rolling four-quarter windows and claims reporting periods are context-only and do not "
    "support period-to-period change.",
    "This payload produces no forecast, causal explanation, clinical prescription, compliance "
    "determination, or operational action.",
]


def _require_mapping(value: Any, *, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be an object")
    return value


def _require_text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _require_bool(value: Any, *, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be a boolean")
    return value


def _require_sha256(value: Any, *, label: str) -> str:
    digest = _require_text(value, label=label)
    if _SHA256.fullmatch(digest) is None:
        raise ValueError(f"{label} must be a lowercase SHA-256 digest")
    return digest


def _source_timestamp(value: Any) -> str:
    raw = _require_text(value, label="source_run.created_at_utc")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("source_run.created_at_utc must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("source_run.created_at_utc must include a timezone")
    return parsed.astimezone(UTC).isoformat()


def _canonical_key(record: Mapping[str, Any], *, label: str) -> tuple[str, str, str]:
    return (
        _require_text(record.get("source_family"), label=f"{label}.source_family"),
        _require_text(record.get("measure_code"), label=f"{label}.measure_code"),
        _require_text(record.get("resident_type"), label=f"{label}.resident_type"),
    )


def _keyed_records(
    records: Any,
    *,
    label: str,
) -> dict[tuple[str, str, str], Mapping[str, Any]]:
    if not isinstance(records, list):
        raise ValueError(f"{label} must be a list")
    indexed: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for index, raw_record in enumerate(records):
        record = _require_mapping(raw_record, label=f"{label}[{index}]")
        key = _canonical_key(record, label=f"{label}[{index}]")
        if key in indexed:
            raise ValueError(f"{label} contains duplicate measure key: {key}")
        indexed[key] = record
    return indexed


def _optional_text(value: Any, *, label: str) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValueError(f"{label} must be text or null")
    return value


def _period_date(value: Any, *, label: str) -> str | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str):
        raise ValueError(f"{label} must be an ISO-8601 date or null")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise ValueError(f"{label} must be an ISO-8601 date or null") from exc


def _decimal_text(value: Any, *, label: str) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError(f"{label} must be an exact finite decimal value")
    if not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{label} has an unsupported numeric type")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{label} is not a valid decimal value") from exc
    if not number.is_finite():
        raise ValueError(f"{label} must be finite")
    if number == 0:
        return "0"
    formatted = format(number, "f")
    return formatted.rstrip("0").rstrip(".") if "." in formatted else formatted


def _string_array(value: Any, *, label: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list of strings")
    values: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise ValueError(f"{label} must contain non-empty strings")
        values.append(item)
    return sorted(values)


def _safe_source_files(value: Any) -> list[str]:
    paths = _string_array(value, label="source file lineage")
    for source_file in paths:
        posix_path = PurePosixPath(source_file)
        windows_path = PureWindowsPath(source_file)
        parts = set(posix_path.parts) | set(windows_path.parts)
        if (
            posix_path.is_absolute()
            or windows_path.is_absolute()
            or bool(windows_path.drive)
            or ".." in parts
        ):
            raise ValueError("source file lineage must use safe relative paths")
    return paths


def _json_value(value: Any, *, label: str) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not (float("-inf") < value < float("inf")):
            raise ValueError(f"{label} contains a non-finite number")
        return value
    if isinstance(value, list):
        return [_json_value(item, label=label) for item in value]
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError(f"{label} contains a non-string object key")
        return {
            key: _json_value(item, label=label)
            for key, item in value.items()
        }
    raise ValueError(f"{label} contains a non-JSON value")


def _json_array(value: Any, *, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a list")
    normalized = [_json_value(item, label=label) for item in value]
    return sorted(
        normalized,
        key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False, allow_nan=False),
    )


def _source_row_numbers(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise ValueError("source row-number lineage must be a list")
    normalized = []
    for item in value:
        if not isinstance(item, Mapping) or set(item) != {"vintage", "row_number"}:
            raise ValueError("source row-number lineage must use vintage and row_number fields")
        vintage = item.get("vintage")
        row_number = item.get("row_number")
        if not isinstance(vintage, str) or not vintage.strip():
            raise ValueError("source row-number vintage must be non-empty text")
        if (
            isinstance(row_number, bool)
            or not isinstance(row_number, int)
            or row_number < 1
        ):
            raise ValueError("source row-number row_number must be a positive integer")
        normalized.append({"vintage": vintage, "row_number": row_number})
    return sorted(normalized, key=lambda item: (item["vintage"], item["row_number"]))


def _hash_array(value: Any) -> list[str]:
    hashes = _string_array(value, label="archive hash lineage")
    for digest in hashes:
        if _SHA256.fullmatch(digest) is None:
            raise ValueError("archive hash lineage must contain lowercase SHA-256 digests")
    return hashes


def _observation_projection(
    observation: Mapping[str, Any],
    policy_measure: Mapping[str, Any],
) -> dict[str, Any]:
    family = _require_text(observation.get("source_family"), label="observation.source_family")
    grain = _require_text(
        observation.get("observation_grain"),
        label="observation.observation_grain",
    )
    period_label = _require_text(
        observation.get("observation_period_label"),
        label="observation.observation_period_label",
    )
    resolution = _require_text(
        observation.get("resolution_status"),
        label="observation.resolution_status",
    )
    value_state = _require_text(
        observation.get("value_state"),
        label="observation.value_state",
    )
    score_field = "canonical_score" if family == "mds" else "canonical_adjusted_score"
    score = _decimal_text(
        observation.get(score_field),
        label=f"observation.{score_field}",
    )
    displayable = resolution == "resolved" and value_state == "present" and score is not None

    occurrence_count = observation.get("occurrence_count")
    if occurrence_count is not None and (
        isinstance(occurrence_count, bool)
        or not isinstance(occurrence_count, int)
        or occurrence_count < 0
    ):
        raise ValueError("observation.occurrence_count must be a non-negative integer or null")

    within_duplicate = _require_bool(
        observation.get("within_publication_duplicate"),
        label="observation.within_publication_duplicate",
    )
    cross_conflict = _require_bool(
        observation.get("has_cross_publication_conflict"),
        label="observation.has_cross_publication_conflict",
    )
    specification = {
        "reference": _optional_text(
            observation.get("specification_reference"),
            label="observation.specification_reference",
        ),
        "version": _optional_text(
            observation.get("specification_version"),
            label="observation.specification_version",
        ),
        "segment": _optional_text(
            observation.get("specification_segment"),
            label="observation.specification_segment",
        ),
        "boundary_status": _optional_text(
            observation.get("specification_boundary_status"),
            label="observation.specification_boundary_status",
        ),
    }
    footnote = _optional_text(
        observation.get("canonical_footnote"),
        label="observation.canonical_footnote",
    )
    source_files = _safe_source_files(observation.get("source_files"))
    value_unit = policy_measure.get("value_unit")
    if not isinstance(value_unit, str) or not value_unit.strip():
        raise ValueError("Canonical policy value_unit must be non-empty text")

    return {
        "grain": grain,
        "period": {
            "label": period_label,
            "start_date": _period_date(
                observation.get("period_start"),
                label="observation.period_start",
            ),
            "end_date": _period_date(
                observation.get("period_end"),
                label="observation.period_end",
            ),
        },
        "specification": specification,
        "quality": {
            "resolution_status": resolution,
            "value_state": value_state,
            "quarter_value_state": _optional_text(
                observation.get("quarter_value_state"),
                label="observation.quarter_value_state",
            ),
            "occurrence_count": occurrence_count,
            "within_publication_duplicate": within_duplicate,
            "has_cross_publication_conflict": cross_conflict,
            "source_footnote": footnote,
        },
        "value": {
            "display_status": "displayable" if displayable else "not_displayable",
            "decimal": score if displayable else None,
            "unit": value_unit,
            "basis": (
                "source_score" if family == "mds" else "risk_adjusted_source_score"
            ),
        },
        "source_lineage": {
            "version_ids": _string_array(
                observation.get("version_ids"),
                label="source version lineage",
            ),
            "source_vintages": _string_array(
                observation.get("source_vintages"),
                label="source vintage lineage",
            ),
            "archive_hashes": _hash_array(observation.get("archive_hashes")),
            "source_files": source_files,
            "source_row_numbers": _source_row_numbers(
                observation.get("source_row_numbers")
            ),
        },
        "overlapping_period_labels": _string_array(
            observation.get("overlapping_period_labels"),
            label="overlapping period labels",
        ),
    }


def _project_observations(
    observations: list[Mapping[str, Any]],
    policy_measure: Mapping[str, Any],
) -> list[dict[str, Any]]:
    projected = [
        _observation_projection(observation, policy_measure)
        for observation in observations
    ]
    return sorted(
        projected,
        key=lambda item: (
            item["grain"],
            item["period"]["start_date"] or "",
            item["period"]["end_date"] or "",
            item["period"]["label"],
        ),
    )


def _validate_run_contracts(
    audit_report: Mapping[str, Any],
    explorer_data: Mapping[str, Any],
    policy_document: Mapping[str, Any],
) -> tuple[
    str,
    str,
    str,
    dict[tuple[str, str, str], Mapping[str, Any]],
    dict[tuple[str, str, str], Mapping[str, Any]],
    list[Mapping[str, Any]],
]:
    if audit_report.get("schema_version") != PAYLOAD_SCHEMA_VERSION:
        raise ValueError("Unsupported coverage-audit schema version")
    if audit_report.get("audit_status") != "passed":
        raise ValueError("Coverage audit did not pass")
    if audit_report.get("audit_mode") != "read_only":
        raise ValueError("Coverage audit must be read-only")
    if audit_report.get("target_ccn") != TARGET_CCN:
        raise ValueError(f"Coverage audit must target CCN {TARGET_CCN}")

    database = _require_mapping(audit_report.get("database"), label="audit_report.database")
    if _require_bool(database.get("read_only"), label="database.read_only") is not True:
        raise ValueError("Accepted derivative must be opened read-only")
    if _require_bool(database.get("unchanged"), label="database.unchanged") is not True:
        raise ValueError("Accepted derivative hash was not verified unchanged")
    derivative_before = _require_sha256(
        database.get("sha256_before"), label="database.sha256_before"
    )
    derivative_after = _require_sha256(
        database.get("sha256_after"), label="database.sha256_after"
    )
    if derivative_before != derivative_after:
        raise ValueError("Accepted derivative SHA-256 changed during the audit")

    source_run = _require_mapping(audit_report.get("source_run"), label="audit_report.source_run")
    if source_run.get("validation_status") != "passed":
        raise ValueError("TASK-0014 source run did not pass validation")
    if _require_bool(
        source_run.get("source_tables_unchanged"),
        label="source_run.source_tables_unchanged",
    ) is not True:
        raise ValueError("TASK-0014 source-table invariance was not verified")
    upstream_before = _require_sha256(
        source_run.get("source_database_sha256_before"),
        label="source_run.source_database_sha256_before",
    )
    upstream_after = _require_sha256(
        source_run.get("source_database_sha256_after"),
        label="source_run.source_database_sha256_after",
    )
    if upstream_before != upstream_after:
        raise ValueError("Upstream source database SHA-256 changed during TASK-0014")
    run_id = _require_text(source_run.get("run_id"), label="source_run.run_id")
    processing_timestamp = _source_timestamp(source_run.get("created_at_utc"))
    observation_count = source_run.get("observation_count")
    if isinstance(observation_count, bool) or not isinstance(observation_count, int):
        raise ValueError("source_run.observation_count must be an integer")
    if observation_count < 0:
        raise ValueError("source_run.observation_count cannot be negative")

    explorer_run = _require_mapping(
        explorer_data.get("run_metadata"),
        label="explorer_data.run_metadata",
    )
    if explorer_run.get("run_id") != run_id:
        raise ValueError("Explorer and audit source run IDs do not match")
    if explorer_run.get("created_at_utc") != source_run.get("created_at_utc"):
        raise ValueError("Explorer and audit source processing timestamps do not match")
    if explorer_run.get("validation_status") != "passed":
        raise ValueError("Explorer source run did not pass validation")
    if explorer_run.get("target_ccn") != TARGET_CCN:
        raise ValueError(f"Explorer source run must target CCN {TARGET_CCN}")
    if _require_bool(
        explorer_run.get("source_tables_unchanged"),
        label="explorer_run.source_tables_unchanged",
    ) is not True:
        raise ValueError("Explorer source-table invariance was not verified")
    if (
        explorer_run.get("source_database_sha256_before") != upstream_before
        or explorer_run.get("source_database_sha256_after") != upstream_after
    ):
        raise ValueError("Explorer and audit upstream source hashes do not match")

    if policy_document.get("schema_version") != PAYLOAD_SCHEMA_VERSION:
        raise ValueError("Unsupported measure policy schema version")
    if policy_document.get("target_ccn") != TARGET_CCN:
        raise ValueError(f"Measure policy must target CCN {TARGET_CCN}")

    policy_by_key = _keyed_records(
        policy_document.get("measures"),
        label="policy_document.measures",
    )
    audit_by_key = _keyed_records(
        audit_report.get("measures"),
        label="audit_report.measures",
    )
    if set(policy_by_key) != set(audit_by_key):
        raise ValueError("Coverage audit and canonical policy measure keys do not match")

    for key, policy in policy_by_key.items():
        if policy.get("forecast_disposition") not in {"descriptive_only", "suppressed"}:
            raise ValueError(f"Measure {key} has an unsupported policy disposition")
        audit_measure = audit_by_key[key]
        for field in (
            "measure_label",
            "value_unit",
            "specification_reference",
            "specification_version",
            "direction_status",
            "forecast_disposition",
        ):
            if audit_measure.get(field) != policy.get(field):
                raise ValueError(f"Audit and policy metadata disagree for {key}: {field}")

    observations = explorer_data.get("observations")
    if not isinstance(observations, list):
        raise ValueError("explorer_data.observations must be a list")
    if len(observations) != observation_count:
        raise ValueError("Explorer observation count does not match the source-run metadata")

    summary = _require_mapping(audit_report.get("summary"), label="audit_report.summary")
    if summary.get("observation_count") != observation_count:
        raise ValueError("Audit summary observation count does not match source-run metadata")
    unmapped = summary.get("unmapped_observation_keys")
    if not isinstance(unmapped, list) or unmapped:
        raise ValueError("Coverage audit contains unmapped observation keys")

    validated_observations: list[Mapping[str, Any]] = []
    for index, raw_observation in enumerate(observations):
        observation = _require_mapping(raw_observation, label=f"observations[{index}]")
        if observation.get("ccn") != TARGET_CCN:
            raise ValueError(f"Observation {index} does not target CCN {TARGET_CCN}")
        key = _canonical_key(observation, label=f"observations[{index}]")
        if key not in policy_by_key:
            raise ValueError(f"Observation {index} has an unmapped measure key: {key}")
        grain = _require_text(
            observation.get("observation_grain"),
            label=f"observations[{index}].observation_grain",
        )
        if (key[0], grain) not in SUPPORTED_FAMILY_GRAINS:
            raise ValueError(f"Unsupported observation family/grain: {key[0]}/{grain}")
        validated_observations.append(observation)

    return (
        run_id,
        processing_timestamp,
        derivative_before,
        policy_by_key,
        audit_by_key,
        validated_observations,
    )


def _count_by(
    observations: list[Mapping[str, Any]],
    field: str,
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for observation in observations:
        value = str(observation.get(field))
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _audit_count_map(value: Any, *, label: str) -> dict[str, int]:
    raw = _require_mapping(value, label=label)
    normalized: dict[str, int] = {}
    for key, count in raw.items():
        if not isinstance(key, str):
            raise ValueError(f"{label} keys must be strings")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f"{label} counts must be non-negative integers")
        normalized[key] = count
    return dict(sorted(normalized.items()))


def _reconcile_coverage(
    audit_measure: Mapping[str, Any],
    observations: list[Mapping[str, Any]],
    *,
    key: tuple[str, str, str],
) -> None:
    summary = _require_mapping(
        audit_measure.get("observation_summary"),
        label=f"coverage summary for measure {key}",
    )
    total = summary.get("total")
    if isinstance(total, bool) or not isinstance(total, int) or total != len(observations):
        raise ValueError(f"Coverage total does not match Explorer observations for {key}")
    expected_state = "observations_present" if observations else "no_observations"
    if summary.get("coverage_state") != expected_state:
        raise ValueError(f"Coverage state does not match Explorer observations for {key}")

    for field, audit_field in (
        ("observation_grain", "by_grain"),
        ("resolution_status", "by_resolution_status"),
        ("value_state", "by_value_state"),
    ):
        expected = _count_by(observations, field)
        actual = _audit_count_map(
            summary.get(audit_field),
            label=f"coverage {audit_field} for measure {key}",
        )
        if actual != expected:
            raise ValueError(
                f"Coverage {audit_field} does not match Explorer observations for {key}"
            )


def _coverage_payload(
    observations: list[Mapping[str, Any]],
    projected: list[dict[str, Any]],
) -> dict[str, Any]:
    detail: dict[str, dict[str, int]] = {}
    for observation in projected:
        grain = observation["grain"]
        counts = detail.setdefault(
            grain,
            {
                "observation_count": 0,
                "resolved_count": 0,
                "displayable_value_count": 0,
                "footnoted_observation_count": 0,
                "specification_boundary_crossing_count": 0,
            },
        )
        counts["observation_count"] += 1
        if observation["quality"]["resolution_status"] == "resolved":
            counts["resolved_count"] += 1
        if observation["value"]["display_status"] == "displayable":
            counts["displayable_value_count"] += 1
        if observation["quality"]["source_footnote"] is not None:
            counts["footnoted_observation_count"] += 1
        if observation["specification"]["boundary_status"] == "crosses_boundary":
            counts["specification_boundary_crossing_count"] += 1

    return {
        "state": "observations_present" if observations else "no_observations",
        "observation_count": len(observations),
        "by_grain": _count_by(observations, "observation_grain"),
        "by_resolution_status": _count_by(observations, "resolution_status"),
        "by_value_state": _count_by(observations, "value_state"),
        "by_grain_detail": dict(sorted(detail.items())),
    }


def _comparison_payload(
    observations: list[Mapping[str, Any]],
    policy_measure: Mapping[str, Any],
) -> list[dict[str, Any]]:
    by_grain: dict[str, list[dict[str, Any]]] = {}
    for observation in observations:
        grain = str(observation["observation_grain"])
        by_grain.setdefault(grain, []).append(dict(observation))

    comparisons = []
    for grain in sorted(by_grain):
        result = build_descriptive_interpretation(
            by_grain[grain],
            dict(policy_measure),
            observation_grain=grain,
        )
        status = result.get("status")
        if status not in {"comparison_available", "comparison_withheld", "context_only"}:
            raise ValueError(f"Interpretation returned an unsupported status for {grain}")
        numeric_fields = ("previous_score", "current_score", "source_change")
        if status != "comparison_available" and any(
            result.get(field) is not None for field in numeric_fields
        ):
            raise ValueError(
                f"Withheld or context-only comparison contains numeric values for {grain}"
            )
        comparisons.append(
            {
                "grain": grain,
                "status": status,
                "message": _require_text(result.get("message"), label="interpretation.message"),
                "previous_period": _optional_text(
                    result.get("previous_period"),
                    label="interpretation.previous_period",
                ),
                "current_period": _optional_text(
                    result.get("current_period"),
                    label="interpretation.current_period",
                ),
                "previous_score": _decimal_text(
                    result.get("previous_score"),
                    label="interpretation.previous_score",
                ),
                "current_score": _decimal_text(
                    result.get("current_score"),
                    label="interpretation.current_score",
                ),
                "source_change": _decimal_text(
                    result.get("source_change"),
                    label="interpretation.source_change",
                ),
                "change_unit": _optional_text(
                    result.get("change_unit"),
                    label="interpretation.change_unit",
                ),
                "direction_basis": _optional_text(
                    result.get("direction_basis"),
                    label="interpretation.direction_basis",
                ),
                "limitation": _require_text(
                    result.get("limitation"),
                    label="interpretation.limitation",
                ),
            }
        )
    return comparisons


def build_synthesis_payload(
    audit_report: Mapping[str, Any],
    explorer_data: Mapping[str, Any],
    policy_document: Mapping[str, Any],
) -> dict[str, Any]:
    """Build a validated, non-suppressed, deterministic facility synthesis payload."""
    audit = _require_mapping(audit_report, label="audit_report")
    explorer = _require_mapping(explorer_data, label="explorer_data")
    policy = _require_mapping(policy_document, label="policy_document")
    (
        run_id,
        processing_timestamp,
        derivative_sha256,
        policy_by_key,
        audit_by_key,
        observations,
    ) = _validate_run_contracts(audit, explorer, policy)

    observations_by_key: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {
        key: [] for key in policy_by_key
    }
    for observation in observations:
        observations_by_key[_canonical_key(observation, label="observation")].append(observation)

    measures = []
    included_observation_count = 0
    for key in sorted(policy_by_key):
        policy_measure = policy_by_key[key]
        measure_observations = observations_by_key[key]
        _reconcile_coverage(audit_by_key[key], measure_observations, key=key)
        if policy_measure["forecast_disposition"] == "suppressed":
            continue

        projected_observations = _project_observations(
            measure_observations,
            policy_measure,
        )
        included_observation_count += len(measure_observations)
        measures.append(
            {
                "identity": {
                    "source_family": key[0],
                    "measure_code": key[1],
                    "label": policy_measure["measure_label"],
                    "resident_type": key[2],
                    "value_unit": policy_measure["value_unit"],
                    "specification_reference": policy_measure["specification_reference"],
                    "specification_version": policy_measure["specification_version"],
                },
                "source_score_direction": {
                    "status": policy_measure["direction_status"],
                    "value": policy_measure["direction"],
                    "basis": policy_measure["direction_basis"],
                },
                "coverage": _coverage_payload(
                    measure_observations,
                    projected_observations,
                ),
                "observations": projected_observations,
                "comparisons": _comparison_payload(
                    measure_observations,
                    policy_measure,
                ),
                "limitations": list(_LIMITATIONS),
            }
        )

    return {
        "schema_version": PAYLOAD_SCHEMA_VERSION,
        "payload_type": "facility_measure_synthesis",
        "facility": {
            "ccn": TARGET_CCN,
            "name": FACILITY_NAME,
        },
        "source_snapshot": {
            "task_0014_run_id": run_id,
            "processed_at_utc": processing_timestamp,
            "validation_status": "passed",
            "read_only": True,
            "source_tables_unchanged": True,
            "accepted_derivative_sha256": derivative_sha256,
            "upstream_source_sha256": audit["source_run"]["source_database_sha256_before"],
        },
        "included_measure_count": len(measures),
        "included_observation_count": included_observation_count,
        "measures": measures,
    }
