import csv
import decimal
import hashlib
import io
import json
import pathlib

import duckdb
import pytest

from snf_quality_intelligence import cms_benchmarks
from snf_quality_intelligence.cms_benchmarks import (
    build_benchmark_database,
    compute_benchmark_comparisons,
    load_benchmark_crosswalk,
)
from snf_quality_intelligence.cms_state_us_averages import EXPECTED_HEADERS, STATE_CODES

UTI_COLUMN = "Percentage of long stay residents with a urinary tract infection"
CLAIMS_COLUMN = (
    "Percentage of short stay residents who were rehospitalized after a nursing home admission"
    )
HEADERS = ["State or Nation", "Processing Date", UTI_COLUMN, CLAIMS_COLUMN]


def entry(
    *,
    p1_column: str = UTI_COLUMN,
    source_family: str = "mds",
    measure_code: str = "407",
    resident_type: str = "Long Stay",
    p0_value_field: str = "four_quarter_average_score",
    published_measure_period: str = "2025Q3-2026Q2",
    unit: str = "percentage",
    difference_unit: str = "percentage_points",
    status: str = "context_only",
) -> dict:
    return {
        "p1_column": p1_column,
        "source_family": source_family,
        "measure_code": measure_code,
        "resident_type": resident_type,
        "p0_value_field": p0_value_field,
        "published_measure_period": published_measure_period,
        "unit": unit,
        "difference_unit": difference_unit,
        "specification_reference": "N024.02",
        "specification_version": "V18",
        "temporal_basis": "P0 period is explicit; P1 publishes processing date only.",
        "status": status,
        "rationale": "Measure meaning aligns, but benchmark reporting period is not established.",
    }


def write_crosswalk(
    tmp_path: pathlib.Path, entries: list[dict], evidence: dict | None = None
) -> pathlib.Path:
    path = tmp_path / "crosswalk.json"
    document = {
        "schema_version": "1.0",
        "dataset_id": "xcdc-v8bm",
        "target_ccn": "525554",
        "entries": entries,
    }
    if evidence is not None:
        document["evidence"] = evidence
    path.write_text(json.dumps(document))
    return path


def benchmark_rows(
    wi: str = "2.695709",
    nation: str = "1.543512",
    claims_wi: str = "22.471990",
    claims_nation: str = "23.417439",
) -> list[dict[str, str]]:
    return [
        {
            "State or Nation": "WI",
            "Processing Date": "2026-11-01",
            UTI_COLUMN: wi,
            CLAIMS_COLUMN: claims_wi,
        },
        {
            "State or Nation": "NATION",
            "Processing Date": "2026-11-01",
            UTI_COLUMN: nation,
            CLAIMS_COLUMN: claims_nation,
        },
    ]


def connection_with_p0() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect(":memory:")
    connection.execute(
        """
        CREATE TABLE mds_quality_measures (
            ccn VARCHAR,
            measure_code VARCHAR,
            resident_type VARCHAR,
            published_measure_period VARCHAR,
            four_quarter_average_score VARCHAR,
            source_processing_date VARCHAR
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE medicare_claims_quality_measures (
            ccn VARCHAR,
            measure_code VARCHAR,
            resident_type VARCHAR,
            published_measure_period VARCHAR,
            adjusted_score VARCHAR,
            source_processing_date VARCHAR
        )
        """
    )
    connection.execute(
        """
        INSERT INTO mds_quality_measures VALUES
            ('525554', '407', 'Long Stay', '2025Q3-2026Q2', '1.315789', '2026-11-01'),
            ('525554', '407', 'Long Stay', '2025Q2-2026Q1', '9.000000', '2026-10-01')
        """
    )
    connection.execute(
        """
        INSERT INTO medicare_claims_quality_measures VALUES
            ('525554', '521', 'Short Stay', '20250401-20260331', '21.488175', '2026-11-01')
        """
    )
    return connection


def test_loads_mds_and_claims_crosswalk_entries(tmp_path: pathlib.Path) -> None:
    claims = entry(
        p1_column=CLAIMS_COLUMN,
        source_family="claims",
        measure_code="521",
        resident_type="Short Stay",
        p0_value_field="adjusted_score",
        published_measure_period="20250401-20260331",
    )
    path = write_crosswalk(tmp_path, [entry(), claims])

    result = load_benchmark_crosswalk(path, HEADERS)

    assert [item["source_family"] for item in result] == ["mds", "claims"]


