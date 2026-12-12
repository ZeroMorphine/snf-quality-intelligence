"""Read-only canonical observations and chart preparation for the measure explorer."""

from __future__ import annotations

import json
import math
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import duckdb

from .measure_trends import TARGET_CCN

OBSERVATION_COLUMNS = (
    "source_family",
    "ccn",
    "measure_code",
    "measure_description",
    "resident_type",
    "observation_grain",
    "observation_period_label",
    "period_start",
    "period_end",
    "specification_reference",
    "specification_version",
    "specification_segment",
    "specification_boundary_status",
    "resolution_status",
    "value_state",
    "occurrence_count",
    "version_ids_json",
    "source_vintages_json",
    "archive_hashes_json",
    "source_files_json",
    "source_row_numbers_json",
    "within_publication_duplicate",
    "has_cross_publication_conflict",
    "quarter_value_state",
    "canonical_score",
    "canonical_footnote",
    "canonical_adjusted_score",
    "canonical_observed_score",
    "canonical_expected_score",
    "overlapping_period_labels_json",
)
JSON_FIELDS = {
    "version_ids_json": "version_ids",
    "source_vintages_json": "source_vintages",
    "archive_hashes_json": "archive_hashes",
    "source_files_json": "source_files",
    "source_row_numbers_json": "source_row_numbers",
    "overlapping_period_labels_json": "overlapping_period_labels",
}
REQUIRED_COLUMNS = {
    "measure_trend_observations": set(OBSERVATION_COLUMNS),
    "measure_trend_run_metadata": {
        "run_id",
        "created_at_utc",
        "validation_status",
        "target_ccn",
        "source_database_sha256_before",
        "source_database_sha256_after",
        "source_tables_unchanged",
    },
}
SUPPORTED_FAMILY_GRAINS = {
    ("mds", "mds_quarter"),
    ("mds", "mds_four_quarter_window"),
    ("mds", "mds_annual_period"),
    ("claims", "claims_reporting_period"),
}
TOOLTIP_FIELDS = [
    "Measure code",
    "Measure description",
    "Source family",
    "Resident type",
    "Reporting period",
    "Score",
    "Footnote",
    "Resolution status",
    "Specification segment",
    "Source vintages",
    "Source files",
    "Overlapping periods",
]


