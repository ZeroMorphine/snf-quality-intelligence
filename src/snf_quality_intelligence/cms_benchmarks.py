from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import duckdb

from .cms_state_us_averages import validate_state_us_averages_snapshot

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



P0_TABLES = (
    "mds_quality_measures",
    "medicare_claims_quality_measures",
    "data_collection_intervals",
    "provider_information",
)
BENCHMARK_TABLES = (
    "state_us_averages",
    "benchmark_comparisons",
    "benchmark_run_metadata",
)
DEFAULT_BENCHMARK_OUTPUT_DIR = "../snf-quality-intelligence-data/duckdb/task-0013-benchmarks"
COMPARISON_COLUMNS = (
    "source_family",
    "p1_column",
    "measure_code",
    "resident_type",
    "published_measure_period",
    "unit",
    "difference_unit",
    "specification_reference",
    "specification_version",
    "temporal_basis",
    "status",
    "rationale",
    "benchmark_processing_date",
    "p0_processing_date",
    "facility_value",
    "wi_benchmark_value",
    "nation_benchmark_value",
    "delta_wi",
    "delta_nation",
    "suppression_reason",
)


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


def _p0_database_state(connection: Any) -> dict[str, dict[str, Any]]:
    """Fingerprint the schema and unordered logical rows in every P0 table."""
    state = {}
    for table in P0_TABLES:
        table_info = connection.execute(
            f"PRAGMA table_info('{table}')"
        ).fetchall()
        if not table_info:
            raise ValueError(f"P0 database is missing required table: {table}")
        rows = connection.execute(
            f"SELECT * FROM {_quote_identifier(table)}"
        ).fetchall()
        canonical_rows = sorted(
            json.dumps(row, ensure_ascii=False, default=str, separators=(",", ":"))
            for row in rows
        )
        row_digest = hashlib.sha256(
            "\n".join(canonical_rows).encode("utf-8")
        ).hexdigest()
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
            "rows_sha256": row_digest,
        }
    return state


def _read_snapshot_rows(snapshot_dir: Path) -> tuple[list[str], list[dict[str, str]]]:
    csv_path = snapshot_dir / "state_us_averages.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames is None:
            raise ValueError("Benchmark snapshot CSV is missing its header")
        headers = list(reader.fieldnames)
        rows = list(reader)
    return headers, rows


