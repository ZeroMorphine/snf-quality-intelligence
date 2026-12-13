import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from snf_quality_intelligence.cms_duckdb import read_silver_run

SOURCES = {
    "djen-97ju": (
        "mds_quality_measures",
        {
            "ccn": "525554",
            "measure_code": "401",
            "resident_type": "Long Stay",
            "published_measure_period": "2025Q3-2026Q2",
            "quarterly_scores": {"q1": "0", "q2": "", "q3": None, "q4": "3"},
        },
    ),
    "ijh5-nb2v": (
        "medicare_claims_quality_measures",
        {
            "ccn": "525554",
            "measure_code": "521",
            "resident_type": "Short Stay",
            "published_measure_period": "20250401-20260331",
            "adjusted_score": "0",
            "observed_score": "2",
            "expected_score": "3",
        },
    ),
    "qmdc-9999": (
        "data_collection_intervals",
        {
            "ccn": None,
            "measure_code": "004",
            "collection_period_start": "2023-10-01",
            "collection_period_end": "2025-09-30",
            "measure_date_range": "",
        },
    ),
    "4pq5-n9py": (
        "provider_information",
        {
            "ccn": "525554",
            "provider_name": "Bethel Home",
        },
    ),
}

VALIDATION = {
    "status": "passed_with_warnings",
    "errors": [],
    "warnings": [{"source_id": "djen-97ju", "message": "Synthetic warning"}],
}