def test_rejects_duplicate_p0_crosswalk_key(tmp_path: pathlib.Path) -> None:
    path = write_crosswalk(tmp_path, [entry(), entry(p1_column=CLAIMS_COLUMN)])

    with pytest.raises(ValueError, match="(?i)duplicate"):
        load_benchmark_crosswalk(path, HEADERS)


def test_rejects_benchmark_column_absent_from_snapshot(tmp_path: pathlib.Path) -> None:
    path = write_crosswalk(tmp_path, [entry(p1_column="Missing CMS field")])

    with pytest.raises(ValueError, match="header"):
        load_benchmark_crosswalk(path, HEADERS)


@pytest.mark.parametrize(
    "changes",
    [
        {"source_family": "provider"},
        {"p0_value_field": "adjusted_score"},
        {"status": "maybe"},
        {"unit": "unknown"},
    ],
)
def test_rejects_unknown_family_field_status_or_unit(
    tmp_path: pathlib.Path,
    changes: dict,
) -> None:
    path = write_crosswalk(tmp_path, [{**entry(), **changes}])

    with pytest.raises(ValueError):
        load_benchmark_crosswalk(path, HEADERS)


def test_context_only_returns_values_without_differences() -> None:
    connection = connection_with_p0()
    try:
        [result] = compute_benchmark_comparisons(
            connection, benchmark_rows(), [entry()]
        )
    finally:
        connection.close()

    assert result["status"] == "context_only"
    assert result["facility_value"] == decimal.Decimal("1.315789")
    assert result["wi_benchmark_value"] == decimal.Decimal("2.695709")
    assert result["nation_benchmark_value"] == decimal.Decimal("1.543512")
    assert result["delta_wi"] is None
    assert result["delta_nation"] is None


def test_comparable_uses_exact_decimal_percentage_point_differences() -> None:
    connection = connection_with_p0()
    try:
        [result] = compute_benchmark_comparisons(
            connection, benchmark_rows(), [entry(status="comparable")]
        )
    finally:
        connection.close()

    assert result["delta_wi"] == decimal.Decimal("-1.379920")
    assert result["delta_nation"] == decimal.Decimal("-0.227723")
    assert result["difference_unit"] == "percentage_points"


def test_claims_entry_reads_adjusted_score_from_claims_table() -> None:
    claims = entry(
        p1_column=CLAIMS_COLUMN,
        source_family="claims",
        measure_code="521",
        resident_type="Short Stay",
        p0_value_field="adjusted_score",
        published_measure_period="20250401-20260331",
    )
    connection = connection_with_p0()
    try:
        [result] = compute_benchmark_comparisons(
            connection, benchmark_rows(), [claims]
        )
    finally:
        connection.close()

    assert result["source_family"] == "claims"
    assert result["facility_value"] == decimal.Decimal("21.488175")
    assert result["delta_wi"] is None


@pytest.mark.parametrize("match_count", [0, 2])
def test_zero_or_multiple_exact_p0_matches_are_suppressed(match_count: int) -> None:
    connection = connection_with_p0()
    if match_count == 0:
        connection.execute("DELETE FROM mds_quality_measures")
    else:
        connection.execute(
            """
            INSERT INTO mds_quality_measures VALUES
                ('525554', '407', 'Long Stay', '2025Q3-2026Q2', '1.400000', '2026-11-01')
            """
        )

    try:
        [result] = compute_benchmark_comparisons(
            connection, benchmark_rows(), [entry()]
        )
    finally:
        connection.close()

    assert result["status"] == "suppressed"
    assert result["facility_value"] is None
    assert result["wi_benchmark_value"] is None
    assert result["nation_benchmark_value"] is None
    assert result["suppression_reason"]


@pytest.mark.parametrize(
    "p0_value,wi_value",
    [
        ("", "2.0"),
        (None, "2.0"),
        ("NaN", "2.0"),
        ("1.0", ""),
        ("1.0", "Infinity"),
    ],
)
def test_blank_or_invalid_numeric_values_are_suppressed(
    p0_value: str | None,
    wi_value: str,
) -> None:
    connection = connection_with_p0()
    connection.execute(
        """
        UPDATE mds_quality_measures SET four_quarter_average_score = ?
        WHERE measure_code = '407'
          AND published_measure_period = '2025Q3-2026Q2'
        """,
        [p0_value],
    )
    try:
        [result] = compute_benchmark_comparisons(
            connection, benchmark_rows(wi=wi_value), [entry()]
        )
    finally:
        connection.close()

    assert result["status"] == "suppressed"
    assert result["facility_value"] is None
    assert result["wi_benchmark_value"] is None


