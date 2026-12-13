from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

SOURCES = {
    "djen-97ju": "mds_quality_measures",
    "ijh5-nb2v": "medicare_claims_quality_measures",
    "qmdc-9999": "data_collection_intervals",
    "4pq5-n9py": "provider_information",
}

HASH_FIELDS = (
    "bronze_manifest_sha256",
    "bronze_metadata_sha256",
    "bronze_page_sha256",
    "source_record_sha256",
)

TEXT_FIELDS = (
    "bronze_snapshot_id",
    "bronze_page_file",
)

LINEAGE_FIELDS = set(HASH_FIELDS + TEXT_FIELDS) | {
    "bronze_page_offset",
    "bronze_record_index",
}


def _read_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_bytes())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {label}: {exc}") from exc


def _validate_lineage(record: dict[str, Any]) -> None:
    missing = LINEAGE_FIELDS - record.keys()
    if missing:
        raise ValueError(f"Missing lineage fields: {sorted(missing)}")

    for field in HASH_FIELDS:
        value = record[field]
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError(f"Invalid lineage hash: {field}")

    for field in TEXT_FIELDS:
        if not isinstance(record[field], str) or not record[field].strip():
            raise ValueError(f"Invalid lineage reference: {field}")

    page = PurePosixPath(record["bronze_page_file"])
    if page.is_absolute() or ".." in page.parts or "\\" in record["bronze_page_file"]:
        raise ValueError("Unsafe Bronze page lineage path")

    for field in ("bronze_page_offset", "bronze_record_index"):
        if type(record[field]) is not int or record[field] < 0:
            raise ValueError(f"Invalid lineage position: {field}")

    if not isinstance(record.get("value_states"), dict):
        raise ValueError("Record value_states must be an object")
    if not isinstance(record.get("source_attributes"), dict):
        raise ValueError("Record source_attributes must be an object")


