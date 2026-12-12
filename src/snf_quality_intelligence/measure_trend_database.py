from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .archive_comparability import read_archive_measure_rows
from .measure_trends import (
    TARGET_CCN,
    build_measure_observation_versions,
    load_specification_boundaries,
    resolve_measure_trend_observations,
)

DEFAULT_BASE_DATABASE = (
    "../snf-quality-intelligence-data/duckdb/task-0013-benchmarks/"
    "20261212T070250.021077Z/snf_quality_benchmarks.duckdb"
)
DEFAULT_OUTPUT_DIR = "../snf-quality-intelligence-data/duckdb/task-0014-trends"
DEFAULT_ARCHIVE_DIR = "../snf-quality-intelligence-data/cms-archives"
ARCHIVE_VINTAGES = ("2026-06-24", "2026-08-26", "2026-10-28")

REQUIRED_TASK0013_TABLES = {
    "mds_quality_measures",
    "medicare_claims_quality_measures",
    "data_collection_intervals",
    "provider_information",
    "state_us_averages",
    "benchmark_comparisons",
    "benchmark_run_metadata",
}
ADDED_TABLES = (
    "measure_observation_versions",
    "measure_trend_observations",
    "measure_trend_run_metadata",
)

VERSION_COLUMNS = (
    ("version_id", "VARCHAR"),
    ("source_family", "VARCHAR"),
    ("ccn", "VARCHAR"),
    ("measure_code", "VARCHAR"),
    ("measure_description", "VARCHAR"),
    ("resident_type", "VARCHAR"),
    ("observation_grain", "VARCHAR"),
    ("observation_period_label", "VARCHAR"),
    ("period_start", "VARCHAR"),
    ("period_end", "VARCHAR"),
    ("original_measure_period", "VARCHAR"),
    ("quarter_slot", "VARCHAR"),
    ("raw_score", "VARCHAR"),
    ("raw_footnote", "VARCHAR"),
    ("raw_adjusted_score", "VARCHAR"),
    ("raw_observed_score", "VARCHAR"),
    ("raw_expected_score", "VARCHAR"),
    ("raw_quarter_scores_json", "VARCHAR"),
    ("raw_quarter_footnotes_json", "VARCHAR"),
    ("value_state", "VARCHAR"),
    ("quarter_value_state", "VARCHAR"),
    ("source_vintage", "VARCHAR"),
    ("source_archive_path", "VARCHAR"),
    ("source_archive_sha256", "VARCHAR"),
    ("source_filename", "VARCHAR"),
    ("source_processing_date", "VARCHAR"),
    ("source_row_number", "BIGINT"),
    ("source_record_status", "VARCHAR"),
    ("source_natural_key_json", "VARCHAR"),
    ("raw_source_fields_json", "VARCHAR"),
    ("specification_reference", "VARCHAR"),
    ("specification_version", "VARCHAR"),
    ("specification_segment", "VARCHAR"),
    ("specification_boundary_status", "VARCHAR"),
)
OBSERVATION_COLUMNS = (
    ("source_family", "VARCHAR"),
    ("ccn", "VARCHAR"),
    ("measure_code", "VARCHAR"),
    ("measure_description", "VARCHAR"),
    ("resident_type", "VARCHAR"),
    ("observation_grain", "VARCHAR"),
    ("observation_period_label", "VARCHAR"),
    ("period_start", "VARCHAR"),
    ("period_end", "VARCHAR"),
    ("specification_reference", "VARCHAR"),
    ("specification_version", "VARCHAR"),
    ("specification_segment", "VARCHAR"),
    ("specification_boundary_status", "VARCHAR"),
    ("resolution_status", "VARCHAR"),
    ("value_state", "VARCHAR"),
    ("occurrence_count", "BIGINT"),
    ("version_ids_json", "VARCHAR"),
    ("source_vintages_json", "VARCHAR"),
    ("archive_hashes_json", "VARCHAR"),
    ("source_files_json", "VARCHAR"),
    ("source_row_numbers_json", "VARCHAR"),
    ("description_variants_json", "VARCHAR"),
    ("within_publication_duplicate", "BOOLEAN"),
    ("has_cross_publication_conflict", "BOOLEAN"),
    ("quarter_value_state", "VARCHAR"),
    ("canonical_score", "VARCHAR"),
    ("canonical_footnote", "VARCHAR"),
    ("canonical_adjusted_score", "VARCHAR"),
    ("canonical_observed_score", "VARCHAR"),
    ("canonical_expected_score", "VARCHAR"),
    ("score_change_from_prior_quarter", "VARCHAR"),
    ("overlapping_period_labels_json", "VARCHAR"),
)
RUN_METADATA_COLUMNS = (
    ("run_id", "VARCHAR"),
    ("created_at_utc", "VARCHAR"),
    ("validation_status", "VARCHAR"),
    ("target_ccn", "VARCHAR"),
    ("source_database_path", "VARCHAR"),
    ("source_database_sha256_before", "VARCHAR"),
    ("source_database_sha256_after", "VARCHAR"),
    ("boundary_config_path", "VARCHAR"),
    ("boundary_config_sha256", "VARCHAR"),
    ("crosswalk_path", "VARCHAR"),
    ("crosswalk_sha256", "VARCHAR"),
    ("archive_manifest_json", "VARCHAR"),
    ("archive_count", "BIGINT"),
    ("mds_version_count", "BIGINT"),
    ("claims_version_count", "BIGINT"),
    ("version_count", "BIGINT"),
    ("observation_count", "BIGINT"),
    ("resolution_status_counts_json", "VARCHAR"),
    ("source_table_state_json", "VARCHAR"),
    ("source_tables_unchanged", "BOOLEAN"),
)