def test_zero_is_not_treated_as_missing_and_high_precision_is_preserved() -> None:
    connection = connection_with_p0()
    connection.execute(
        """
        UPDATE mds_quality_measures SET four_quarter_average_score = '0'
        WHERE measure_code = '407'
          AND published_measure_period = '2025Q3-2026Q2'
        """
    )
    precise = "2.123456789012345678901234"
    try:
        [result] = compute_benchmark_comparisons(
            connection,
            benchmark_rows(wi=precise),
            [entry(status="comparable")],
        )
    finally:
        connection.close()

    assert result["facility_value"] == decimal.Decimal("0")
    assert result["wi_benchmark_value"] == decimal.Decimal(precise)
    assert result["delta_wi"] == decimal.Decimal("-2.123456789012345678901234")


def test_suppressed_crosswalk_entry_exposes_no_numeric_values() -> None:
    suppressed = entry(status="suppressed")
    connection = connection_with_p0()
    try:
        [result] = compute_benchmark_comparisons(
            connection, benchmark_rows(), [suppressed]
        )
    finally:
        connection.close()

    assert result["status"] == "suppressed"
    assert result["facility_value"] is None
    assert result["wi_benchmark_value"] is None
    assert result["nation_benchmark_value"] is None
    assert result["delta_wi"] is None
    assert result["delta_nation"] is None


@pytest.mark.parametrize(
    "rows",
    [
        [benchmark_rows()[0]],
        benchmark_rows() + [benchmark_rows()[0]],
        [
            {**benchmark_rows()[0], "Processing Date": "2026-10-01"},
            benchmark_rows()[1],
        ],
    ],
)
def test_rejects_missing_duplicate_or_mixed_benchmark_geographies_and_dates(
    rows: list[dict[str, str]],
) -> None:
    connection = connection_with_p0()
    try:
        with pytest.raises(ValueError):
            compute_benchmark_comparisons(connection, rows, [entry()])
    finally:
        connection.close()



P0_TABLES = (
    "mds_quality_measures",
    "medicare_claims_quality_measures",
    "data_collection_intervals",
    "provider_information",
)


def create_p0_database(path: pathlib.Path, *, include_all_tables: bool = True) -> None:
    connection = duckdb.connect(str(path))
    connection.execute(
        """
        CREATE TABLE mds_quality_measures (
            ccn VARCHAR,
            measure_code VARCHAR,
            resident_type VARCHAR,
            published_measure_period VARCHAR,
            four_quarter_average_score VARCHAR,
            source_processing_date VARCHAR
        )
        """
    )
    connection.execute(
        """
        INSERT INTO mds_quality_measures VALUES
            ('525554', '407', 'Long Stay', '2025Q3-2026Q2', '1.315789', '2026-11-01')
        """
    )
    connection.execute(
        """
        CREATE TABLE medicare_claims_quality_measures (
            ccn VARCHAR,
            measure_code VARCHAR,
            resident_type VARCHAR,
            published_measure_period VARCHAR,
            adjusted_score VARCHAR,
            source_processing_date VARCHAR
        )
        """
    )
    if include_all_tables:
        connection.execute(
            """
            CREATE TABLE data_collection_intervals (
                measure_code VARCHAR,
                collection_period_start DATE,
                collection_period_end DATE,
                source_processing_date VARCHAR
            )
            """
        )
        connection.execute(
            """
            INSERT INTO data_collection_intervals VALUES
                ('407', DATE '2025-07-01', DATE '2026-06-30', '20261101')
            """
        )
        connection.execute(
            """
            CREATE TABLE provider_information (
                ccn VARCHAR,
                provider_name VARCHAR,
                state VARCHAR
            )
            """
        )
        connection.execute(
            "INSERT INTO provider_information VALUES ('525554', 'Bethel Home', 'WI')"
        )
    connection.close()


def p0_database_state(path: pathlib.Path) -> dict:
    connection = duckdb.connect(str(path), read_only=True)
    try:
        result = {}
        for table in P0_TABLES:
            schema = connection.execute(f"PRAGMA table_info('{table}')").fetchall()
            rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
            result[table] = {
                "schema": schema,
                "rows": sorted(json.dumps(row, default=str) for row in rows),
            }
        return result
    finally:
        connection.close()


