from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Any

SCHEMA_VERSION = "1.0"
TRANSFORMATION_VERSION = "1.0"

COMMON_FIELDS = {
    "cms_certification_number_ccn": "ccn",
    "provider_name": "provider_name",
    "provider_address": "provider_address",
    "citytown": "city",
    "state": "state",
    "zip_code": "postal_code",
    "measure_code": "measure_code",
    "measure_description": "measure_description",
    "resident_type": "resident_type",
    "measure_period": "published_measure_period",
    "processing_date": "source_processing_date",
    "used_in_quality_measure_five_star_rating": "included_in_five_star_rating",
}

SOURCE_FIELDS = {
    "djen-97ju": {
        **COMMON_FIELDS,
        "q1_measure_score": "quarterly_scores.q1",
        "q2_measure_score": "quarterly_scores.q2",
        "q3_measure_score": "quarterly_scores.q3",
        "q4_measure_score": "quarterly_scores.q4",
        "footnote_for_q1_measure_score": "quarterly_footnotes.q1",
        "footnote_for_q2_measure_score": "quarterly_footnotes.q2",
        "footnote_for_q3_measure_score": "quarterly_footnotes.q3",
        "footnote_for_q4_measure_score": "quarterly_footnotes.q4",
        "four_quarter_average_score": "four_quarter_average_score",
        "footnote_for_four_quarter_average_score": "four_quarter_average_footnote",
    },
    "ijh5-nb2v": {
        **COMMON_FIELDS,
        "adjusted_score": "adjusted_score",
        "observed_score": "observed_score",
        "expected_score": "expected_score",
        "footnote_for_score": "score_footnote",
    },
    "qmdc-9999": {
        "measure_code": "measure_code",
        "measure_description": "measure_description",
        "data_collection_period_from_date": "collection_period_start_raw",
        "data_collection_period_through_date": "collection_period_end_raw",
        "measure_date_range": "measure_date_range",
        "processing_date": "source_processing_date",
    },
    "4pq5-n9py": {
        **COMMON_FIELDS,
        "number_of_certified_beds": "certified_bed_count",
        "overall_rating": "overall_rating",
        "health_inspection_rating": "health_inspection_rating",
        "qm_rating": "quality_measure_rating",
        "staffing_rating": "staffing_rating",
    },
}

REQUIRED_LINEAGE = {
    "bronze_snapshot_id",
    "bronze_manifest_sha256",
    "bronze_metadata_sha256",
    "bronze_page_file",
    "bronze_page_sha256",
    "bronze_page_offset",
    "bronze_record_index",
}


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _set_path(target: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    current = target
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value


def value_state(present: bool, value: object) -> str:
    """Return a source-presence state without interpreting footnote semantics."""
    if not present:
        return "missing_field"
    if value is None:
        return "explicit_null"
    if isinstance(value, str) and not value.strip():
        return "blank"
    return "present"


def _iso_interval_date(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an MM/DD/YYYY string")
    try:
        return datetime.strptime(value, "%m/%d/%Y").date().isoformat()
    except ValueError as exc:
        raise ValueError(f"Invalid {field}: {value!r}") from exc


def map_source_record(
    dataset_id: str,
    row: dict[str, Any],
    lineage: dict[str, Any],
) -> dict[str, Any]:
    """Map one validated Bronze record while retaining raw values and lineage."""
    if dataset_id not in SOURCE_FIELDS:
        raise ValueError(f"{dataset_id!r} is not an approved P0 source")
    if not isinstance(row, dict):
        raise TypeError("Source record must be an object")
    missing_lineage = REQUIRED_LINEAGE - lineage.keys()
    if missing_lineage:
        raise ValueError(f"Missing lineage fields: {sorted(missing_lineage)}")

    mapping = SOURCE_FIELDS[dataset_id]
    data: dict[str, Any] = {}
    states: dict[str, str] = {}
    for source_field, silver_field in mapping.items():
        present = source_field in row
        value = row.get(source_field)
        _set_path(data, silver_field, value)
        states[silver_field] = value_state(present, value)

    if dataset_id == "qmdc-9999":
        start = row.get("data_collection_period_from_date")
        end = row.get("data_collection_period_through_date")
        start_iso = _iso_interval_date(start, "data_collection_period_from_date")
        end_iso = _iso_interval_date(end, "data_collection_period_through_date")
        if start_iso > end_iso:
            raise ValueError("Collection period start is after end")
        data["collection_period_start"] = start_iso
        data["collection_period_end"] = end_iso
        states["collection_period_start"] = "present"
        states["collection_period_end"] = "present"
        data["ccn"] = None
        states["ccn"] = "not_applicable"
    else:
        states["ccn"] = value_state(
            "cms_certification_number_ccn" in row,
            row.get("cms_certification_number_ccn"),
        )

    mapped_fields = set(mapping)
    source_attributes = {
        key: value for key, value in row.items() if key not in mapped_fields
    }
    record = {
        "silver_schema_version": SCHEMA_VERSION,
        "source_dataset_id": dataset_id,
        "source_name": {"djen-97ju": "mds_quality_measures", "ijh5-nb2v": "medicare_claims_quality_measures", "qmdc-9999": "data_collection_intervals", "4pq5-n9py": "provider_information"}[dataset_id],
        "transformation_version": TRANSFORMATION_VERSION,
        **data,
        "value_states": states,
        "source_attributes": source_attributes,
        **lineage,
        "source_record_sha256": hashlib.sha256(_canonical_bytes(row)).hexdigest(),
    }
    return record
