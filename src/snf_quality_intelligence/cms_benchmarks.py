from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
from collections.abc import Mapping, Sequence
from typing import Any

DATASET_ID = "xcdc-v8bm"
TARGET_CCN = "525554"
GEOGRAPHY_FIELD = "State or Nation"
PROCESSING_DATE_FIELD = "Processing Date"

SOURCE_TABLES = {
    "mds": "mds_quality_measures",
    "claims": "medicare_claims_quality_measures",
}
VALUE_FIELDS = {
    "mds": "four_quarter_average_score",
    "claims": "adjusted_score",
}
MEASURES = {
    "mds": {
        "401": ("Long Stay", "percentage", "percentage_points"),
        "404": ("Long Stay", "percentage", "percentage_points"),
        "406": ("Long Stay", "percentage", "percentage_points"),
        "407": ("Long Stay", "percentage", "percentage_points"),
        "408": ("Long Stay", "percentage", "percentage_points"),
        "409": ("Long Stay", "percentage", "percentage_points"),
        "410": ("Long Stay", "percentage", "percentage_points"),
        "415": ("Long Stay", "percentage", "percentage_points"),
        "430": ("Short Stay", "percentage", "percentage_points"),
        "434": ("Short Stay", "percentage", "percentage_points"),
        "451": ("Long Stay", "percentage", "percentage_points"),
        "452": ("Long Stay", "percentage", "percentage_points"),
        "454": ("Long Stay", "percentage", "percentage_points"),
        "472": ("Short Stay", "percentage", "percentage_points"),
        "479": ("Long Stay", "percentage", "percentage_points"),
        "480": ("Long Stay", "percentage", "percentage_points"),
        "481": ("Long Stay", "percentage", "percentage_points"),
    },
    "claims": {
        "521": ("Short Stay", "percentage", "percentage_points"),
        "522": ("Short Stay", "percentage", "percentage_points"),
        "551": (
            "Long Stay",
            "rate_per_1000_long_stay_resident_days",
            "events_per_1000_long_stay_resident_days",
        ),
        "552": (
            "Long Stay",
            "rate_per_1000_long_stay_resident_days",
            "events_per_1000_long_stay_resident_days",
        ),
    },
}
RESULT_VALUE_FIELDS = (
    "facility_value",
    "wi_benchmark_value",
    "nation_benchmark_value",
    "delta_wi",
    "delta_nation",
)
REQUIRED_ENTRY_FIELDS = (
    "p1_column",
    "source_family",
    "measure_code",
    "resident_type",
    "p0_value_field",
    "published_measure_period",
    "unit",
    "difference_unit",
    "specification_reference",
    "specification_version",
    "temporal_basis",
    "status",
    "rationale",
)


def _validate_entries(
    entries: Sequence[Mapping[str, Any]],
    headers: Sequence[str],
) -> None:
    if not headers or any(not isinstance(header, str) for header in headers):
        raise ValueError("Benchmark headers must be non-empty strings")
    if len(set(headers)) != len(headers):
        raise ValueError("Benchmark headers contain duplicates")
    if GEOGRAPHY_FIELD not in headers or PROCESSING_DATE_FIELD not in headers:
        raise ValueError("Benchmark headers are missing geography or processing date")

    seen_p0_keys = set()
    seen_columns = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, Mapping):
            raise ValueError(f"Crosswalk entry {index} must be an object")
        missing = [field for field in REQUIRED_ENTRY_FIELDS if field not in entry]
        if missing:
            raise ValueError(f"Crosswalk entry {index} is missing fields: {missing}")

        for field in REQUIRED_ENTRY_FIELDS:
            if not isinstance(entry[field], str) or not entry[field].strip():
                raise ValueError(f"Crosswalk entry {index} has invalid {field}")

        column = entry["p1_column"]
        family = entry["source_family"]
        code = entry["measure_code"]
        if column not in headers or column in {GEOGRAPHY_FIELD, PROCESSING_DATE_FIELD}:
            raise ValueError(f"Benchmark header is absent or reserved: {column}")
        if column in seen_columns:
            raise ValueError(f"Duplicate benchmark column in crosswalk: {column}")
        seen_columns.add(column)

        if family not in SOURCE_TABLES:
            raise ValueError(f"Unknown P0 source family: {family}")
        if code not in MEASURES[family]:
            raise ValueError(f"Unknown {family} measure code: {code}")
        expected_resident, expected_unit, expected_difference_unit = MEASURES[family][code]
        if entry["resident_type"] != expected_resident:
            raise ValueError(f"Resident type mismatch for {family} measure {code}")
        if entry["p0_value_field"] != VALUE_FIELDS[family]:
            raise ValueError(f"Invalid P0 value field for {family}")
        if entry["unit"] != expected_unit:
            raise ValueError(f"Invalid unit for {family} measure {code}")
        if entry["difference_unit"] != expected_difference_unit:
            raise ValueError(f"Invalid difference unit for {family} measure {code}")
        if entry["status"] not in {"comparable", "context_only", "suppressed"}:
            raise ValueError(f"Invalid comparability status: {entry['status']}")

        key = (
            family,
            code,
            entry["resident_type"],
            entry["published_measure_period"],
        )
        if key in seen_p0_keys:
            raise ValueError(f"Duplicate P0 crosswalk key: {key}")
        seen_p0_keys.add(key)