VERSION_JSON_FIELDS = {
    "raw_quarter_scores": "raw_quarter_scores_json",
    "raw_quarter_footnotes": "raw_quarter_footnotes_json",
    "source_natural_key": "source_natural_key_json",
    "raw_source_fields": "raw_source_fields_json",
}
OBSERVATION_JSON_FIELDS = {
    "version_ids": "version_ids_json",
    "source_vintages": "source_vintages_json",
    "archive_hashes": "archive_hashes_json",
    "source_files": "source_files_json",
    "source_row_numbers": "source_row_numbers_json",
    "description_variants": "description_variants_json",
    "overlapping_period_labels": "overlapping_period_labels_json",
}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _quote_identifier(value: str) -> str:
    if not value or "\x00" in value:
        raise ValueError("SQL identifier must be a non-empty string")
    return '"' + value.replace('"', '""') + '"'


def _json_text(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _database_table_state(connection: Any) -> dict[str, dict[str, Any]]:
    tables = connection.execute(
        """
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'main' AND table_type = 'BASE TABLE'
        ORDER BY table_name
        """
    ).fetchall()
    state = {}
    for (table,) in tables:
        pragma_name = table.replace("'", "''")
        table_info = connection.execute(
            f"PRAGMA table_info('{pragma_name}')"
        ).fetchall()
        rows = connection.execute(
            f"SELECT * FROM {_quote_identifier(table)}"
        ).fetchall()
        canonical_rows = sorted(_json_text(row) for row in rows)
        state[table] = {
            "schema": [
                {
                    "name": column[1],
                    "type": column[2],
                    "not_null": column[3],
                    "default": column[4],
                    "primary_key": column[5],
                }
                for column in table_info
            ],
            "row_count": len(rows),
            "rows_sha256": hashlib.sha256(
                "\n".join(canonical_rows).encode("utf-8")
            ).hexdigest(),
        }
    return state


def _insert_rows(
    connection: Any,
    table: str,
    columns: Sequence[tuple[str, str]],
    rows: Sequence[Mapping[str, Any]],
    json_fields: Mapping[str, str] | None = None,
) -> None:
    if not rows:
        return
    names = [name for name, _ in columns]
    placeholders = ", ".join("?" for _ in names)
    insert_sql = (
        f"INSERT INTO {_quote_identifier(table)} "
        f"({', '.join(_quote_identifier(name) for name in names)}) "
        f"VALUES ({placeholders})"
    )
    json_source_fields = {
        target_name: source_name
        for source_name, target_name in (json_fields or {}).items()
    }
    values = []
    for row in rows:
        row_values = []
        for name in names:
            source_field = json_source_fields.get(name)
            if source_field is None:
                row_values.append(row.get(name))
                continue
            default = [] if source_field == "overlapping_period_labels" else {}
            row_values.append(_json_text(row.get(source_field, default)))
        values.append(tuple(row_values))
    connection.executemany(insert_sql, values)


def _create_table(
    connection: Any,
    table: str,
    columns: Sequence[tuple[str, str]],
    rows: Sequence[Mapping[str, Any]],
    json_fields: Mapping[str, str] | None = None,
) -> None:
    definitions = ", ".join(
        f"{_quote_identifier(name)} {column_type}"
        for name, column_type in columns
    )
    connection.execute(
        f"CREATE TABLE {_quote_identifier(table)} ({definitions})"
    )
    _insert_rows(connection, table, columns, rows, json_fields)


def _archive_manifest(archive_data: Mapping[str, Any]) -> list[dict[str, Any]]:
    manifest = []
    for archive in archive_data["archives"]:
        datasets = archive["datasets"]
        manifest.append(
            {
                "vintage": archive["vintage"],
                "archive_path": archive["archive"],
                "archive_sha256": archive["sha256"],
                "datasets": {
                    family: {
                        "filename": datasets[family]["filename"],
                        "target_ccn_row_count": datasets[family]["row_count"],
                        "processing_dates": sorted(
                            {
                                item["row"]["Processing Date"]
                                for item in datasets[family]["rows"]
                                if item["row"]["Processing Date"]
                            }
                        ),
                    }
                    for family in ("mds", "claims")
                },
            }
        )
    return manifest


def _count_results(
    versions: Sequence[Mapping[str, Any]],
    observations: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    resolution_counts = Counter(
        item["resolution_status"] for item in observations
    )
    grain_counts = Counter(item["observation_grain"] for item in observations)
    return {
        "version_count": len(versions),
        "mds_version_count": sum(
            item["source_family"] == "mds" for item in versions
        ),
        "claims_version_count": sum(
            item["source_family"] == "claims" for item in versions
        ),
        "observation_count": len(observations),
        "resolution_status_counts": dict(sorted(resolution_counts.items())),
        "observation_grain_counts": dict(sorted(grain_counts.items())),
        "duplicate_ambiguous_count": resolution_counts.get(
            "duplicate_key_ambiguous", 0
        ),
        "cross_publication_conflict_count": resolution_counts.get(
            "cross_publication_conflict", 0
        ),
    }


def build_measure_trend_database(
    base_database: str | Path,
    archives: Sequence[tuple[str, str | Path]],
    boundary_config: str | Path,
    output_run_dir: str | Path,
) -> Path:
    """Publish an immutable trend-enriched copy of the accepted TASK-0013 DB."""
    source = Path(base_database).expanduser().resolve()
    boundary_path = Path(boundary_config).expanduser().resolve()
    target = Path(output_run_dir).expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[2]

    if target == repository_root or target.is_relative_to(repository_root):
        raise ValueError(
            "Trend database outputs must be stored outside the Git repository"
        )
    if target.exists() or target.is_symlink():
        raise FileExistsError(
            f"Trend database run already exists; refusing overwrite: {target}"
        )
    if not source.is_file():
        raise FileNotFoundError(f"TASK-0013 base database does not exist: {source}")
    if not boundary_path.is_file():
        raise FileNotFoundError(
            f"Measure specification boundary config does not exist: {boundary_path}"
        )
    if source == target or source.is_relative_to(target):
        raise ValueError("Base database cannot be inside the output run directory")
    wal_path = Path(f"{source}.wal")
    if wal_path.exists() and wal_path.stat().st_size:
        raise ValueError(
            "Base database has a non-empty DuckDB WAL; close/checkpoint it first"
        )

    vintage_labels = [vintage for vintage, _ in archives]
    archive_paths = [
        str(Path(archive_path).expanduser().resolve())
        for _, archive_path in archives
    ]
    if len(archive_paths) != len(set(archive_paths)):
        raise ValueError("Archive ZIP paths must be unique across the inventoried vintages")
    if tuple(sorted(vintage_labels)) != ARCHIVE_VINTAGES:
        raise ValueError(
            "Builder requires exactly the three inventoried archive vintages: "
            + ", ".join(ARCHIVE_VINTAGES)
        )

    source_hash_before = _sha256_file(source)
    source_connection = duckdb.connect(str(source), read_only=True)
    try:
        source_table_state = _database_table_state(source_connection)
    finally:
        source_connection.close()

    missing_tables = REQUIRED_TASK0013_TABLES - set(source_table_state)
    if missing_tables:
        raise ValueError(
            "Base database is missing required TASK-0013 tables: "
            + ", ".join(sorted(missing_tables))
        )
    existing_trend_tables = set(ADDED_TABLES) & set(source_table_state)
    if existing_trend_tables:
        raise ValueError(
            "Base database already contains TASK-0014 trend tables: "
            + ", ".join(sorted(existing_trend_tables))
        )

    boundary_hash = _sha256_file(boundary_path)
    crosswalk_path = repository_root / "config" / "benchmark_crosswalk.json"
    crosswalk_hash = _sha256_file(crosswalk_path)
    archive_data = read_archive_measure_rows(archives, ccn=TARGET_CCN)
    for archive in archive_data["archives"]:
        archive["archive"] = str(Path(archive["archive"]).expanduser().resolve())
    boundaries = load_specification_boundaries(boundary_path)
    versions = build_measure_observation_versions(archive_data, boundaries)
    observations = resolve_measure_trend_observations(versions)
    counts = _count_results(versions, observations)
    archive_manifest = _archive_manifest(archive_data)
    if _sha256_file(boundary_path) != boundary_hash:
        raise RuntimeError("Specification boundary config changed during trend processing")
    if _sha256_file(crosswalk_path) != crosswalk_hash:
        raise RuntimeError("Measure crosswalk changed during trend processing")
    run_id = target.name
    created_at = datetime.now(UTC).isoformat()

    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(
            prefix=f".{target.name}.staging-",
            dir=target.parent,
        )
    )
    try:
        database_path = staging / "snf_quality_trends.duckdb"
        shutil.copy2(source, database_path)
        if _sha256_file(database_path) != source_hash_before:
            raise RuntimeError(
                "Copied TASK-0013 database hash differs from source baseline"
            )

        connection = None
        try:
            connection = duckdb.connect(str(database_path))
            copied_state = _database_table_state(connection)
            if copied_state != source_table_state:
                raise RuntimeError(
                    "Copied TASK-0013 table schemas or logical rows differ from source"
                )

            connection.execute("BEGIN TRANSACTION")
            try:
                _create_table(
                    connection,
                    ADDED_TABLES[0],
                    VERSION_COLUMNS,
                    versions,
                    VERSION_JSON_FIELDS,
                )
                _create_table(
                    connection,
                    ADDED_TABLES[1],
                    OBSERVATION_COLUMNS,
                    observations,
                    OBSERVATION_JSON_FIELDS,
                )
                metadata = {
                    "run_id": run_id,
                    "created_at_utc": created_at,
                    "validation_status": "passed",
                    "target_ccn": TARGET_CCN,
                    "source_database_path": str(source),
                    "source_database_sha256_before": source_hash_before,
                    "source_database_sha256_after": source_hash_before,
                    "boundary_config_path": str(boundary_path),
                    "boundary_config_sha256": boundary_hash,
                    "crosswalk_path": str(crosswalk_path),
                    "crosswalk_sha256": crosswalk_hash,
                    "archive_manifest": archive_manifest,
                    "archive_count": len(archive_manifest),
                    "mds_version_count": counts["mds_version_count"],
                    "claims_version_count": counts["claims_version_count"],
                    "version_count": counts["version_count"],
                    "observation_count": counts["observation_count"],
                    "resolution_status_counts": counts[
                        "resolution_status_counts"
                    ],
                    "source_table_state": source_table_state,
                    "source_tables_unchanged": True,
                }
                _create_table(
                    connection,
                    ADDED_TABLES[2],
                    RUN_METADATA_COLUMNS,
                    [metadata],
                    {
                        "archive_manifest": "archive_manifest_json",
                        "resolution_status_counts": "resolution_status_counts_json",
                        "source_table_state": "source_table_state_json",
                    },
                )
                copied_after = _database_table_state(connection)
                if {
                    name: copied_after[name] for name in source_table_state
                } != source_table_state:
                    raise RuntimeError(
                        "Trend enrichment changed a pre-existing TASK-0013 table"
                    )
                if set(copied_after) != {*source_table_state, *ADDED_TABLES}:
                    raise RuntimeError(
                        "Trend enrichment created an unexpected database object"
                    )
                expected_rows = {
                    ADDED_TABLES[0]: len(versions),
                    ADDED_TABLES[1]: len(observations),
                    ADDED_TABLES[2]: 1,
                }
                for table, expected_count in expected_rows.items():
                    actual_count = connection.execute(
                        f"SELECT COUNT(*) FROM {_quote_identifier(table)}"
                    ).fetchone()[0]
                    if actual_count != expected_count:
                        raise RuntimeError(
                            f"{table} row count mismatch: expected {expected_count}, "
                            f"found {actual_count}"
                        )
            except BaseException:
                connection.execute("ROLLBACK")
                raise
            else:
                connection.execute("COMMIT")
        finally:
            if connection is not None:
                connection.close()

        source_hash_after = _sha256_file(source)
        if source_hash_after != source_hash_before:
            raise RuntimeError(
                "TASK-0013 base database changed during trend enrichment"
            )
        if wal_path.exists() and wal_path.stat().st_size:
            raise RuntimeError("TASK-0013 base database acquired a non-empty DuckDB WAL")
        for archive in archive_manifest:
            archive_path = Path(archive["archive_path"]).expanduser().resolve()
            if _sha256_file(archive_path) != archive["archive_sha256"]:
                raise RuntimeError(
                    f"CMS archive changed during trend enrichment: {archive_path}"
                )
        if _sha256_file(boundary_path) != boundary_hash:
            raise RuntimeError("Specification boundary config changed before publication")
        if _sha256_file(crosswalk_path) != crosswalk_hash:
            raise RuntimeError("Measure crosswalk changed before publication")

        output_hash = _sha256_file(database_path)
        run_manifest = {
            "schema_version": "1.0",
            "run_id": run_id,
            "created_at_utc": created_at,
            "target_ccn": TARGET_CCN,
            "source_database_path": str(source),
            "source_database_sha256_before": source_hash_before,
            "source_database_sha256_after": source_hash_after,
            "source_database_table_state": source_table_state,
            "source_tables_unchanged": True,
            "boundary_config_path": str(boundary_path),
            "boundary_config_sha256": boundary_hash,
            "crosswalk_path": str(crosswalk_path),
            "crosswalk_sha256": crosswalk_hash,
            "archives": archive_manifest,
            "archive_count": len(archive_manifest),
            "counts": counts,
            "added_tables": list(ADDED_TABLES),
            "added_table_schemas": {
                name: [
                    {"column": column, "type": column_type}
                    for column, column_type in definitions
                ]
                for name, definitions in (
                    (ADDED_TABLES[0], VERSION_COLUMNS),
                    (ADDED_TABLES[1], OBSERVATION_COLUMNS),
                    (ADDED_TABLES[2], RUN_METADATA_COLUMNS),
                )
            },
            "output_database": database_path.name,
            "output_database_sha256": output_hash,
        }
        source_presence = {
            archive["vintage"]: {
                family: {
                    "present": archive["datasets"][family]["present"],
                    "filename": archive["datasets"][family]["filename"],
                    "target_ccn_row_count": archive["datasets"][family]["row_count"],
                }
                for family in ("mds", "claims")
            }
            for archive in archive_data["archives"]
        }
        value_state_counts = Counter(item["value_state"] for item in versions)
        specification_boundary_counts = Counter(
            item["specification_boundary_status"]
            for item in versions
            if item["source_family"] == "mds"
        )
        footnoted_version_count = sum(
            bool(item["raw_footnote"])
            or any(item["raw_quarter_footnotes"].values())
            for item in versions
        )
        quarter_footnote_cell_count = sum(
            bool(value)
            for item in versions
            for value in item["raw_quarter_footnotes"].values()
        )
        annual_quarter_unavailable_version_count = sum(
            item.get("quarter_value_state") == "annual-quarter-unavailable"
            for item in versions
        )
        claims_with_overlaps = [
            item
            for item in observations
            if item["source_family"] == "claims"
            and item.get("overlapping_period_labels")
        ]
        validation = {
            "status": "passed",
            "target_ccn": TARGET_CCN,
            "source_presence": source_presence,
            "record_key_validation": "passed",
            "temporal_mapping": {
                "version_counts_by_grain": dict(
                    sorted(Counter(item["observation_grain"] for item in versions).items())
                ),
                "observation_grain_counts": counts["observation_grain_counts"],
                "claims_periods_preserved_without_quarterization": True,
            },
            "deduplication": {
                "resolution_status_counts": counts["resolution_status_counts"],
                "duplicate_ambiguous_count": counts["duplicate_ambiguous_count"],
                "cross_publication_conflict_count": counts[
                    "cross_publication_conflict_count"
                ],
            },
            "missingness": {
                "value_state_counts": dict(sorted(value_state_counts.items())),
                "footnoted_version_count": footnoted_version_count,
                "quarter_footnote_cell_count": quarter_footnote_cell_count,
                "annual_quarter_unavailable_version_count": (
                    annual_quarter_unavailable_version_count
                ),
            },
            "specification_boundaries": {
                "mds_boundary_status_counts": dict(
                    sorted(specification_boundary_counts.items())
                )
            },
            "claims_overlaps": {
                "observations_with_overlaps": len(claims_with_overlaps),
                "overlap_references": sum(
                    len(item["overlapping_period_labels"])
                    for item in claims_with_overlaps
                ),
            },
            "source_tables_unchanged": True,
            "source_database_hash_unchanged": True,
            "added_tables": list(ADDED_TABLES),
            "database_table_count_before": len(source_table_state),
            "database_table_count_after": len(source_table_state) + len(ADDED_TABLES),
            "counts": counts,
            "errors": [],
            "warnings": {
                "duplicate_ambiguous_observations": counts[
                    "duplicate_ambiguous_count"
                ],
                "cross_publication_conflicts": counts[
                    "cross_publication_conflict_count"
                ],
                "blank_or_missing_values": value_state_counts.get("blank/missing", 0),
                "footnoted_versions": footnoted_version_count,
            },
        }
        (staging / "run_manifest.json").write_text(
            _json_text(run_manifest) + "\n",
            encoding="utf-8",
        )
        (staging / "validation.json").write_text(
            _json_text(validation) + "\n",
            encoding="utf-8",
        )
        if _sha256_file(source) != source_hash_before:
            raise RuntimeError("TASK-0013 base database changed before publication")
        if wal_path.exists() and wal_path.stat().st_size:
            raise RuntimeError("TASK-0013 base database acquired a non-empty DuckDB WAL")
        if _sha256_file(boundary_path) != boundary_hash:
            raise RuntimeError("Specification boundary config changed before publication")
        if _sha256_file(crosswalk_path) != crosswalk_hash:
            raise RuntimeError("Measure crosswalk changed before publication")
        for archive in archive_manifest:
            archive_path = Path(archive["archive_path"])
            if _sha256_file(archive_path) != archive["archive_sha256"]:
                raise RuntimeError(
                    f"CMS archive changed before publication: {archive_path}"
                )
        if target.exists() or target.is_symlink():
            raise FileExistsError(
                f"Trend database run appeared during publication; refusing overwrite: {target}"
            )
        os.rename(staging, target)
        return target / database_path.name
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)