def read_silver_run(silver_run_dir: str | Path) -> dict[str, Any]:
    """Validate and read one complete Silver run without modifying its files."""
    root = Path(silver_run_dir).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Silver run directory does not exist: {root}")

    manifest = _read_json(root / "manifest.json", "Silver manifest")
    if not isinstance(manifest, dict):
        raise ValueError("Silver manifest must be an object")

    run_id = manifest.get("silver_run_id")
    schema_version = manifest.get("silver_schema_version")
    transformation_version = manifest.get("transformation_version")
    if not all(
        isinstance(value, str) and value.strip()
        for value in (run_id, schema_version, transformation_version)
    ):
        raise ValueError("Silver manifest is missing run or version metadata")

    bronze_snapshot_id = manifest.get("bronze_snapshot_id")
    bronze_manifest_sha256 = manifest.get("bronze_manifest_sha256")
    if (
        not isinstance(bronze_snapshot_id, str)
        or not bronze_snapshot_id.strip()
        or not isinstance(bronze_manifest_sha256, str)
        or not re.fullmatch(r"[0-9a-f]{64}", bronze_manifest_sha256)
    ):
        raise ValueError("Silver manifest has invalid Bronze lineage")

    validation = _read_json(root / "validation.json", "Silver validation report")
    if not isinstance(validation, dict):
        raise ValueError("Silver validation report must be an object")
    if manifest.get("bronze_validation") != validation:
        raise ValueError("Silver validation report does not match manifest")
    if validation.get("status") not in {"passed", "passed_with_warnings"}:
        raise ValueError("Bronze validation did not pass")
    if validation.get("errors") != [] or not isinstance(validation.get("warnings"), list):
        raise ValueError("Bronze validation report has invalid errors or warnings")

    outputs = manifest.get("outputs")
    if not isinstance(outputs, list) or len(outputs) != len(SOURCES):
        raise ValueError("Silver manifest must contain exactly four source outputs")

    output_by_dataset = {}
    for output in outputs:
        if not isinstance(output, dict):
            raise ValueError("Silver output entry must be an object")
        dataset_id = output.get("dataset_id")
        if dataset_id not in SOURCES or dataset_id in output_by_dataset:
            raise ValueError(f"Unknown or duplicate Silver dataset: {dataset_id!r}")
        output_by_dataset[dataset_id] = output

    if set(output_by_dataset) != set(SOURCES):
        raise ValueError("Silver manifest is missing an approved source dataset")
    if "source_count" in manifest and manifest["source_count"] != len(SOURCES):
        raise ValueError("Silver manifest source_count mismatch")

    records_by_dataset = {}
    for dataset_id, source_name in SOURCES.items():
        output = output_by_dataset[dataset_id]
        filename = output.get("file")
        expected_filename = f"{source_name}.jsonl"
        if filename != expected_filename:
            raise ValueError(f"Unexpected output file for dataset {dataset_id}")

        relative = PurePosixPath(filename)
        if relative.is_absolute() or ".." in relative.parts or "\\" in filename:
            raise ValueError(f"Unsafe Silver output path: {filename!r}")
        path = (root / Path(*relative.parts)).resolve()
        if not path.is_relative_to(root):
            raise ValueError(f"Silver output escapes run directory: {filename!r}")

        row_count = output.get("row_count")
        byte_size = output.get("byte_size")
        expected_hash = output.get("sha256")
        if type(row_count) is not int or row_count < 0:
            raise ValueError(f"Invalid row_count for {dataset_id}")
        if type(byte_size) is not int or byte_size < 0:
            raise ValueError(f"Invalid byte_size for {dataset_id}")
        if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
            raise ValueError(f"Invalid SHA-256 in manifest for {dataset_id}")

        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot read Silver output {filename}: {exc}") from exc

        if hashlib.sha256(raw).hexdigest() != expected_hash:
            raise ValueError(f"SHA-256 mismatch for Silver output {filename}")
        if len(raw) != byte_size:
            raise ValueError(f"Byte size mismatch for Silver output {filename}")

        records = []
        for line_number, line in enumerate(raw.splitlines(), start=1):
            try:
                record = json.loads(line)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError(f"Invalid JSONL in {filename}, line {line_number}: {exc}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"Silver record must be an object: {filename}:{line_number}")
            if record.get("source_dataset_id") != dataset_id:
                raise ValueError(f"Record dataset ID mismatch in {filename}:{line_number}")
            if record.get("source_name") != source_name:
                raise ValueError(f"Record source name mismatch in {filename}:{line_number}")
            if record.get("silver_schema_version") != schema_version:
                raise ValueError(f"Silver schema version mismatch in {filename}:{line_number}")
            if record.get("transformation_version") != transformation_version:
                raise ValueError(f"Transformation version mismatch in {filename}:{line_number}")
            if (
                record.get("bronze_snapshot_id") != bronze_snapshot_id
                or record.get("bronze_manifest_sha256") != bronze_manifest_sha256
            ):
                raise ValueError(f"Bronze lineage mismatch in {filename}:{line_number}")

            _validate_lineage(record)
            records.append(record)

        if len(records) != row_count:
            raise ValueError(f"Row count mismatch for Silver output {filename}")
        records_by_dataset[dataset_id] = records

    return {
        "manifest": manifest,
        "validation": validation,
        "records_by_dataset": records_by_dataset,
    }


def load_silver_records(
    connection: Any,
    records_by_dataset: dict[str, list[dict[str, Any]]],
) -> None:
    """Load validated Silver records into four separate DuckDB source tables."""
    common = {
        "source_dataset_id": "VARCHAR",
        "source_name": "VARCHAR",
        "silver_schema_version": "VARCHAR",
        "transformation_version": "VARCHAR",
        "ccn": "VARCHAR",
        "provider_name": "VARCHAR",
        "provider_address": "VARCHAR",
        "city": "VARCHAR",
        "state": "VARCHAR",
        "postal_code": "VARCHAR",
        "source_location": "VARCHAR",
        "measure_code": "VARCHAR",
        "measure_description": "VARCHAR",
        "resident_type": "VARCHAR",
        "published_measure_period": "VARCHAR",
        "source_processing_date": "VARCHAR",
        "included_in_five_star_rating": "VARCHAR",
        "period_start": "DATE",
        "period_end": "DATE",
        "specification_resolution_status": "VARCHAR",
        "specification_crosswalk_reference": "VARCHAR",
        "value_states": "JSON",
        "source_attributes": "JSON",
        "lineage": "JSON",
        "source_record_sha256": "VARCHAR",
        "record_json": "JSON",
    }

    family_columns = {
        "djen-97ju": {
            **common,
            "q1_score": "VARCHAR",
            "q2_score": "VARCHAR",
            "q3_score": "VARCHAR",
            "q4_score": "VARCHAR",
            "q1_footnote": "VARCHAR",
            "q2_footnote": "VARCHAR",
            "q3_footnote": "VARCHAR",
            "q4_footnote": "VARCHAR",
            "four_quarter_average_score": "VARCHAR",
            "four_quarter_average_footnote": "VARCHAR",
        },
        "ijh5-nb2v": {
            **common,
            "adjusted_score": "VARCHAR",
            "observed_score": "VARCHAR",
            "expected_score": "VARCHAR",
            "score_footnote": "VARCHAR",
        },
        "qmdc-9999": {
            "source_dataset_id": "VARCHAR",
            "source_name": "VARCHAR",
            "silver_schema_version": "VARCHAR",
            "transformation_version": "VARCHAR",
            "measure_code": "VARCHAR",
            "measure_description": "VARCHAR",
            "collection_period_start_raw": "VARCHAR",
            "collection_period_end_raw": "VARCHAR",
            "collection_period_start": "DATE",
            "collection_period_end": "DATE",
            "measure_date_range": "VARCHAR",
            "source_processing_date": "VARCHAR",
            "value_states": "JSON",
            "source_attributes": "JSON",
            "lineage": "JSON",
            "source_record_sha256": "VARCHAR",
            "record_json": "JSON",
        },
        "4pq5-n9py": {
            "source_dataset_id": "VARCHAR",
            "source_name": "VARCHAR",
            "silver_schema_version": "VARCHAR",
            "transformation_version": "VARCHAR",
            "ccn": "VARCHAR",
            "provider_name": "VARCHAR",
            "provider_address": "VARCHAR",
            "city": "VARCHAR",
            "state": "VARCHAR",
            "postal_code": "VARCHAR",
            "source_processing_date": "VARCHAR",
            "certified_bed_count": "VARCHAR",
            "overall_rating": "VARCHAR",
            "health_inspection_rating": "VARCHAR",
            "quality_measure_rating": "VARCHAR",
            "staffing_rating": "VARCHAR",
            "value_states": "JSON",
            "source_attributes": "JSON",
            "lineage": "JSON",
            "source_record_sha256": "VARCHAR",
            "record_json": "JSON",
        },
    }

    table_names = {dataset_id: SOURCES[dataset_id] for dataset_id in SOURCES}

    if set(records_by_dataset) != set(SOURCES):
        raise ValueError("Expected exactly the four approved Silver datasets")

    def nested(record: dict[str, Any], path: str) -> Any:
        value: Any = record
        for part in path.split("."):
            if not isinstance(value, dict):
                return None
            value = value.get(part)
        return value

    def row_values(dataset_id: str, record: dict[str, Any]) -> dict[str, Any]:
        values = {
            field: record.get(field)
            for field in family_columns[dataset_id]
            if field not in {"value_states", "source_attributes", "lineage", "record_json"}
        }

        if dataset_id == "djen-97ju":
            for quarter in range(1, 5):
                values[f"q{quarter}_score"] = nested(record, f"quarterly_scores.q{quarter}")
                values[f"q{quarter}_footnote"] = nested(record, f"quarterly_footnotes.q{quarter}")
            values["four_quarter_average_footnote"] = record.get("four_quarter_average_footnote")

        lineage = {field: record.get(field) for field in sorted(LINEAGE_FIELDS)}
        values["value_states"] = json.dumps(record.get("value_states", {}))
        values["source_attributes"] = json.dumps(record.get("source_attributes", {}))
        values["lineage"] = json.dumps(lineage)
        values["record_json"] = json.dumps(record, ensure_ascii=False)
        return values

    for dataset_id, table in table_names.items():
        columns = family_columns[dataset_id]
        definitions = ", ".join(f'"{name}" {kind}' for name, kind in columns.items())
        connection.execute(f'CREATE TABLE "{table}" ({definitions})')

        records = records_by_dataset[dataset_id]
        if not records:
            continue

        names = list(columns)
        quoted_names = ", ".join(f'"{name}"' for name in names)
        placeholders = ", ".join(
            "CAST(? AS JSON)"
            if name in {"value_states", "source_attributes", "lineage", "record_json"}
            else "?"
            for name in names
        )
        rows = []
        for record in records:
            if record.get("source_dataset_id") != dataset_id:
                raise ValueError(f"Record dataset mismatch while loading {dataset_id}")
            values = row_values(dataset_id, record)
            rows.append(tuple(values.get(name) for name in names))

        connection.executemany(
            f'INSERT INTO "{table}" ({quoted_names}) VALUES ({placeholders})',
            rows,
        )


def validate_analytical_store(
    connection: Any,
    expected_ccn: str = "525554",
) -> dict[str, Any]:
    """Validate facility integrity and report source-family interval diagnostics."""
    if not isinstance(expected_ccn, str) or not expected_ccn.strip():
        raise ValueError("Expected facility CCN must be a non-empty string")

    measure_tables = {
        "mds": "mds_quality_measures",
        "claims": "medicare_claims_quality_measures",
    }
    natural_key = (
        "ccn",
        "measure_code",
        "resident_type",
        "published_measure_period",
    )

    missing_provider_ccn = connection.execute(
        """
        SELECT COUNT(*)
        FROM provider_information
        WHERE ccn IS NULL OR trim(ccn) = ''
        """
    ).fetchone()[0]

    if missing_provider_ccn:
        raise ValueError(
            f"provider CCN is missing or blank in {missing_provider_ccn} provider rows"
        )

    duplicate_provider = connection.execute(
        """
        SELECT ccn, COUNT(*)
        FROM provider_information
        GROUP BY ccn
        HAVING COUNT(*) > 1
        LIMIT 1
        """
    ).fetchone()

    if duplicate_provider:
        raise ValueError(
            f"Expected exactly one provider profile per CCN; "
            f"duplicate provider CCN: {duplicate_provider[0]}"
        )

    provider_count = connection.execute(
        """
        SELECT COUNT(*)
        FROM provider_information
        WHERE ccn = ?
        """,
        [expected_ccn],
    ).fetchone()[0]

    if provider_count != 1:
        raise ValueError(
            f"Expected exactly one provider profile for facility CCN "
            f"{expected_ccn}; found {provider_count}"
        )

    measure_row_counts = {}
    measure_codes = {}

    for family, table in measure_tables.items():
        invalid_key = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM "{table}"
            WHERE ccn IS NULL OR trim(ccn) = ''
               OR measure_code IS NULL OR trim(measure_code) = ''
               OR resident_type IS NULL OR trim(resident_type) = ''
               OR published_measure_period IS NULL
               OR trim(published_measure_period) = ''
            """
        ).fetchone()[0]

        if invalid_key:
            raise ValueError(f"{table} contains {invalid_key} rows with incomplete natural keys")

        wrong_ccn = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM "{table}"
            WHERE ccn <> ? OR ccn IS NULL
            """,
            [expected_ccn],
        ).fetchone()[0]

        if wrong_ccn:
            raise ValueError(f"{table} contains rows outside facility CCN {expected_ccn}")

        duplicate = connection.execute(
            f"""
            SELECT {", ".join(natural_key)}, COUNT(*)
            FROM "{table}"
            GROUP BY {", ".join(natural_key)}
            HAVING COUNT(*) > 1
            LIMIT 1
            """
        ).fetchone()

        if duplicate:
            raise ValueError(f"{table} contains a duplicate natural key: {duplicate}")

        measure_row_counts[family] = connection.execute(
            f'SELECT COUNT(*) FROM "{table}"'
        ).fetchone()[0]

        measure_codes[family] = {
            row[0]
            for row in connection.execute(
                f"""
                SELECT DISTINCT measure_code
                FROM "{table}"
                WHERE measure_code IS NOT NULL AND trim(measure_code) <> ''
                """
            ).fetchall()
        }

    intervals_with_ccn = connection.execute(
        """
        SELECT COUNT(*)
        FROM data_collection_intervals
        WHERE NULLIF(trim(json_extract_string(record_json, '$.ccn')), '')
              IS NOT NULL
        """
    ).fetchone()[0]

    if intervals_with_ccn:
        raise ValueError("collection intervals must not include facility CCN")

    interval_rows = connection.execute(
        """
        SELECT measure_code, COUNT(*)
        FROM data_collection_intervals
        WHERE measure_code IS NOT NULL AND trim(measure_code) <> ''
        GROUP BY measure_code
        ORDER BY measure_code
        """
    ).fetchall()

    interval_counts = {code: count for code, count in interval_rows}
    interval_codes = set(interval_counts)

    measure_code_diagnostics = {
        family: {
            "matched_interval_codes": sorted(codes & interval_codes),
            "unmatched_measure_codes": sorted(codes - interval_codes),
        }
        for family, codes in measure_codes.items()
    }

    interval_diagnostics = {
        "row_count": connection.execute(
            "SELECT COUNT(*) FROM data_collection_intervals"
        ).fetchone()[0],
        "missing_measure_code_row_count": connection.execute(
            """
            SELECT COUNT(*)
            FROM data_collection_intervals
            WHERE measure_code IS NULL OR trim(measure_code) = ''
            """
        ).fetchone()[0],
        "counts_by_measure_code": interval_counts,
        "multiple_interval_codes": sorted(
            code for code, count in interval_counts.items() if count > 1
        ),
    }

    return {
        "ccn": expected_ccn,
        "provider_row_count": provider_count,
        "measure_row_counts": measure_row_counts,
        "measure_code_diagnostics": measure_code_diagnostics,
        "interval_diagnostics": interval_diagnostics,
    }