def load_benchmark_crosswalk(
    path: str | Path,
    headers: Sequence[str],
) -> list[dict[str, Any]]:
    """Read and validate the reviewed field-level crosswalk."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read benchmark crosswalk: {exc}") from exc

    if not isinstance(document, dict):
        raise ValueError("Benchmark crosswalk must be a JSON object")
    if document.get("schema_version") != "1.0":
        raise ValueError("Unsupported benchmark crosswalk schema version")
    if document.get("dataset_id") != DATASET_ID:
        raise ValueError(f"Benchmark crosswalk must target {DATASET_ID}")
    if document.get("target_ccn") != TARGET_CCN:
        raise ValueError(f"Benchmark crosswalk must target CCN {TARGET_CCN}")

    entries = document.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Benchmark crosswalk entries must be a non-empty array")
    _validate_entries(entries, headers)
    return entries


def _parse_numeric(value: Any, field: str) -> Decimal:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is blank or missing")
    try:
        parsed = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"{field} is not a valid decimal") from exc
    if not parsed.is_finite():
        raise ValueError(f"{field} must be finite")
    return parsed


def _result_base(
    entry: Mapping[str, Any],
    benchmark_processing_date: str,
) -> dict[str, Any]:
    return {
        "source_family": entry["source_family"],
        "p1_column": entry["p1_column"],
        "measure_code": entry["measure_code"],
        "resident_type": entry["resident_type"],
        "published_measure_period": entry["published_measure_period"],
        "unit": entry["unit"],
        "difference_unit": entry["difference_unit"],
        "specification_reference": entry["specification_reference"],
        "specification_version": entry["specification_version"],
        "temporal_basis": entry["temporal_basis"],
        "status": entry["status"],
        "rationale": entry["rationale"],
        "benchmark_processing_date": benchmark_processing_date,
        "p0_processing_date": None,
        **{field: None for field in RESULT_VALUE_FIELDS},
        "suppression_reason": None,
    }


def _suppressed(result: dict[str, Any], reason: str) -> dict[str, Any]:
    result["status"] = "suppressed"
    result["suppression_reason"] = reason
    for field in RESULT_VALUE_FIELDS:
        result[field] = None
    return result


def compute_benchmark_comparisons(
    connection: Any,
    benchmark_rows: Sequence[Mapping[str, str | None]],
    crosswalk: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Resolve exact P0 measure keys and return only approved measure-level values."""
    if not benchmark_rows:
        raise ValueError("Benchmark rows are required")
    if any(not isinstance(row, Mapping) for row in benchmark_rows):
        raise ValueError("Benchmark rows must be mappings")

    headers = list(benchmark_rows[0].keys())
    if any(set(row.keys()) != set(headers) for row in benchmark_rows):
        raise ValueError("Benchmark rows have inconsistent headers")
    _validate_entries(crosswalk, headers)

    by_geography = {
        geography: [
            row for row in benchmark_rows if row.get(GEOGRAPHY_FIELD) == geography
        ]
        for geography in ("WI", "NATION")
    }
    for geography, rows in by_geography.items():
        if len(rows) != 1:
            raise ValueError(
                f"Expected exactly one {geography} benchmark row; found {len(rows)}"
            )

    wi_row = by_geography["WI"][0]
    nation_row = by_geography["NATION"][0]
    processing_date = wi_row.get(PROCESSING_DATE_FIELD)
    if (
        not isinstance(processing_date, str)
        or not processing_date.strip()
        or nation_row.get(PROCESSING_DATE_FIELD) != processing_date
    ):
        raise ValueError("WI and NATION benchmark processing dates must match")

    results = []
    for entry in crosswalk:
        table = SOURCE_TABLES[entry["source_family"]]
        value_field = VALUE_FIELDS[entry["source_family"]]
        p0_rows = connection.execute(
            f"""
            SELECT "{value_field}", source_processing_date
            FROM "{table}"
            WHERE ccn = ?
              AND measure_code = ?
              AND resident_type = ?
              AND published_measure_period = ?
            """,
            [
                TARGET_CCN,
                entry["measure_code"],
                entry["resident_type"],
                entry["published_measure_period"],
            ],
        ).fetchall()

        result = _result_base(entry, processing_date)
        if len(p0_rows) != 1:
            results.append(
                _suppressed(
                    result,
                    "Expected exactly one P0 record for the full crosswalk key; "
                    f"found {len(p0_rows)}.",
                )
            )
            continue

        facility_raw, p0_processing_date = p0_rows[0]
        result["p0_processing_date"] = p0_processing_date
        if entry["status"] == "suppressed":
            results.append(_suppressed(result, entry["rationale"]))
            continue

        try:
            facility_value = _parse_numeric(facility_raw, "P0 facility value")
            wi_value = _parse_numeric(wi_row.get(entry["p1_column"]), "WI benchmark")
            nation_value = _parse_numeric(
                nation_row.get(entry["p1_column"]), "NATION benchmark"
            )
        except ValueError as exc:
            results.append(_suppressed(result, str(exc)))
            continue

        result["facility_value"] = facility_value
        result["wi_benchmark_value"] = wi_value
        result["nation_benchmark_value"] = nation_value
        if entry["status"] == "comparable":
            result["delta_wi"] = facility_value - wi_value
            result["delta_nation"] = facility_value - nation_value
        results.append(result)

    return results