def file_sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def create_valid_snapshot(root: pathlib.Path) -> tuple[pathlib.Path, dict]:
    root.mkdir()
    metadata = {
        "identifier": "xcdc-v8bm",
        "title": "State US Averages",
        "issued": "2025-07-01",
        "modified": "2026-11-01",
        "released": "2026-12-02",
    }
    metadata_bytes = json.dumps(metadata, sort_keys=True).encode("utf-8")
    dictionary_bytes = b"%PDF-1.7\nsynthetic nursing home dictionary\n"
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=EXPECTED_HEADERS, lineterminator="\n")
    writer.writeheader()
    geographies = [
        "WI",
        "NATION",
        *[code for code in sorted(STATE_CODES) if code != "WI"][:52],
    ]
    for geography in geographies:
        row = {header: "" for header in EXPECTED_HEADERS}
        row["State or Nation"] = geography
        row["Processing Date"] = "2026-11-01"
        if geography == "WI":
            row[UTI_COLUMN] = "2.695709"
        elif geography == "NATION":
            row[UTI_COLUMN] = "1.543512"
        writer.writerow(row)
    csv_bytes = buffer.getvalue().encode("utf-8")
    (root / "metadata.json").write_bytes(metadata_bytes)
    (root / "state_us_averages.csv").write_bytes(csv_bytes)
    (root / "nursing_home_data_dictionary.pdf").write_bytes(dictionary_bytes)

    retrieved_at = "2026-12-12T06:36:09.728598+00:00"
    file_bytes = {
        "metadata.json": metadata_bytes,
        "state_us_averages.csv": csv_bytes,
        "nursing_home_data_dictionary.pdf": dictionary_bytes,
    }
    files = {
        name: {
            "byte_size": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
        for name, raw in file_bytes.items()
    }
    manifest = {
        "manifest_version": 1,
        "run_id": "synthetic-snapshot",
        "dataset_id": "xcdc-v8bm",
        "dataset_title": "State US Averages",
        "retrieved_at_utc": retrieved_at,
        "source_metadata": {
            field: metadata[field] for field in ("released", "modified", "issued")
        },
        "files": files,
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2))
    evidence = {
        "snapshot_retrieved_at_utc": retrieved_at,
        "benchmark_processing_date": "2026-11-01",
        "source_metadata": manifest["source_metadata"],
        "files": {
            name: {
                "sha256": item["sha256"],
                "byte_size": item["byte_size"],
            }
            for name, item in files.items()
        },
    }
    return root, evidence


def test_builds_benchmark_database_and_preserves_all_p0_tables(
    tmp_path: pathlib.Path,
) -> None:
    source_db = tmp_path / "source.duckdb"
    create_p0_database(source_db)
    source_hash = file_sha256(source_db)
    source_state = p0_database_state(source_db)
    snapshot, evidence = create_valid_snapshot(tmp_path / "snapshot")
    crosswalk_path = write_crosswalk(tmp_path, [entry()], evidence)
    output_dir = tmp_path / "runs" / "run-001"

    result_path = build_benchmark_database(
        source_db, snapshot, crosswalk_path, output_dir
    )

    assert result_path == output_dir / "snf_quality_benchmarks.duckdb"
    assert result_path.is_file()
    assert file_sha256(source_db) == source_hash
    assert p0_database_state(result_path) == source_state

    connection = duckdb.connect(str(result_path), read_only=True)
    try:
        assert connection.execute("SELECT COUNT(*) FROM state_us_averages").fetchone()[0] == 54
        assert connection.execute(
            'SELECT "Percentage of long stay residents with a urinary tract infection" '
            'FROM state_us_averages WHERE "State or Nation" = ?',
            ["WI"],
        ).fetchone()[0] == "2.695709"
        assert connection.execute(
            'SELECT "Overall Rating" FROM state_us_averages WHERE "State or Nation" = ?',
            ["WI"],
        ).fetchone()[0] is None
        columns = connection.execute("PRAGMA table_info('state_us_averages')").fetchall()
        assert [column[1] for column in columns] == EXPECTED_HEADERS
        assert all(column[2] == "VARCHAR" for column in columns)

        [comparison] = connection.execute(
            """
            SELECT status, facility_value, wi_benchmark_value,
                   nation_benchmark_value, delta_wi, delta_nation
            FROM benchmark_comparisons
            """
        ).fetchall()
        assert comparison == (
            "context_only", "1.315789", "2.695709", "1.543512", None, None
        )
        assert connection.execute(
            "SELECT source_dataset_id, context_only_count, suppressed_count, "
            "comparable_count FROM benchmark_run_metadata"
        ).fetchone() == ("xcdc-v8bm", 1, 0, 0)
    finally:
        connection.close()

    run_manifest = json.loads((output_dir / "run_manifest.json").read_text())
    assert run_manifest["source_p0_database_sha256"] == source_hash
    assert run_manifest["output_database_sha256"] == file_sha256(result_path)
    assert run_manifest["source_files"]["state_us_averages.csv"]["sha256"] == (
        evidence["files"]["state_us_averages.csv"]["sha256"]
    )