def _validate_schema(connection: duckdb.DuckDBPyConnection) -> None:
    tables = {
        row[0]
        for row in connection.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'main'
            """
        ).fetchall()
    }
    missing_tables = set(REQUIRED_COLUMNS) - tables
    if missing_tables:
        raise ValueError(
            "Quality Measures database is missing required tables: "
            + ", ".join(sorted(missing_tables))
        )

    for table, required in REQUIRED_COLUMNS.items():
        columns = {
            row[1] for row in connection.execute(f"PRAGMA table_info('{table}')").fetchall()
        }
        missing = required - columns
        if missing:
            raise ValueError(
                f"Quality Measures table {table} is missing columns: "
                + ", ".join(sorted(missing))
            )


def _json_array(value: str | None, *, field: str) -> list[Any]:
    if value is None or value == "":
        return []
    try:
        decoded = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {field}") from exc
    if not isinstance(decoded, list):
        raise ValueError(f"{field} must contain a JSON array")
    return decoded


def load_measure_explorer(
    database_path: str | Path,
    *,
    ccn: str = TARGET_CCN,
) -> dict[str, Any]:
    """Load target-facility canonical observations from a validated read-only DB."""
    path = Path(database_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"DuckDB database does not exist: {path}")
    if not isinstance(ccn, str) or not ccn.strip():
        raise ValueError("CCN must be a non-empty string")

    connection = duckdb.connect(str(path), read_only=True)
    try:
        _validate_schema(connection)

        run_rows = connection.execute(
            """
            SELECT
                run_id,
                created_at_utc,
                validation_status,
                target_ccn,
                source_database_sha256_before,
                source_database_sha256_after,
                source_tables_unchanged
            FROM measure_trend_run_metadata
            WHERE target_ccn = ?
            """,
            [ccn],
        ).fetchall()
        if len(run_rows) != 1:
            raise ValueError(
                f"Expected exactly one validated TASK-0014 run for CCN {ccn}; "
                f"found {len(run_rows)}"
            )
        run = run_rows[0]
        if (
            run[2] != "passed"
            or run[6] is not True
            or not run[4]
            or run[4] != run[5]
        ):
            raise ValueError(
                "TASK-0014 run metadata failed validation or source-invariance checks"
            )

        selected_columns = ", ".join(OBSERVATION_COLUMNS)
        rows = connection.execute(
            f"""
            SELECT {selected_columns}
            FROM measure_trend_observations
            WHERE ccn = ?
            ORDER BY
                source_family,
                measure_code,
                resident_type,
                observation_grain,
                period_start,
                observation_period_label
            """,
            [ccn],
        ).fetchall()

        observations = []
        for values in rows:
            observation = dict(zip(OBSERVATION_COLUMNS, values, strict=True))
            family_grain = (
                observation["source_family"],
                observation["observation_grain"],
            )
            if family_grain not in SUPPORTED_FAMILY_GRAINS:
                raise ValueError(
                    "Unsupported TASK-0014 observation grain or source family: "
                    f"{family_grain[0]}/{family_grain[1]}"
                )
            for column, output in JSON_FIELDS.items():
                observation[output] = _json_array(observation.pop(column), field=column)
            observations.append(observation)

        return {
            "observations": observations,
            "run_metadata": {
                "run_id": run[0],
                "created_at_utc": run[1],
                "validation_status": run[2],
                "target_ccn": run[3],
                "source_database_sha256_before": run[4],
                "source_database_sha256_after": run[5],
                "source_tables_unchanged": run[6],
            },
        }
    finally:
        connection.close()


def _quarter_ordinal(label: str) -> int:
    match = re.fullmatch(r"(\d{4})Q([1-4])", label)
    if match is None:
        raise ValueError(f"Invalid MDS quarter label: {label}")
    year, quarter = (int(part) for part in match.groups())
    if year < 1:
        raise ValueError(f"Invalid MDS quarter label: {label}")
    return year * 4 + quarter - 1


def _numeric_score(row: dict[str, Any], *, source_family: str) -> float | None:
    if row.get("resolution_status") != "resolved" or row.get("value_state") != "present":
        return None
    field = "canonical_score" if source_family == "mds" else "canonical_adjusted_score"
    raw = row.get(field)
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        value = float(Decimal(raw))
    except (InvalidOperation, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def _chart_record(row: dict[str, Any], score: float | None) -> dict[str, Any]:
    return {
        "Measure code": row["measure_code"],
        "Measure description": row["measure_description"],
        "Source family": row["source_family"],
        "Resident type": row["resident_type"],
        "Reporting period": row["observation_period_label"],
        "Score": score,
        "Footnote": row.get("canonical_footnote") or "",
        "Resolution status": row["resolution_status"],
        "Specification segment": row.get("specification_segment") or "Not recorded",
        "Source vintages": ", ".join(row.get("source_vintages", [])),
        "Source files": ", ".join(row.get("source_files", [])),
        "Overlapping periods": ", ".join(row.get("overlapping_period_labels", [])),
    }


def prepare_chart_data(
    observations: list[dict[str, Any]],
    *,
    source_family: str,
    observation_grain: str,
) -> dict[str, Any]:
    """Prepare JSON-compatible ECharts datasets and stable selection row maps."""
    if (source_family, observation_grain) not in SUPPORTED_FAMILY_GRAINS:
        raise ValueError(
            f"Unsupported source family/grain: {source_family}/{observation_grain}"
        )
    if any(
        row.get("source_family") != source_family
        or row.get("observation_grain") != observation_grain
        for row in observations
    ):
        raise ValueError("Chart rows do not match the selected source family and grain")

    scored = [
        (row, _numeric_score(row, source_family=source_family))
        for row in observations
    ]
    eligible = [(row, score) for row, score in scored if score is not None]
    chart = {
        "categories": [],
        "datasets": [],
        "series": [],
        "series_rows": {},
        "plotted_count": len(eligible),
        "excluded_count": len(observations) - len(eligible),
    }

    if observation_grain == "mds_quarter":
        if not observations:
            return chart
        ordinals = [
            _quarter_ordinal(row["observation_period_label"]) for row in observations
        ]
        first, last = min(ordinals), max(ordinals)
        categories = []
        for ordinal in range(first, last + 1):
            year, quarter_index = divmod(ordinal, 4)
            categories.append(f"{year:04d}Q{quarter_index + 1}")
        chart["categories"] = categories

        segments = sorted(
            {
                row.get("specification_segment") or "Not recorded"
                for row, _ in eligible
            }
        )
        for series_index, segment in enumerate(segments):
            by_period = {}
            segment_rows = [
                row for row, _ in eligible
                if (row.get("specification_segment") or "Not recorded") == segment
            ]
            identity = segment_rows[0]
            for row, score in eligible:
                row_segment = row.get("specification_segment") or "Not recorded"
                if row_segment == segment:
                    label = row["observation_period_label"]
                    if label in by_period:
                        raise ValueError(
                            "Multiple canonical observations share a measure quarter "
                            f"and specification segment: {label}"
                        )
                    by_period[label] = (row, score)

            source = []
            selected_rows = []
            for label in categories:
                match = by_period.get(label)
                if match is None:
                    source.append(
                        {
                            "Measure code": identity["measure_code"],
                            "Measure description": identity["measure_description"],
                            "Source family": identity["source_family"],
                            "Resident type": identity["resident_type"],
                            "Reporting period": label,
                            "Score": None,
                            "Footnote": "",
                            "Resolution status": "no resolved numeric observation",
                            "Specification segment": segment,
                            "Source vintages": "",
                            "Source files": "",
                            "Overlapping periods": "",
                        }
                    )
                    selected_rows.append(None)
                    continue
                row, score = match
                source.append(_chart_record(row, score))
                selected_rows.append(row)

            chart["datasets"].append(
                {"dimensions": TOOLTIP_FIELDS, "source": source}
            )
            chart["series"].append(
                {
                    "name": segment,
                    "type": "line",
                    "datasetIndex": series_index,
                    "connectNulls": False,
                    "showSymbol": True,
                    "selectedMode": "single",
                    "encode": {
                        "x": "Reporting period",
                        "y": "Score",
                        "tooltip": TOOLTIP_FIELDS,
                    },
                }
            )
            chart["series_rows"][series_index] = selected_rows
        return chart

    ordered = sorted(
        eligible,
        key=lambda item: (
            item[0]["period_start"],
            item[0]["period_end"],
            item[0]["observation_period_label"],
        ),
    )
    chart["categories"] = sorted(
        {row["observation_period_label"] for row in observations},
        key=lambda label: next(
            (row["period_start"], row["period_end"], label)
            for row in observations
            if row["observation_period_label"] == label
        ),
    )
    chart["datasets"] = [
        {
            "dimensions": TOOLTIP_FIELDS,
            "source": [_chart_record(row, score) for row, score in ordered],
        }
    ]
    chart["series"] = [
        {
            "name": "Source-reported score",
            "type": "scatter",
            "datasetIndex": 0,
            "symbolSize": 10,
            "selectedMode": "single",
            "encode": {
                "x": "Reporting period",
                "y": "Score",
                "tooltip": TOOLTIP_FIELDS,
            },
        }
    ]
    chart["series_rows"] = {0: [row for row, _ in ordered]}
    return chart