def _verify_crosswalk_evidence(
    crosswalk_path: Path,
    snapshot_manifest: Mapping[str, Any],
    validation: Mapping[str, Any],
) -> Mapping[str, Any]:
    try:
        document = json.loads(crosswalk_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read benchmark crosswalk evidence: {exc}") from exc
    if not isinstance(document, Mapping):
        raise ValueError("Benchmark crosswalk must be a JSON object")
    evidence = document.get("evidence")
    if not isinstance(evidence, Mapping):
        raise ValueError("Benchmark crosswalk evidence is missing")
    if evidence.get("snapshot_retrieved_at_utc") != snapshot_manifest.get(
        "retrieved_at_utc"
    ):
        raise ValueError("Crosswalk evidence retrieval timestamp does not match snapshot")
    processing_dates = validation.get("processing_dates")
    if (
        not isinstance(processing_dates, list)
        or len(processing_dates) != 1
        or evidence.get("benchmark_processing_date") != processing_dates[0]
    ):
        raise ValueError("Crosswalk evidence processing date does not match snapshot")

    manifest_metadata = snapshot_manifest.get("source_metadata")
    evidence_metadata = evidence.get("source_metadata")
    if not isinstance(manifest_metadata, Mapping) or not isinstance(
        evidence_metadata, Mapping
    ):
        raise ValueError("Crosswalk evidence source metadata is missing")
    for field in ("issued", "modified", "released"):
        if evidence_metadata.get(field) != manifest_metadata.get(field):
            raise ValueError(
                f"Crosswalk evidence {field} does not match snapshot metadata"
            )

    manifest_files = snapshot_manifest.get("files")
    evidence_files = evidence.get("files")
    if not isinstance(manifest_files, Mapping) or not isinstance(
        evidence_files, Mapping
    ):
        raise ValueError("Crosswalk evidence file hashes are missing")
    for filename in (
        "metadata.json",
        "state_us_averages.csv",
        "nursing_home_data_dictionary.pdf",
    ):
        manifest_entry = manifest_files.get(filename)
        evidence_entry = evidence_files.get(filename)
        if not isinstance(manifest_entry, Mapping) or not isinstance(
            evidence_entry, Mapping
        ):
            raise ValueError(f"Crosswalk evidence is missing {filename}")
        for field in ("sha256", "byte_size"):
            if evidence_entry.get(field) != manifest_entry.get(field):
                raise ValueError(
                    f"Crosswalk evidence {filename} {field} does not match snapshot"
                )
    return document


def _create_state_table(
    connection: Any,
    headers: Sequence[str],
    rows: Sequence[Mapping[str, str | None]],
) -> None:
    column_sql = ", ".join(
        f"{_quote_identifier(header)} VARCHAR" for header in headers
    )
    connection.execute(f"CREATE TABLE state_us_averages ({column_sql})")
    placeholders = ", ".join("?" for _ in headers)
    insert_sql = (
        f"INSERT INTO state_us_averages VALUES ({placeholders})"
    )
    values = [
        tuple(row.get(header) or None for header in headers)
        for row in rows
    ]
    connection.executemany(insert_sql, values)


def _create_comparison_table(
    connection: Any,
    comparisons: Sequence[Mapping[str, Any]],
) -> None:
    definitions = ", ".join(
        f"{_quote_identifier(column)} VARCHAR" for column in COMPARISON_COLUMNS
    )
    connection.execute(f"CREATE TABLE benchmark_comparisons ({definitions})")
    placeholders = ", ".join("?" for _ in COMPARISON_COLUMNS)
    insert_sql = (
        f"INSERT INTO benchmark_comparisons VALUES ({placeholders})"
    )
    rows = []
    for comparison in comparisons:
        rows.append(
            tuple(
                str(comparison[column])
                if isinstance(comparison.get(column), Decimal)
                else comparison.get(column)
                for column in COMPARISON_COLUMNS
            )
        )
    if rows:
        connection.executemany(insert_sql, rows)


def _create_run_metadata_table(
    connection: Any,
    metadata: Mapping[str, Any],
) -> None:
    connection.execute(
        """
        CREATE TABLE benchmark_run_metadata (
            run_id VARCHAR,
            created_at_utc VARCHAR,
            source_dataset_id VARCHAR,
            target_ccn VARCHAR,
            snapshot_retrieved_at_utc VARCHAR,
            benchmark_processing_date VARCHAR,
            source_p0_database_path VARCHAR,
            source_p0_database_sha256 VARCHAR,
            crosswalk_path VARCHAR,
            crosswalk_sha256 VARCHAR,
            p1_row_count BIGINT,
            comparison_count BIGINT,
            comparable_count BIGINT,
            context_only_count BIGINT,
            suppressed_count BIGINT,
            p0_table_invariance_verified BOOLEAN
        )
        """
    )
    connection.execute(
        """
        INSERT INTO benchmark_run_metadata VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        """,
        [
            metadata["run_id"],
            metadata["created_at_utc"],
            DATASET_ID,
            TARGET_CCN,
            metadata["snapshot_retrieved_at_utc"],
            metadata["benchmark_processing_date"],
            metadata["source_p0_database_path"],
            metadata["source_p0_database_sha256"],
            metadata["crosswalk_path"],
            metadata["crosswalk_sha256"],
            metadata["p1_row_count"],
            metadata["comparison_count"],
            metadata["comparable_count"],
            metadata["context_only_count"],
            metadata["suppressed_count"],
            metadata["p0_table_invariance_verified"],
        ],
    )


def build_benchmark_database(
    source_database: str | Path,
    snapshot_dir: str | Path,
    crosswalk_path: str | Path,
    output_run_dir: str | Path,
) -> Path:
    """Create a new external benchmark-enriched copy; never alter the P0 source."""
    source = Path(source_database).expanduser().resolve()
    snapshot = Path(snapshot_dir).expanduser().resolve()
    crosswalk = Path(crosswalk_path).expanduser().resolve()
    target = Path(output_run_dir).expanduser().resolve()

    repository_root = Path(__file__).resolve().parents[2]
    if target == repository_root or target.is_relative_to(repository_root):
        raise ValueError("Benchmark database outputs must be stored outside the Git repository")
    if target.exists():
        raise FileExistsError(
            f"Benchmark database run already exists; refusing overwrite: {target}"
        )
    if not source.is_file():
        raise FileNotFoundError(f"P0 source database does not exist: {source}")
    if not crosswalk.is_file():
        raise FileNotFoundError(f"Benchmark crosswalk does not exist: {crosswalk}")
    if source == target or source.is_relative_to(target):
        raise ValueError("P0 source database cannot be inside the output run directory")
    wal_path = Path(f"{source}.wal")
    if wal_path.exists() and wal_path.stat().st_size:
        raise ValueError(
            "P0 source database has a non-empty DuckDB WAL; close/checkpoint it first"
        )

    source_hash_before = _sha256_file(source)
    source_connection = duckdb.connect(str(source), read_only=True)
    try:
        p0_before = _p0_database_state(source_connection)
        existing = source_connection.execute(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'main'
              AND table_name IN (?, ?, ?)
            """,
            list(BENCHMARK_TABLES),
        ).fetchall()
        if existing:
            raise ValueError(
                "P0 source database already contains benchmark tables; "
                "provide the unmodified TASK-0011 source"
            )
    finally:
        source_connection.close()

    validation = validate_state_us_averages_snapshot(snapshot)
    if validation.get("status") != "passed":
        raise ValueError(
            "Benchmark snapshot validation failed: "
            + "; ".join(validation.get("errors", []))
        )
    try:
        snapshot_manifest = json.loads(
            (snapshot / "manifest.json").read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read validated snapshot manifest: {exc}") from exc
    if not isinstance(snapshot_manifest, Mapping) or snapshot_manifest.get(
        "dataset_id"
    ) != DATASET_ID:
        raise ValueError(f"Snapshot manifest must identify {DATASET_ID}")

    _verify_crosswalk_evidence(crosswalk, snapshot_manifest, validation)
    headers, benchmark_rows = _read_snapshot_rows(snapshot)
    entries = load_benchmark_crosswalk(crosswalk, headers)
    crosswalk_hash = _sha256_file(crosswalk)
    snapshot_files = snapshot_manifest["files"]
    snapshot_processing_date = validation["processing_dates"][0]

    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(
            prefix=f".{target.name}.staging-",
            dir=target.parent,
        )
    )
    try:
        database_path = staging / "snf_quality_benchmarks.duckdb"
        connection = None
        try:
            shutil.copy2(source, database_path)
            if _sha256_file(database_path) != source_hash_before:
                raise RuntimeError("Copied P0 database hash differs from source baseline")
    
            connection = duckdb.connect(str(database_path))
            copied_p0_state = _p0_database_state(connection)
            if copied_p0_state != p0_before:
                raise RuntimeError("Copied P0 table schemas or logical rows differ from source")
    
            comparisons = compute_benchmark_comparisons(
                connection, benchmark_rows, entries
            )
            _create_state_table(connection, headers, benchmark_rows)
            _create_comparison_table(connection, comparisons)
    
            counts = {
                status: sum(
                    comparison["status"] == status for comparison in comparisons
                )
                for status in ("comparable", "context_only", "suppressed")
            }
            run_metadata = {
                "run_id": target.name,
                "created_at_utc": datetime.now(UTC).isoformat(),
                "snapshot_retrieved_at_utc": snapshot_manifest["retrieved_at_utc"],
                "benchmark_processing_date": snapshot_processing_date,
                "source_p0_database_path": str(source),
                "source_p0_database_sha256": source_hash_before,
                "crosswalk_path": str(crosswalk),
                "crosswalk_sha256": crosswalk_hash,
                "p1_row_count": len(benchmark_rows),
                "comparison_count": len(comparisons),
                "comparable_count": counts["comparable"],
                "context_only_count": counts["context_only"],
                "suppressed_count": counts["suppressed"],
                "p0_table_invariance_verified": True,
            }
            _create_run_metadata_table(connection, run_metadata)
    
            p0_after = _p0_database_state(connection)
            if p0_after != p0_before:
                raise RuntimeError(
                    "Benchmark enrichment changed a P0 table schema or logical row"
                )
        finally:
            if connection is not None:
                connection.close()
    
        source_hash_after = _sha256_file(source)
        if source_hash_after != source_hash_before:
            raise RuntimeError("P0 source database changed during benchmark enrichment")
    
        database_hash = _sha256_file(database_path)
        run_manifest = {
            "run_id": target.name,
            "created_at_utc": run_metadata["created_at_utc"],
            "source_dataset_id": DATASET_ID,
            "target_ccn": TARGET_CCN,
            "snapshot_directory": str(snapshot),
            "snapshot_retrieved_at_utc": snapshot_manifest["retrieved_at_utc"],
            "benchmark_processing_date": snapshot_processing_date,
            "snapshot_validation": validation,
            "source_files": {
                filename: {
                    "sha256": snapshot_files[filename]["sha256"],
                    "byte_size": snapshot_files[filename]["byte_size"],
                }
                for filename in (
                    "metadata.json",
                    "state_us_averages.csv",
                    "nursing_home_data_dictionary.pdf",
                )
            },
            "source_p0_database_path": str(source),
            "source_p0_database_sha256": source_hash_before,
            "source_p0_database_sha256_after": source_hash_after,
            "crosswalk_path": str(crosswalk),
            "crosswalk_sha256": crosswalk_hash,
            "crosswalk_entry_count": len(entries),
            "p1_row_count": len(benchmark_rows),
            "comparison_count": len(comparisons),
            "comparison_status_counts": counts,
            "p0_table_invariance_verified": p0_after == p0_before,
            "p0_table_state": p0_after,
            "output_database": database_path.name,
            "output_database_sha256": database_hash,
        }
        (staging / "run_manifest.json").write_text(
            json.dumps(run_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        if target.exists():
            raise FileExistsError(
                f"Benchmark database run appeared during publication; refusing overwrite: {target}"
            )
        try:
            os.rename(staging, target)
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
        return target / database_path.name
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build an external benchmark-enriched copy of the accepted P0 DuckDB."
    )
    parser.add_argument("--source-database", required=True)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--crosswalk", default="config/benchmark_crosswalk.json")
    parser.add_argument("--output-dir", default=DEFAULT_BENCHMARK_OUTPUT_DIR)
    args = parser.parse_args(argv)

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    output_run_dir = Path(args.output_dir).expanduser() / run_id
    try:
        database = build_benchmark_database(
            args.source_database,
            args.snapshot,
            args.crosswalk,
            output_run_dir,
        )
    except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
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
                "comparison_status_counts": manifest["comparison_status_counts"],
                "p0_table_invariance_verified": manifest[
                    "p0_table_invariance_verified"
                ],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