def test_rejects_missing_p0_database_without_publishing(tmp_path: pathlib.Path) -> None:
    snapshot, evidence = create_valid_snapshot(tmp_path / "snapshot")
    crosswalk_path = write_crosswalk(tmp_path, [entry()], evidence)
    output_dir = tmp_path / "runs" / "run-001"

    with pytest.raises(FileNotFoundError):
        build_benchmark_database(
            tmp_path / "missing.duckdb", snapshot, crosswalk_path, output_dir
        )

    assert not output_dir.exists()


def test_rejects_snapshot_hash_mismatch_without_publishing(tmp_path: pathlib.Path) -> None:
    source_db = tmp_path / "source.duckdb"
    create_p0_database(source_db)
    snapshot, evidence = create_valid_snapshot(tmp_path / "snapshot")
    csv_path = snapshot / "state_us_averages.csv"
    csv_path.write_bytes(csv_path.read_bytes() + b"\n")
    crosswalk_path = write_crosswalk(tmp_path, [entry()], evidence)
    output_dir = tmp_path / "runs" / "run-001"

    with pytest.raises(ValueError, match="snapshot validation"):
        build_benchmark_database(source_db, snapshot, crosswalk_path, output_dir)

    assert not output_dir.exists()


def test_rejects_crosswalk_evidence_for_different_snapshot(tmp_path: pathlib.Path) -> None:
    source_db = tmp_path / "source.duckdb"
    create_p0_database(source_db)
    snapshot, evidence = create_valid_snapshot(tmp_path / "snapshot")
    evidence["files"]["state_us_averages.csv"]["sha256"] = "0" * 64
    crosswalk_path = write_crosswalk(tmp_path, [entry()], evidence)
    output_dir = tmp_path / "runs" / "run-001"

    with pytest.raises(ValueError, match="(?i)crosswalk evidence"):
        build_benchmark_database(source_db, snapshot, crosswalk_path, output_dir)

    assert not output_dir.exists()


def test_refuses_existing_output_directory(tmp_path: pathlib.Path) -> None:
    source_db = tmp_path / "source.duckdb"
    create_p0_database(source_db)
    snapshot, evidence = create_valid_snapshot(tmp_path / "snapshot")
    crosswalk_path = write_crosswalk(tmp_path, [entry()], evidence)
    output_dir = tmp_path / "runs" / "run-001"
    output_dir.mkdir(parents=True)
    sentinel = output_dir / "keep.txt"
    sentinel.write_text("do not overwrite")

    with pytest.raises(FileExistsError):
        build_benchmark_database(source_db, snapshot, crosswalk_path, output_dir)

    assert sentinel.read_text() == "do not overwrite"


def test_removes_staging_directory_when_comparison_fails(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_db = tmp_path / "source.duckdb"
    create_p0_database(source_db)
    snapshot, evidence = create_valid_snapshot(tmp_path / "snapshot")
    crosswalk_path = write_crosswalk(tmp_path, [entry()], evidence)
    output_root = tmp_path / "runs"
    output_dir = output_root / "run-001"

    def fail_comparison(*args, **kwargs):
        raise RuntimeError("synthetic comparison failure")

    monkeypatch.setattr(cms_benchmarks, "compute_benchmark_comparisons", fail_comparison)

    with pytest.raises(RuntimeError, match="synthetic comparison failure"):
        build_benchmark_database(source_db, snapshot, crosswalk_path, output_dir)

    assert not output_dir.exists()
    assert not list(output_root.glob(".*.staging-*"))