def build_analytical_store(
    silver_run_dir: str | Path,
    output_run_dir: str | Path,
) -> Path:
    """Build, validate, and atomically publish one DuckDB analytical run."""
    import os
    import shutil
    import tempfile
    from datetime import UTC, datetime

    import duckdb

    silver_root = Path(silver_run_dir).expanduser().resolve()
    output = Path(output_run_dir).expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[2]

    if output.exists():
        raise FileExistsError(f"Analytical run already exists: {output}")
    if output == repository_root or output.is_relative_to(repository_root):
        raise ValueError("Analytical output must be outside the Git repository")
    if not output.name:
        raise ValueError("Analytical output directory must have a run ID")

    silver = read_silver_run(silver_root)
    silver_manifest = silver["manifest"]
    silver_manifest_sha256 = hashlib.sha256(
        (silver_root / "manifest.json").read_bytes()
    ).hexdigest()

    input_files = {
        item["dataset_id"]: {
            "file": item["file"],
            "sha256": item["sha256"],
            "byte_size": item["byte_size"],
            "row_count": item["row_count"],
        }
        for item in silver_manifest["outputs"]
    }

    run_timestamp = datetime.now(UTC).isoformat()
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(
            prefix=f".{output.name}.staging-",
            dir=output.parent,
        )
    )
    database_path = staging / "snf_quality.duckdb"
    connection = None

    try:
        connection = duckdb.connect(str(database_path))
        connection.execute("BEGIN TRANSACTION")

        load_silver_records(
            connection,
            silver["records_by_dataset"],
        )
        validation_results = validate_analytical_store(connection)

        table_counts = {
            table: connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            for table in SOURCES.values()
        }

        connection.execute(
            """
            CREATE TABLE analytical_run_metadata (
                run_id VARCHAR,
                silver_run_id VARCHAR,
                silver_manifest_sha256 VARCHAR,
                silver_schema_version VARCHAR,
                transformation_version VARCHAR,
                duckdb_version VARCHAR,
                run_timestamp VARCHAR,
                input_files JSON,
                bronze_validation JSON,
                table_counts JSON,
                validation_results JSON
            )
            """
        )

        metadata = (
            output.name,
            silver_manifest["silver_run_id"],
            silver_manifest_sha256,
            silver_manifest["silver_schema_version"],
            silver_manifest["transformation_version"],
            duckdb.__version__,
            run_timestamp,
            json.dumps(input_files, sort_keys=True),
            json.dumps(silver["validation"], sort_keys=True),
            json.dumps(table_counts, sort_keys=True),
            json.dumps(validation_results, sort_keys=True),
        )
        connection.execute(
            """
            INSERT INTO analytical_run_metadata VALUES (
                ?, ?, ?, ?, ?, ?, ?,
                CAST(? AS JSON), CAST(? AS JSON), CAST(? AS JSON),
                CAST(? AS JSON)
            )
            """,
            metadata,
        )

        connection.execute("COMMIT")
        connection.close()
        connection = None

        validation_report = {
            "status": "passed",
            "bronze_validation": silver["validation"],
            "analytical_validation": validation_results,
        }
        validation_path = staging / "validation.json"
        validation_path.write_text(
            json.dumps(
                validation_report,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )

        database_bytes = database_path.read_bytes()
        run_manifest = {
            "analytical_run_id": output.name,
            "run_timestamp": run_timestamp,
            "silver_run_id": silver_manifest["silver_run_id"],
            "silver_manifest_sha256": silver_manifest_sha256,
            "silver_schema_version": silver_manifest["silver_schema_version"],
            "transformation_version": silver_manifest["transformation_version"],
            "duckdb_version": duckdb.__version__,
            "input_files": input_files,
            "bronze_validation": silver["validation"],
            "table_counts": table_counts,
            "validation_results": validation_results,
            "database": {
                "file": database_path.name,
                "path": str(output / database_path.name),
                "byte_size": len(database_bytes),
                "sha256": hashlib.sha256(database_bytes).hexdigest(),
            },
        }
        (staging / "manifest.json").write_text(
            json.dumps(
                run_manifest,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )

        if output.exists():
            raise FileExistsError(f"Analytical run already exists: {output}")

        os.rename(staging, output)
        return output

    except BaseException:
        if connection is not None:
            try:
                connection.execute("ROLLBACK")
            except Exception:
                pass
            try:
                connection.close()
            except Exception:
                pass

        shutil.rmtree(staging, ignore_errors=True)
        raise