def build_silver_run(root: Path) -> dict:
    root.mkdir(parents=True)
    records = {}
    outputs = []

    for dataset_id, (name, fields) in SOURCES.items():
        record = {
            "silver_schema_version": "1.0",
            "transformation_version": "1.0",
            "source_dataset_id": dataset_id,
            "source_name": name,
            **fields,
            "bronze_snapshot_id": "snapshot-001",
            "bronze_manifest_sha256": "a" * 64,
            "bronze_metadata_sha256": "b" * 64,
            "bronze_page_file": f"{name}/pages/000000.json",
            "bronze_page_sha256": "c" * 64,
            "bronze_page_offset": 0,
            "bronze_record_index": 0,
            "source_record_sha256": "d" * 64,
            "value_states": {"example_score": "present"},
            "source_attributes": {"unmapped_field": "preserve-me"},
        }
        if dataset_id == "qmdc-9999":
            record["value_states"]["ccn"] = "not_applicable"

        records[dataset_id] = record
        raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        filename = f"{name}.jsonl"
        (root / filename).write_bytes(raw)
        outputs.append(
            {
                "dataset_id": dataset_id,
                "file": filename,
                "row_count": 1,
                "byte_size": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )

    (root / "validation.json").write_text(json.dumps(VALIDATION))
    manifest = {
        "silver_run_id": root.name,
        "silver_schema_version": "1.0",
        "transformation_version": "1.0",
        "bronze_snapshot_id": "snapshot-001",
        "bronze_manifest_sha256": "a" * 64,
        "bronze_validation": VALIDATION,
        "outputs": outputs,
    }
    (root / "manifest.json").write_text(json.dumps(manifest))
    return records


def load_manifest(root: Path) -> dict:
    return json.loads((root / "manifest.json").read_text())


def save_manifest(root: Path, manifest: dict) -> None:
    (root / "manifest.json").write_text(json.dumps(manifest))


def test_read_preserves_all_four_source_families(tmp_path: Path) -> None:
    expected = build_silver_run(tmp_path / "silver")
    result = read_silver_run(tmp_path / "silver")

    assert set(result["records_by_dataset"]) == set(SOURCES)
    for dataset_id, record in expected.items():
        assert result["records_by_dataset"][dataset_id] == [record]

    assert result["validation"] == VALIDATION
    assert result["records_by_dataset"]["ijh5-nb2v"][0]["adjusted_score"] == "0"
    assert result["records_by_dataset"]["djen-97ju"][0]["value_states"]
    assert result["records_by_dataset"]["4pq5-n9py"][0]["source_attributes"] == {
        "unmapped_field": "preserve-me"
    }


def test_rejects_output_hash_mismatch(tmp_path: Path) -> None:
    build_silver_run(tmp_path / "silver")
    output = tmp_path / "silver" / "mds_quality_measures.jsonl"
    output.write_text(output.read_text() + " ")
    with pytest.raises(ValueError, match="SHA-256"):
        read_silver_run(tmp_path / "silver")


@pytest.mark.parametrize(
    "field,value",
    [
        ("row_count", 2),
        ("byte_size", 1),
    ],
)
def test_rejects_output_manifest_metadata_mismatch(tmp_path: Path, field: str, value: int) -> None:
    root = tmp_path / "silver"
    build_silver_run(root)
    manifest = load_manifest(root)
    manifest["outputs"][0][field] = value
    save_manifest(root, manifest)

    with pytest.raises(ValueError):
        read_silver_run(root)


def test_rejects_record_from_wrong_source_file(tmp_path: Path) -> None:
    root = tmp_path / "silver"
    build_silver_run(root)
    output = root / "mds_quality_measures.jsonl"
    record = json.loads(output.read_text())
    record["source_dataset_id"] = "ijh5-nb2v"
    raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    output.write_bytes(raw)

    manifest = load_manifest(root)
    manifest["outputs"][0]["byte_size"] = len(raw)
    manifest["outputs"][0]["sha256"] = hashlib.sha256(raw).hexdigest()
    save_manifest(root, manifest)

    with pytest.raises(ValueError, match="dataset"):
        read_silver_run(root)


def test_rejects_failed_bronze_validation(tmp_path: Path) -> None:
    root = tmp_path / "silver"
    build_silver_run(root)
    validation = {**VALIDATION, "status": "failed"}
    (root / "validation.json").write_text(json.dumps(validation))
    manifest = load_manifest(root)
    manifest["bronze_validation"] = validation
    save_manifest(root, manifest)

    with pytest.raises(ValueError, match="validation"):
        read_silver_run(root)


def test_rejects_missing_lineage(tmp_path: Path) -> None:
    root = tmp_path / "silver"
    build_silver_run(root)
    output = root / "provider_information.jsonl"
    record = json.loads(output.read_text())
    del record["source_record_sha256"]
    raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    output.write_bytes(raw)

    manifest = load_manifest(root)
    provider_output = next(
        item for item in manifest["outputs"] if item["dataset_id"] == "4pq5-n9py"
    )
    provider_output["byte_size"] = len(raw)
    provider_output["sha256"] = hashlib.sha256(raw).hexdigest()
    save_manifest(root, manifest)

    with pytest.raises(ValueError, match="lineage"):
        read_silver_run(root)


@pytest.mark.parametrize(
    "field",
    [
        "silver_schema_version",
        "transformation_version",
    ],
)
def test_rejects_record_version_mismatch(tmp_path: Path, field: str) -> None:
    root = tmp_path / "silver"
    build_silver_run(root)
    output = root / "provider_information.jsonl"
    record = json.loads(output.read_text())
    record[field] = "99.0"
    raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    output.write_bytes(raw)

    manifest = load_manifest(root)
    provider_output = next(
        item for item in manifest["outputs"] if item["dataset_id"] == "4pq5-n9py"
    )
    provider_output["byte_size"] = len(raw)
    provider_output["sha256"] = hashlib.sha256(raw).hexdigest()
    save_manifest(root, manifest)

    with pytest.raises(ValueError, match="version"):
        read_silver_run(root)


def test_rejects_validation_report_mismatch(tmp_path: Path) -> None:
    root = tmp_path / "silver"
    build_silver_run(root)
    altered = {**VALIDATION, "warnings": []}
    (root / "validation.json").write_text(json.dumps(altered))

    with pytest.raises(ValueError, match="validation"):
        read_silver_run(root)


@pytest.mark.parametrize(
    "field,value",
    [
        ("bronze_snapshot_id", "different-snapshot"),
        ("bronze_manifest_sha256", "e" * 64),
    ],
)
def test_rejects_record_with_mismatched_bronze_lineage(
    tmp_path: Path, field: str, value: str
) -> None:
    root = tmp_path / "silver"
    build_silver_run(root)
    output = root / "provider_information.jsonl"
    record = json.loads(output.read_text())
    record[field] = value
    raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    output.write_bytes(raw)

    manifest = load_manifest(root)
    manifest["bronze_snapshot_id"] = "snapshot-001"
    manifest["bronze_manifest_sha256"] = "a" * 64
    provider_output = next(
        item for item in manifest["outputs"] if item["dataset_id"] == "4pq5-n9py"
    )
    provider_output["byte_size"] = len(raw)
    provider_output["sha256"] = hashlib.sha256(raw).hexdigest()
    save_manifest(root, manifest)

    with pytest.raises(ValueError, match="Bronze lineage"):
        read_silver_run(root)


def test_loader_creates_four_separate_source_tables(tmp_path: Path) -> None:
    import duckdb

    from snf_quality_intelligence.cms_duckdb import load_silver_records

    build_silver_run(tmp_path / "silver")
    records = read_silver_run(tmp_path / "silver")["records_by_dataset"]
    connection = duckdb.connect(":memory:")
    try:
        load_silver_records(connection, records)

        tables = {row[0] for row in connection.execute("SHOW TABLES").fetchall()}
        assert tables == {
            "mds_quality_measures",
            "medicare_claims_quality_measures",
            "data_collection_intervals",
            "provider_information",
        }
        for table in tables:
            assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 1
    finally:
        connection.close()


def test_loader_preserves_string_scores_and_queryable_json(
    tmp_path: Path,
) -> None:
    import duckdb

    from snf_quality_intelligence.cms_duckdb import load_silver_records

    expected = build_silver_run(tmp_path / "silver")
    records = read_silver_run(tmp_path / "silver")["records_by_dataset"]
    connection = duckdb.connect(":memory:")
    try:
        load_silver_records(connection, records)

        row = connection.execute("""
            SELECT ccn, q1_score, q2_score, q3_score,
                   value_states, source_attributes, lineage, record_json
            FROM mds_quality_measures
        """).fetchone()

        assert row[:4] == ("525554", "0", "", None)
        assert json.loads(row[4])["example_score"] == "present"
        assert json.loads(row[5])["unmapped_field"] == "preserve-me"
        assert json.loads(row[6])["bronze_snapshot_id"] == "snapshot-001"
        assert json.loads(row[7]) == expected["djen-97ju"]
    finally:
        connection.close()


def test_loader_preserves_claims_intervals_and_provider_contracts(
    tmp_path: Path,
) -> None:
    import duckdb

    from snf_quality_intelligence.cms_duckdb import load_silver_records

    expected = build_silver_run(tmp_path / "silver")
    records = read_silver_run(tmp_path / "silver")["records_by_dataset"]
    connection = duckdb.connect(":memory:")

    try:
        load_silver_records(connection, records)

        claims = connection.execute("""
            SELECT ccn, measure_code, adjusted_score,
                   observed_score, expected_score, record_json
            FROM medicare_claims_quality_measures
        """).fetchone()
        assert claims[:5] == ("525554", "521", "0", "2", "3")
        assert json.loads(claims[5]) == expected["ijh5-nb2v"]

        interval_columns = {
            row[0] for row in connection.execute("DESCRIBE data_collection_intervals").fetchall()
        }
        assert "ccn" not in interval_columns

        interval = connection.execute("""
            SELECT measure_code, collection_period_start,
                   collection_period_end, measure_date_range,
                   value_states, record_json
            FROM data_collection_intervals
        """).fetchone()
        assert interval[:4] == (
            "004",
            # DuckDB returns Python date objects for DATE columns.
            date(2023, 10, 1),
            date(2025, 9, 30),
            "",
        )
        assert json.loads(interval[4])["ccn"] == "not_applicable"
        assert json.loads(interval[5]) == expected["qmdc-9999"]

        provider = connection.execute("""
            SELECT ccn, provider_name, source_attributes, lineage, record_json
            FROM provider_information
        """).fetchone()
        assert provider[:2] == ("525554", "Bethel Home")
        assert json.loads(provider[2])["unmapped_field"] == "preserve-me"
        assert json.loads(provider[3])["bronze_snapshot_id"] == "snapshot-001"
        assert json.loads(provider[4]) == expected["4pq5-n9py"]
    finally:
        connection.close()


def _load_test_store(tmp_path: Path, mutate=None):
    import duckdb

    from snf_quality_intelligence.cms_duckdb import load_silver_records

    build_silver_run(tmp_path / "silver")
    records = read_silver_run(tmp_path / "silver")["records_by_dataset"]
    if mutate is not None:
        mutate(records)

    connection = duckdb.connect(":memory:")
    load_silver_records(connection, records)
    return connection


def test_analytical_store_reports_facility_and_measure_diagnostics(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    connection = _load_test_store(tmp_path)
    try:
        result = validate_analytical_store(connection)

        assert result["ccn"] == "525554"
        assert result["provider_row_count"] == 1
        assert result["measure_row_counts"] == {"mds": 1, "claims": 1}
        assert result["measure_code_diagnostics"] == {
            "mds": {
                "matched_interval_codes": [],
                "unmatched_measure_codes": ["401"],
            },
            "claims": {
                "matched_interval_codes": [],
                "unmatched_measure_codes": ["521"],
            },
        }
        assert result["interval_diagnostics"] == {
            "row_count": 1,
            "missing_measure_code_row_count": 0,
            "counts_by_measure_code": {"004": 1},
            "multiple_interval_codes": [],
        }
    finally:
        connection.close()


@pytest.mark.parametrize("dataset_id", ["djen-97ju", "ijh5-nb2v"])
def test_analytical_store_rejects_duplicate_measure_natural_keys(
    tmp_path: Path,
    dataset_id: str,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def duplicate(records):
        records[dataset_id].append(records[dataset_id][0].copy())

    connection = _load_test_store(tmp_path, duplicate)
    try:
        with pytest.raises(ValueError, match="duplicate natural key"):
            validate_analytical_store(connection)
    finally:
        connection.close()


def test_analytical_store_rejects_duplicate_provider_profiles(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def duplicate(records):
        records["4pq5-n9py"].append(records["4pq5-n9py"][0].copy())

    connection = _load_test_store(tmp_path, duplicate)
    try:
        with pytest.raises(ValueError, match="exactly one provider"):
            validate_analytical_store(connection)
    finally:
        connection.close()


def test_analytical_store_rejects_missing_provider_profile(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def remove_provider(records):
        records["4pq5-n9py"].clear()

    connection = _load_test_store(tmp_path, remove_provider)
    try:
        with pytest.raises(ValueError, match="exactly one provider"):
            validate_analytical_store(connection)
    finally:
        connection.close()


def test_analytical_store_rejects_measure_rows_for_another_facility(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def change_ccn(records):
        records["djen-97ju"][0]["ccn"] = "999999"

    connection = _load_test_store(tmp_path, change_ccn)
    try:
        with pytest.raises(ValueError, match="facility CCN"):
            validate_analytical_store(connection)
    finally:
        connection.close()


def test_analytical_store_reports_matched_codes_and_multiple_intervals(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def add_matching_rows(records):
        mds_match = records["djen-97ju"][0].copy()
        mds_match["measure_code"] = "004"
        records["djen-97ju"].append(mds_match)
        records["qmdc-9999"].append(records["qmdc-9999"][0].copy())

    connection = _load_test_store(tmp_path, add_matching_rows)
    try:
        result = validate_analytical_store(connection)

        assert result["measure_code_diagnostics"] == {
            "mds": {
                "matched_interval_codes": ["004"],
                "unmatched_measure_codes": ["401"],
            },
            "claims": {
                "matched_interval_codes": [],
                "unmatched_measure_codes": ["521"],
            },
        }
        assert result["interval_diagnostics"] == {
            "row_count": 2,
            "missing_measure_code_row_count": 0,
            "counts_by_measure_code": {"004": 2},
            "multiple_interval_codes": ["004"],
        }
    finally:
        connection.close()


def test_lineage_json_keys_are_sorted_deterministically(tmp_path: Path) -> None:
    from snf_quality_intelligence.cms_duckdb import LINEAGE_FIELDS

    connection = _load_test_store(tmp_path)
    try:
        lineage = connection.execute("SELECT lineage FROM provider_information").fetchone()[0]
        assert list(json.loads(lineage)) == sorted(LINEAGE_FIELDS)
    finally:
        connection.close()


@pytest.mark.parametrize("missing_code", ["", None])
def test_interval_diagnostics_count_missing_measure_codes(
    tmp_path: Path,
    missing_code: str | None,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def remove_interval_code(records):
        records["qmdc-9999"].append(records["qmdc-9999"][0] | {"measure_code": missing_code})

    connection = _load_test_store(tmp_path, remove_interval_code)
    try:
        result = validate_analytical_store(connection)

        assert result["interval_diagnostics"] == {
            "row_count": 2,
            "counts_by_measure_code": {"004": 1},
            "multiple_interval_codes": [],
            "missing_measure_code_row_count": 1,
        }
    finally:
        connection.close()


def _rewrite_silver_record(root: Path, dataset_id: str, updates: dict) -> None:
    source_name = SOURCES[dataset_id][0]
    output = root / f"{source_name}.jsonl"
    record = json.loads(output.read_text())
    record.update(updates)

    raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    output.write_bytes(raw)

    manifest = load_manifest(root)
    entry = next(item for item in manifest["outputs"] if item["dataset_id"] == dataset_id)
    entry["byte_size"] = len(raw)
    entry["sha256"] = hashlib.sha256(raw).hexdigest()
    save_manifest(root, manifest)


def _silver_file_hashes(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _logical_database_snapshot(database_path: Path) -> dict:
    import duckdb

    connection = duckdb.connect(str(database_path), read_only=True)
    try:
        snapshot = {}
        for table in (
            "mds_quality_measures",
            "medicare_claims_quality_measures",
            "data_collection_intervals",
            "provider_information",
        ):
            schema = connection.execute(
                """
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'main' AND table_name = ?
                ORDER BY ordinal_position
                """,
                [table],
            ).fetchall()
            rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
            canonical_rows = sorted(
                json.dumps(row, default=str, ensure_ascii=False) for row in rows
            )
            snapshot[table] = {
                "schema": schema,
                "rows": canonical_rows,
            }
        return snapshot
    finally:
        connection.close()


def test_builder_publishes_database_and_run_provenance(
    tmp_path: Path,
) -> None:
    import duckdb

    from snf_quality_intelligence.cms_duckdb import build_analytical_store

    silver = tmp_path / "silver"
    build_silver_run(silver)
    input_hashes = _silver_file_hashes(silver)
    output = tmp_path / "duckdb" / "run-001"

    result = build_analytical_store(silver, output)

    assert result == output
    assert (output / "snf_quality.duckdb").is_file()
    assert (output / "manifest.json").is_file()
    assert (output / "validation.json").is_file()

    manifest = json.loads((output / "manifest.json").read_text())
    validation = json.loads((output / "validation.json").read_text())
    database_path = output / "snf_quality.duckdb"

    assert manifest["analytical_run_id"] == "run-001"
    assert manifest["silver_run_id"] == "silver"
    assert manifest["silver_schema_version"] == "1.0"
    assert manifest["transformation_version"] == "1.0"
    assert manifest["duckdb_version"] == duckdb.__version__
    assert set(manifest["input_files"]) == set(SOURCES)
    assert manifest["table_counts"] == {
        "mds_quality_measures": 1,
        "medicare_claims_quality_measures": 1,
        "data_collection_intervals": 1,
        "provider_information": 1,
    }
    assert manifest["database"]["file"] == "snf_quality.duckdb"
    assert manifest["database"]["byte_size"] == database_path.stat().st_size
    assert manifest["database"]["sha256"] == hashlib.sha256(database_path.read_bytes()).hexdigest()

    for dataset_id, (source_name, _) in SOURCES.items():
        input_file = manifest["input_files"][dataset_id]
        assert input_file["file"] == f"{source_name}.jsonl"
        assert input_file["sha256"]
        assert input_file["row_count"] == 1

    assert validation["status"] == "passed"
    assert validation["bronze_validation"] == VALIDATION
    assert validation["analytical_validation"] == manifest["validation_results"]

    connection = duckdb.connect(str(database_path), read_only=True)
    try:
        metadata = connection.execute(
            """
            SELECT run_id, silver_run_id, silver_manifest_sha256,
                   silver_schema_version, transformation_version,
                   duckdb_version, input_files, bronze_validation,
                   table_counts, validation_results
            FROM analytical_run_metadata
            """
        ).fetchone()

        assert metadata[0] == "run-001"
        assert metadata[1] == "silver"
        assert metadata[2] == manifest["silver_manifest_sha256"]
        assert metadata[3] == "1.0"
        assert metadata[4] == "1.0"
        assert metadata[5] == duckdb.__version__
        assert json.loads(metadata[6]) == manifest["input_files"]
        assert json.loads(metadata[7]) == VALIDATION
        assert json.loads(metadata[8]) == manifest["table_counts"]
        assert json.loads(metadata[9]) == manifest["validation_results"]
    finally:
        connection.close()

    assert _silver_file_hashes(silver) == input_hashes


def test_failed_build_publishes_nothing_and_preserves_silver(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import build_analytical_store

    silver = tmp_path / "silver"
    build_silver_run(silver)
    _rewrite_silver_record(silver, "4pq5-n9py", {"ccn": "999999"})
    input_hashes = _silver_file_hashes(silver)

    parent = tmp_path / "duckdb"
    output = parent / "failed-run"

    with pytest.raises(ValueError, match="exactly one provider"):
        build_analytical_store(silver, output)

    assert not output.exists()
    assert list(parent.iterdir()) == []
    assert _silver_file_hashes(silver) == input_hashes


def test_builder_refuses_to_overwrite_existing_run(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import build_analytical_store

    silver = tmp_path / "silver"
    build_silver_run(silver)
    output = tmp_path / "duckdb" / "run-existing"

    build_analytical_store(silver, output)
    original = {
        name: (output / name).read_bytes()
        for name in (
            "snf_quality.duckdb",
            "manifest.json",
            "validation.json",
        )
    }

    with pytest.raises(FileExistsError):
        build_analytical_store(silver, output)

    for name, content in original.items():
        assert (output / name).read_bytes() == content


def test_repeated_builds_have_identical_logical_content(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import build_analytical_store

    silver = tmp_path / "silver"
    build_silver_run(silver)
    input_hashes = _silver_file_hashes(silver)

    first = build_analytical_store(silver, tmp_path / "duckdb" / "run-a")
    second = build_analytical_store(silver, tmp_path / "duckdb" / "run-b")

    first_manifest = json.loads((first / "manifest.json").read_text())
    second_manifest = json.loads((second / "manifest.json").read_text())
    first_validation = json.loads((first / "validation.json").read_text())
    second_validation = json.loads((second / "validation.json").read_text())

    assert _logical_database_snapshot(first / "snf_quality.duckdb") == _logical_database_snapshot(
        second / "snf_quality.duckdb"
    )

    assert first_manifest["table_counts"] == second_manifest["table_counts"]
    assert first_manifest["validation_results"] == second_manifest["validation_results"]
    assert first_validation["analytical_validation"] == (second_validation["analytical_validation"])
    assert _silver_file_hashes(silver) == input_hashes


def test_all_source_tables_expose_source_and_version_dimensions(
    tmp_path: Path,
) -> None:
    connection = _load_test_store(tmp_path)
    try:
        for dataset_id, (source_name, _) in SOURCES.items():
            table = {
                "djen-97ju": "mds_quality_measures",
                "ijh5-nb2v": "medicare_claims_quality_measures",
                "qmdc-9999": "data_collection_intervals",
                "4pq5-n9py": "provider_information",
            }[dataset_id]
            columns = {
                row[1] for row in connection.execute(f'PRAGMA table_info("{table}")').fetchall()
            }
            required = {
                "source_dataset_id",
                "source_name",
                "silver_schema_version",
                "transformation_version",
            }
            assert required <= columns

            dimensions = connection.execute(
                f"""
                SELECT source_dataset_id, source_name,
                       silver_schema_version, transformation_version
                FROM "{table}"
                """
            ).fetchone()
            assert dimensions == (dataset_id, source_name, "1.0", "1.0")
    finally:
        connection.close()


def test_analytical_store_rejects_facility_ccn_on_collection_intervals(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def add_facility_ccn(records):
        records["qmdc-9999"][0]["ccn"] = "525554"

    connection = _load_test_store(tmp_path, add_facility_ccn)
    try:
        with pytest.raises(ValueError, match="collection intervals must not include facility CCN"):
            validate_analytical_store(connection)
    finally:
        connection.close()


def test_analytical_store_rejects_duplicate_provider_ccn_anywhere(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def duplicate_other_provider(records):
        other = records["4pq5-n9py"][0].copy()
        other["ccn"] = "999999"
        records["4pq5-n9py"].extend([other, other.copy()])

    connection = _load_test_store(tmp_path, duplicate_other_provider)
    try:
        with pytest.raises(ValueError, match="duplicate provider CCN"):
            validate_analytical_store(connection)
    finally:
        connection.close()


@pytest.mark.parametrize("missing_ccn", ["", None])
def test_analytical_store_rejects_provider_without_ccn(
    tmp_path: Path,
    missing_ccn: str | None,
) -> None:
    from snf_quality_intelligence.cms_duckdb import validate_analytical_store

    def add_invalid_provider(records):
        invalid = records["4pq5-n9py"][0].copy()
        invalid["ccn"] = missing_ccn
        records["4pq5-n9py"].append(invalid)

    connection = _load_test_store(tmp_path, add_invalid_provider)
    try:
        with pytest.raises(ValueError, match="provider CCN"):
            validate_analytical_store(connection)
    finally:
        connection.close()