def _parse_archive_argument(value: str) -> tuple[str, Path]:
    vintage, separator, archive_path = value.partition("=")
    if not separator or not vintage or not archive_path:
        raise argparse.ArgumentTypeError(
            "Archive must use VINTAGE=ZIP_PATH format"
        )
    return vintage, Path(archive_path).expanduser()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a separate measure trend DuckDB derivative."
    )
    parser.add_argument("--base-database", default=DEFAULT_BASE_DATABASE)
    parser.add_argument(
        "--archive",
        action="append",
        type=_parse_archive_argument,
        help="Inventoried CMS ZIP as VINTAGE=ZIP_PATH; repeat three times.",
    )
    parser.add_argument(
        "--boundary-config",
        default="config/measure_specification_boundaries.json",
    )
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args(argv)

    if args.archive is None:
        archives = [
            (
                vintage,
                Path(DEFAULT_ARCHIVE_DIR)
                / f"nursing-homes_{vintage}.zip",
            )
            for vintage in ARCHIVE_VINTAGES
        ]
    else:
        archives = args.archive

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    output_run_dir = Path(args.output_dir).expanduser() / run_id
    try:
        database = build_measure_trend_database(
            args.base_database,
            archives,
            args.boundary_config,
            output_run_dir,
        )
    except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
        print(
            json.dumps({"status": "error", "error": str(exc)}),
            file=sys.stderr,
        )
        return 1

    manifest = json.loads(
        (output_run_dir / "run_manifest.json").read_text(encoding="utf-8")
    )
    print(
        json.dumps(
            {
                "status": "success",
                "database_path": str(database),
                "run_dir": str(output_run_dir.resolve()),
                "counts": manifest["counts"],
                "source_tables_unchanged": manifest["source_tables_unchanged"],
                "output_database_sha256": manifest["output_database_sha256"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
