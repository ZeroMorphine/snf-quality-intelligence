"""Read-only access to CMS Provider Information survey-cycle summary fields."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import duckdb

from .measure_trends import TARGET_CCN

PROVIDER_DATASET_ID = "4pq5-n9py"

# Exact Provider Information source keys retained in source_attributes.
# Cycle 2/3 fields are intentionally kept as a combined period.
SURVEY_DEFICIENCY_FIELDS = {
    "rating_cycle_1_standard_survey_health_date":
        "Cycle 1 standard health survey date",
    "rating_cycle_1_standard_survey_footnote":
        "Cycle 1 standard survey footnote",
    "rating_cycle_1_total_number_of_health_deficiencies":
        "Cycle 1 total health deficiencies",
    "rating_cycle_1_number_of_standard_health_deficiencies":
        "Cycle 1 standard health deficiencies",
    "rating_cycle_1_number_of_complaint_health_deficiencies":
        "Cycle 1 complaint health deficiencies",
    "rating_cycle_1_health_deficiency_score":
        "Cycle 1 health deficiency score",
    "rating_cycle_1_number_of_health_revisits":
        "Cycle 1 health revisits",
    "rating_cycle_1_health_revisit_score":
        "Cycle 1 health revisit score",
    "rating_cycle_1_total_health_score":
        "Cycle 1 total health score",
    "rating_cycle_2_standard_health_survey_date":
        "Cycle 2 standard health survey date",
    "rating_cycle_2_standard_survey_footnote":
        "Cycle 2 standard survey footnote",
    "rating_cycle_2_3_total_number_of_health_deficiencies":
        "Cycle 2/3 total health deficiencies (combined period)",
    "rating_cycle_2_number_of_standard_health_deficiencies":
        "Cycle 2 standard health deficiencies",
    "rating_cycle_2_3_number_of_complaint_health_deficiencies":
        "Cycle 2/3 complaint health deficiencies (combined period)",
    "rating_cycle_2_3_health_deficiency_score":
        "Cycle 2/3 health deficiency score (combined period)",
    "rating_cycle_2_3_number_of_health_revisits":
        "Cycle 2/3 health revisits (combined period)",
    "rating_cycle_2_3_health_revisit_score":
        "Cycle 2/3 health revisit score (combined period)",
    "rating_cycle_2_3_total_health_score":
        "Cycle 2/3 total health score (combined period)",
    "total_weighted_health_survey_score":
        "Total weighted health survey score",
    "number_of_citations_from_infection_control_inspections":
        "Infection-control inspection citations (past three years)",
}

CYCLE_1_FIELDS = tuple(
    key for key in SURVEY_DEFICIENCY_FIELDS if key.startswith("rating_cycle_1_")
)
CYCLE_2_3_FIELDS = tuple(
    key for key in SURVEY_DEFICIENCY_FIELDS if key.startswith("rating_cycle_2")
)
THREE_YEAR_FIELDS = (
    "total_weighted_health_survey_score",
    "number_of_citations_from_infection_control_inspections",
)

REQUIRED_COLUMNS = {
    "ccn",
    "provider_name",
    "source_dataset_id",
    "source_processing_date",
    "source_attributes",
}


def _source_attributes(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        decoded = dict(value)
    elif isinstance(value, str):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError("Provider Information source_attributes is invalid JSON") from exc
    else:
        raise ValueError("Provider Information source_attributes must be a JSON object")

    if not isinstance(decoded, dict):
        raise ValueError("Provider Information source_attributes must be a JSON object")
    return decoded


def _source_lineage(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError("Provider Information lineage is invalid JSON") from exc
    else:
        raise ValueError("Provider Information lineage must be a JSON object")
    if not isinstance(decoded, dict):
        raise ValueError("Provider Information lineage must be a JSON object")
    return decoded


def _value_state(present: bool, value: Any) -> str:
    if not present:
        return "missing_field"
    if value is None:
        return "explicit_null"
    if isinstance(value, str) and not value.strip():
        return "blank"
    return "present"


def load_survey_deficiency_summary(
    database_path: str | Path,
    *,
    ccn: str = TARGET_CCN,
) -> dict[str, Any]:
    """Load one provider's retained inspection-cycle summary without mutation."""
    path = Path(database_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"DuckDB database does not exist: {path}")
    if not isinstance(ccn, str) or not ccn.strip():
        raise ValueError("CCN must be a non-empty string")

    connection = duckdb.connect(str(path), read_only=True)
    try:
        columns = {
            row[1]: row[2]
            for row in connection.execute(
                "PRAGMA table_info('provider_information')"
            ).fetchall()
        }
        missing = REQUIRED_COLUMNS - set(columns)
        if missing:
            raise ValueError(
                "Provider Information table is missing columns: "
                + ", ".join(sorted(missing))
            )
        if columns["source_attributes"].upper() not in {"JSON", "VARCHAR"}:
            raise ValueError(
                "Provider Information source_attributes must use JSON or VARCHAR storage"
            )

        selected_columns = [
            "ccn",
            "provider_name",
            "source_dataset_id",
            "source_processing_date",
            "source_attributes",
        ]
        optional_columns = ("lineage", "source_record_sha256")
        selected_columns.extend(
            column for column in optional_columns if column in columns
        )
        rows = connection.execute(
            f"SELECT {', '.join(selected_columns)} "
            "FROM provider_information WHERE ccn = ?",
            [ccn],
        ).fetchall()
        if len(rows) != 1:
            raise ValueError(
                f"Expected exactly one provider row for CCN {ccn}; found {len(rows)}"
            )

        row = dict(zip(selected_columns, rows[0], strict=True))
        provider_ccn = row["ccn"]
        provider_name = row["provider_name"]
        source_dataset_id = row["source_dataset_id"]
        processing_date = row["source_processing_date"]
        raw_attributes = row["source_attributes"]
        if provider_ccn != ccn:
            raise ValueError("Provider Information CCN does not match the requested CCN")
        if source_dataset_id != PROVIDER_DATASET_ID:
            raise ValueError(
                "Provider Information row is not from P0 Provider Information "
                f"({PROVIDER_DATASET_ID})"
            )

        attributes = _source_attributes(raw_attributes)
        fields = {
            key: {
                "value": attributes.get(key),
                "state": _value_state(key in attributes, attributes.get(key)),
            }
            for key in SURVEY_DEFICIENCY_FIELDS
        }
        return {
            "ccn": provider_ccn,
            "provider_name": provider_name,
            "source_dataset_id": source_dataset_id,
            "source_processing_date": processing_date,
            "lineage": _source_lineage(row.get("lineage")),
            "source_record_sha256": row.get("source_record_sha256"),
            "fields": fields,
        }
    finally:
        connection.close()
