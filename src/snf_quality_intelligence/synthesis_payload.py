from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

TARGET_CCN = "525554"
FACILITY_NAME = "Bethel Home — Miravida Living"
PAYLOAD_SCHEMA_VERSION = "1.0"
SUPPORTED_FAMILY_GRAINS = {
    ("mds", "mds_quarter"),
    ("mds", "mds_annual_period"),
    ("mds", "mds_four_quarter_window"),
    ("claims", "claims_reporting_period"),
}
_SHA256 = re.compile(r"[0-9a-f]{64}\\Z")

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
        if policy_measure["forecast_disposition"] == "suppressed":
            continue
        measure_observations = observations_by_key[key]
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
                "coverage": {
                    "state": (
                        "observations_present" if measure_observations else "no_observations"
                    ),
                    "observation_count": len(measure_observations),
                    "by_grain": dict(
                        sorted(
                            audit_by_key[key]["observation_summary"]["by_grain"].items()
                        )
                    ),
                    "by_resolution_status": dict(
                        sorted(
                            audit_by_key[key]["observation_summary"][
                                "by_resolution_status"
                            ].items()
                        )
                    ),
                    "by_value_state": dict(
                        sorted(
                            audit_by_key[key]["observation_summary"]["by_value_state"].items()
                        )
                    ),
                    "by_grain_detail": {},
                },
                "observations": [],
                "comparisons": [],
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
