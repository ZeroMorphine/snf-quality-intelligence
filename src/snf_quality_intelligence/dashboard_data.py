"""Read-only source queries for the Executive Overview dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb

from .measure_trends import TARGET_CCN

REQUIRED_COLUMNS = {
    "provider_information": {
        "ccn",
        "provider_name",
        "provider_address",
        "city",
        "state",
        "postal_code",
        "certified_bed_count",
        "overall_rating",
        "health_inspection_rating",
        "quality_measure_rating",
        "staffing_rating",
        "source_processing_date",
    },
    "mds_quality_measures": {"ccn", "source_processing_date"},
    "medicare_claims_quality_measures": {"ccn", "source_processing_date"},
    "benchmark_comparisons": {"status"},
    "measure_observation_versions": {
        "ccn",
        "source_family",
        "observation_grain",
        "quarter_value_state",
        "specification_boundary_status",
    },
    "measure_trend_observations": {
        "ccn",
        "source_family",
        "observation_grain",
        "resolution_status",
        "has_cross_publication_conflict",
        "within_publication_duplicate",
        "overlapping_period_labels_json",
    },
    "measure_trend_run_metadata": {
        "run_id",
        "created_at_utc",
        "validation_status",
        "target_ccn",
        "source_database_sha256_before",
        "source_database_sha256_after",
        "boundary_config_sha256",
        "crosswalk_sha256",
        "archive_manifest_json",
        "source_tables_unchanged",
    },
}

GRAINS = (
    "mds_quarter",
    "mds_four_quarter_window",
    "mds_annual_period",
    "claims_reporting_period",
)

BENCHMARK_STATUSES = ("context_only", "suppressed", "comparable")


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
            "Executive Overview database is missing required tables: "
            + ", ".join(sorted(missing_tables))
        )

    for table, required in REQUIRED_COLUMNS.items():
        columns = {
            row[1] for row in connection.execute(f"PRAGMA table_info('{table}')").fetchall()
        }
        missing = required - columns
        if missing:
            raise ValueError(
                f"Executive Overview table {table} is missing columns: "
                + ", ".join(sorted(missing))
            )


def _json_list(value: str | None, *, label: str) -> list[Any]:
    if value is None or value == "":
        return []
    try:
        decoded = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {label}") from exc
    if not isinstance(decoded, list):
        raise ValueError(f"{label} must contain a JSON array")
    return decoded


def load_executive_overview(
    database_path: str | Path,
    *,
    ccn: str = TARGET_CCN,
) -> dict[str, Any]:
    """Load validated facility-level overview data from a read-only DuckDB file."""
    path = Path(database_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"DuckDB database does not exist: {path}")
    if not isinstance(ccn, str) or not ccn.strip():
        raise ValueError("CCN must be a non-empty string")

    connection = duckdb.connect(str(path), read_only=True)
    try:
        _validate_schema(connection)

        provider_rows = connection.execute(
            """
            SELECT
                provider_name,
                provider_address,
                city,
                state,
                postal_code,
                certified_bed_count,
                overall_rating,
                health_inspection_rating,
                quality_measure_rating,
                staffing_rating
            FROM provider_information
            WHERE ccn = ?
            """,
            [ccn],
        ).fetchall()
        if len(provider_rows) != 1:
            raise ValueError(
                f"Expected exactly one provider row for CCN {ccn}; found {len(provider_rows)}"
            )
        provider_row = provider_rows[0]
        provider = {
            "name": provider_row[0],
            "address": provider_row[1],
            "city": provider_row[2],
            "state": provider_row[3],
            "postal_code": provider_row[4],
            "certified_bed_count": provider_row[5],
            "ratings": {
                "overall": provider_row[6],
                "health_inspection": provider_row[7],
                "quality_measures": provider_row[8],
                "staffing": provider_row[9],
            },
            "ccn": ccn,
        }

        source_counts = {}
        source_processing_dates = {"provider": None}
        provider_date = connection.execute(
            "SELECT MAX(source_processing_date) FROM provider_information WHERE ccn = ?",
            [ccn],
        ).fetchone()
        source_processing_dates["provider"] = provider_date[0]
        for family, table in (
            ("mds", "mds_quality_measures"),
            ("claims", "medicare_claims_quality_measures"),
        ):
            row = connection.execute(
                f"""
                SELECT COUNT(*), MAX(source_processing_date)
                FROM {table}
                WHERE ccn = ?
                """,
                [ccn],
            ).fetchone()
            source_counts[family] = row[0]
            source_processing_dates[family] = row[1]

        version_count = connection.execute(
            "SELECT COUNT(*) FROM measure_observation_versions WHERE ccn = ?",
            [ccn],
        ).fetchone()[0]
        grain_rows = connection.execute(
            """
            SELECT observation_grain, COUNT(*)
            FROM measure_trend_observations
            WHERE ccn = ?
            GROUP BY observation_grain
            """,
            [ccn],
        ).fetchall()
        unknown_grains = {grain for grain, _ in grain_rows} - set(GRAINS)
        if unknown_grains:
            raise ValueError(
                "Unsupported TASK-0014 observation grains: "
                + ", ".join(sorted(unknown_grains))
            )
        grain_counts = dict.fromkeys(GRAINS, 0)
        grain_counts.update({grain: count for grain, count in grain_rows})
        observation_count = connection.execute(
            "SELECT COUNT(*) FROM measure_trend_observations WHERE ccn = ?",
            [ccn],
        ).fetchone()[0]

        resolution_rows = connection.execute(
            """
            SELECT resolution_status, COUNT(*)
            FROM measure_trend_observations
            WHERE ccn = ?
            GROUP BY resolution_status
            """,
            [ccn],
        ).fetchall()
        resolution_status_counts = dict(resolution_rows)

        overlap_rows = connection.execute(
            """
            SELECT overlapping_period_labels_json
            FROM measure_trend_observations
            WHERE ccn = ? AND source_family = 'claims'
            """,
            [ccn],
        ).fetchall()
        overlap_references = sum(
            len(_json_list(row[0], label="claims overlap periods")) for row in overlap_rows
        )
        claims_observations_with_overlaps = sum(
            bool(_json_list(row[0], label="claims overlap periods")) for row in overlap_rows
        )

        annual_unavailable = connection.execute(
            """
            SELECT COUNT(*)
            FROM measure_observation_versions
            WHERE ccn = ? AND quarter_value_state = 'annual-quarter-unavailable'
            """,
            [ccn],
        ).fetchone()[0]
        boundary_crossings = connection.execute(
            """
            SELECT COUNT(*)
            FROM measure_observation_versions
            WHERE ccn = ?
              AND source_family = 'mds'
              AND specification_boundary_status = 'crosses_boundary'
            """,
            [ccn],
        ).fetchone()[0]
        integrity_rows = connection.execute(
            """
            SELECT
                COUNT(*) FILTER (WHERE has_cross_publication_conflict),
                COUNT(*) FILTER (WHERE within_publication_duplicate)
            FROM measure_trend_observations
            WHERE ccn = ?
            """,
            [ccn],
        ).fetchone()

        benchmark_rows = connection.execute(
            """
            SELECT status, COUNT(*)
            FROM benchmark_comparisons
            GROUP BY status
            """
        ).fetchall()
        benchmark_counts = dict.fromkeys(BENCHMARK_STATUSES, 0)
        benchmark_counts.update(dict(benchmark_rows))

        run_rows = connection.execute(
            """
            SELECT
                run_id,
                created_at_utc,
                validation_status,
                target_ccn,
                source_database_sha256_before,
                source_database_sha256_after,
                boundary_config_sha256,
                crosswalk_sha256,
                archive_manifest_json,
                source_tables_unchanged
            FROM measure_trend_run_metadata
            WHERE target_ccn = ?
            ORDER BY created_at_utc DESC
            LIMIT 1
            """,
            [ccn],
        ).fetchall()
        if len(run_rows) != 1:
            raise ValueError(f"No TASK-0014 run metadata found for CCN {ccn}")
        run_row = run_rows[0]
        if (
            run_row[2] != "passed"
            or run_row[9] is not True
            or not run_row[4]
            or run_row[4] != run_row[5]
        ):
            raise ValueError(
                "TASK-0014 run metadata failed validation or source-invariance checks"
            )

        run_metadata = {
            "run_id": run_row[0],
            "created_at_utc": run_row[1],
            "validation_status": run_row[2],
            "target_ccn": run_row[3],
            "source_database_sha256_before": run_row[4],
            "source_database_sha256_after": run_row[5],
            "boundary_config_sha256": run_row[6],
            "crosswalk_sha256": run_row[7],
            "archive_manifest": _json_list(
                run_row[8], label="TASK-0014 archive manifest"
            ),
            "source_tables_unchanged": run_row[9],
        }

        return {
            "provider": provider,
            "source_counts": source_counts,
            "trend_counts": {
                "version_count": version_count,
                "observation_count": observation_count,
                "grain_counts": grain_counts,
                "resolution_status_counts": resolution_status_counts,
            },
            "benchmark_counts": benchmark_counts,
            "limitations": {
                "claims_observations_with_overlaps": claims_observations_with_overlaps,
                "claims_overlap_references": overlap_references,
                "annual_quarter_unavailable_versions": annual_unavailable,
                "mds_boundary_crossings": boundary_crossings,
                "cross_publication_conflicts": integrity_rows[0],
                "ambiguous_duplicates": integrity_rows[1],
            },
            "source_processing_dates": source_processing_dates,
            "run_metadata": run_metadata,
        }
    finally:
        connection.close()
