from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

import duckdb
import pytest

CCN = "525554"
ROOT = Path(__file__).resolve().parents[2]
BOUNDARY_CONFIG = ROOT / "config" / "measure_specification_boundaries.json"


def mds_row(**overrides: str) -> dict[str, str]:
    row = {
        "CMS Certification Number (CCN)": CCN,
        "Measure Code": "401",
        "Measure Description": "Example MDS measure",
        "Resident type": "Long Stay",
        "Q1 Measure Score": "10.000",
        "Footnote for Q1 Measure Score": "",
        "Q2 Measure Score": "10.125",
        "Footnote for Q2 Measure Score": "",
        "Q3 Measure Score": "10.250",
        "Footnote for Q3 Measure Score": "",
        "Q4 Measure Score": "10.300",
        "Footnote for Q4 Measure Score": "",
        "Four Quarter Average Score": "10.169",
        "Footnote for Four Quarter Average Score": "",
        "Used in Quality Measure Five Star Rating": "Y",
        "Measure Period": "2025Q3-2026Q2",
        "Processing Date": "2026-06-01",
    }
    row.update(overrides)
    return row


def claims_row(**overrides: str) -> dict[str, str]:
    row = {
        "CMS Certification Number (CCN)": CCN,
        "Measure Code": "521",
        "Measure Description": "Example claims measure",
        "Resident type": "Short Stay",
        "Adjusted Score": "0.10",
        "Observed Score": "12.0",
        "Expected Score": "11.0",
        "Footnote for Score": "",
        "Used in Quality Measure Five Star Rating": "Y",
        "Measure Period": "20241001-20250930",
        "Processing Date": "2026-06-01",
    }
    row.update(overrides)
    return row


ARCHIVE_VINTAGES = ("2026-06-24", "2026-08-26", "2026-10-28")
EXISTING_TASK0013_TABLES = (
    "mds_quality_measures",
    "medicare_claims_quality_measures",
    "data_collection_intervals",
    "provider_information",
    "state_us_averages",
    "benchmark_comparisons",
    "benchmark_run_metadata",
)
TREND_TABLES = (
    "measure_observation_versions",
    "measure_trend_observations",
    "measure_trend_run_metadata",
)


def _csv_content(rows: list[dict[str, str]]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def write_trend_archive(
    path: Path,
    vintage: str,
    *,
    include_mds: bool = True,
    include_claims: bool = True,
    claims_code: str = "521",
    include_annual_footnote_28: bool = False,
) -> Path:
    mds_rows = [mds_row(**{"Processing Date": vintage})]
    if include_annual_footnote_28:
        mds_rows.append(
            mds_row(
                **{
                    "Measure Code": "454",
                    "Measure Description": "Annual seasonal measure",
                    "Q1 Measure Score": "",
                    "Footnote for Q1 Measure Score": "28",
                    "Q2 Measure Score": "",
                    "Footnote for Q2 Measure Score": "28",
                    "Q3 Measure Score": "",
                    "Footnote for Q3 Measure Score": "28",
                    "Q4 Measure Score": "",
                    "Footnote for Q4 Measure Score": "28",
                    "Four Quarter Average Score": "6.250",
                    "Footnote for Four Quarter Average Score": "",
                    "Processing Date": vintage,
                }
            )
        )
    claims = claims_row(**{"Processing Date": vintage, "Measure Code": claims_code})
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        if include_mds:
            archive.writestr("NH_QualityMsr_MDS_test.csv", _csv_content(mds_rows))
        if include_claims:
            archive.writestr("NH_QualityMsr_Claims_test.csv", _csv_content([claims]))
    return path


def write_three_trend_archives(root: Path) -> list[tuple[str, Path]]:
    root.mkdir(parents=True, exist_ok=True)
    return [
        (
            vintage,
            write_trend_archive(root / f"nursing-homes_{vintage}.zip", vintage),
        )
        for vintage in ARCHIVE_VINTAGES
    ]


def create_task0013_database(path: Path) -> None:
    connection = duckdb.connect(str(path))
    try:
        connection.execute(
            """
            CREATE TABLE mds_quality_measures (
                ccn VARCHAR, measure_code VARCHAR, resident_type VARCHAR,
                published_measure_period VARCHAR, four_quarter_average_score VARCHAR,
                source_processing_date VARCHAR
            )
            """
        )
        connection.execute(
            "INSERT INTO mds_quality_measures VALUES "
            "('525554', '401', 'Long Stay', '2025Q3-2026Q2', '10.169', '2026-11-01')"
        )
        connection.execute(
            """
            CREATE TABLE medicare_claims_quality_measures (
                ccn VARCHAR, measure_code VARCHAR, resident_type VARCHAR,
                published_measure_period VARCHAR, adjusted_score VARCHAR,
                source_processing_date VARCHAR
            )
            """
        )
        connection.execute(
            "INSERT INTO medicare_claims_quality_measures VALUES "
            "('525554', '521', 'Short Stay', '20241001-20250930', '0.10', '2026-11-01')"
        )
        connection.execute(
            """
            CREATE TABLE data_collection_intervals (
                measure_code VARCHAR, collection_period_start DATE,
                collection_period_end DATE, source_processing_date VARCHAR
            )
            """
        )
        connection.execute(
            "INSERT INTO data_collection_intervals VALUES "
            "('401', DATE '2025-07-01', DATE '2026-06-30', '20261101')"
        )
        connection.execute(
            """
            CREATE TABLE provider_information (
                ccn VARCHAR, provider_name VARCHAR, state VARCHAR
            )
            """
        )
        connection.execute(
            "INSERT INTO provider_information VALUES ('525554', 'Bethel Home', 'WI')"
        )
        connection.execute(
            "CREATE TABLE state_us_averages (geography VARCHAR, value VARCHAR)"
        )
        connection.execute("INSERT INTO state_us_averages VALUES ('WI', '2.5')")
        connection.execute(
            "CREATE TABLE benchmark_comparisons (measure_code VARCHAR, status VARCHAR)"
        )
        connection.execute("INSERT INTO benchmark_comparisons VALUES ('401', 'context_only')")
        connection.execute(
            "CREATE TABLE benchmark_run_metadata (run_id VARCHAR, row_count BIGINT)"
        )
        connection.execute("INSERT INTO benchmark_run_metadata VALUES ('task-0013', 21)")
    finally:
        connection.close()


def database_table_state(path: Path) -> dict[str, Any]:
    connection = duckdb.connect(str(path), read_only=True)
    try:
        tables = connection.execute(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'main' AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """
        ).fetchall()
        state = {}
        for (table,) in tables:
            schema = connection.execute(f'PRAGMA table_info("{table}")').fetchall()
            rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
            state[table] = {
                "schema": schema,
                "rows": sorted(
                    json.dumps(row, default=str, ensure_ascii=False, separators=(",", ":"))
                    for row in rows
                ),
            }
        return state
    finally:
        connection.close()


def test_validation_counts_annual_quarter_footnotes(tmp_path: Path) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "snf_quality_benchmarks.duckdb"
    create_task0013_database(source)
    archives = [
        (
            vintage,
            write_trend_archive(
                tmp_path / f"nursing-homes_{vintage}.zip",
                vintage,
                include_annual_footnote_28=True,
            ),
        )
        for vintage in ARCHIVE_VINTAGES
    ]
    output = tmp_path / "external-output" / "run-footnote-28"

    build_measure_trend_database(source, archives, BOUNDARY_CONFIG, output)

    validation = json.loads((output / "validation.json").read_text())
    assert validation["missingness"]["footnoted_version_count"] == 3
    assert validation["missingness"]["quarter_footnote_cell_count"] == 12
    assert validation["missingness"]["annual_quarter_unavailable_version_count"] == 3


def test_builds_external_trend_database_and_preserves_every_task0013_table(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "snf_quality_benchmarks.duckdb"
    create_task0013_database(source)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    before = database_table_state(source)
    archives = write_three_trend_archives(tmp_path / "archives")
    output = tmp_path / "external-output" / "run-001"

    result = build_measure_trend_database(
        source,
        archives,
        BOUNDARY_CONFIG,
        output,
    )

    assert result == output / "snf_quality_trends.duckdb"
    assert result.is_file()
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    after = database_table_state(result)
    assert {name: after[name] for name in EXISTING_TASK0013_TABLES} == before
    assert set(after) == {*EXISTING_TASK0013_TABLES, *TREND_TABLES}

    connection = duckdb.connect(str(result), read_only=True)
    try:
        assert connection.execute(
            "SELECT COUNT(*) FROM measure_observation_versions"
        ).fetchone()[0] == 18
        [source_archive_path] = connection.execute(
            "SELECT source_archive_path FROM measure_observation_versions LIMIT 1"
        ).fetchone()
        assert Path(source_archive_path).is_absolute()
        assert connection.execute(
            "SELECT COUNT(*) FROM measure_trend_observations"
        ).fetchone()[0] == 6
        q2 = connection.execute(
            """
            SELECT canonical_score, score_change_from_prior_quarter,
                   resolution_status, occurrence_count
            FROM measure_trend_observations
            WHERE source_family = 'mds'
              AND observation_grain = 'mds_quarter'
              AND observation_period_label = '2025Q4'
            """
        ).fetchone()
        assert q2 == ("10.125", "0.125", "resolved", 3)
        claims = connection.execute(
            """
            SELECT canonical_adjusted_score, resolution_status, occurrence_count
            FROM measure_trend_observations
            WHERE source_family = 'claims'
            """
        ).fetchone()
        assert claims == ("0.10", "resolved", 3)
        run_metadata = connection.execute(
            """
            SELECT target_ccn, validation_status, archive_count, version_count,
                   observation_count, source_tables_unchanged
            FROM measure_trend_run_metadata
            """
        ).fetchone()
        assert run_metadata == (CCN, "passed", 3, 18, 6, True)
    finally:
        connection.close()

    manifest = json.loads((output / "run_manifest.json").read_text())
    validation = json.loads((output / "validation.json").read_text())
    assert manifest["source_database_sha256_before"] == source_hash
    assert manifest["source_database_sha256_after"] == source_hash
    assert manifest["output_database_sha256"] == hashlib.sha256(result.read_bytes()).hexdigest()
    assert manifest["archive_count"] == 3
    assert all(Path(item["archive_path"]).is_absolute() for item in manifest["archives"])
    assert manifest["counts"]["version_count"] == 18
    assert manifest["counts"]["observation_count"] == 6
    assert validation["status"] == "passed"
    assert validation["record_key_validation"] == "passed"
    assert validation["source_tables_unchanged"] is True
    assert set(validation["source_presence"]) == set(ARCHIVE_VINTAGES)
    assert all(
        source["present"]
        for vintage in validation["source_presence"].values()
        for source in vintage.values()
    )
    assert validation["temporal_mapping"]["observation_grain_counts"]["mds_quarter"] == 4
    assert validation["specification_boundaries"]["mds_boundary_status_counts"][
        "crosses_boundary"
    ] == 3
    assert validation["claims_overlaps"]["observations_with_overlaps"] == 0
    assert all(
        item["datasets"]["mds"]["processing_dates"] == [item["vintage"]]
        for item in manifest["archives"]
    )
    assert validation["added_tables"] == list(TREND_TABLES)
    assert not result.is_relative_to(ROOT)


@pytest.mark.parametrize(
    ("include_mds", "include_claims", "missing_family"),
    [(False, True, "MDS"), (True, False, "CLAIMS")],
)
def test_builder_fails_closed_and_removes_staging_when_archive_file_is_missing(
    tmp_path: Path,
    include_mds: bool,
    include_claims: bool,
    missing_family: str,
) -> None:
    from snf_quality_intelligence.archive_comparability import ArchiveComparisonError
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    archives = write_three_trend_archives(tmp_path / "archives")
    vintage = ARCHIVE_VINTAGES[-1]
    bad = write_trend_archive(
        tmp_path / f"bad-{vintage}.zip",
        vintage,
        include_mds=include_mds,
        include_claims=include_claims,
    )
    archives[-1] = (vintage, bad)
    output = tmp_path / "external-output" / "run-fail"

    with pytest.raises(ArchiveComparisonError, match=f"missing required {missing_family}"):
        build_measure_trend_database(source, archives, BOUNDARY_CONFIG, output)

    assert not output.exists()
    assert list(output.parent.glob(".*.staging-*")) == []


def test_builder_refuses_overwrite_and_outputs_inside_repository(tmp_path: Path) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    archives = write_three_trend_archives(tmp_path / "archives")
    existing = tmp_path / "existing"
    existing.mkdir()

    with pytest.raises(FileExistsError, match="refusing overwrite"):
        build_measure_trend_database(source, archives, BOUNDARY_CONFIG, existing)

    with pytest.raises(ValueError, match="outside the Git repository"):
        build_measure_trend_database(
            source,
            archives,
            BOUNDARY_CONFIG,
            ROOT / ".task-0014-test-output",
        )


def test_builder_rejects_nonempty_database_wal_before_copy(tmp_path: Path) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    Path(f"{source}.wal").write_bytes(b"non-empty WAL")
    archives = write_three_trend_archives(tmp_path / "archives")

    with pytest.raises(ValueError, match="non-empty DuckDB WAL"):
        build_measure_trend_database(
            source,
            archives,
            BOUNDARY_CONFIG,
            tmp_path / "external-output" / "run-wal",
        )


def test_builder_requires_all_preexisting_task0013_tables(tmp_path: Path) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "incomplete.duckdb"
    connection = duckdb.connect(str(source))
    connection.execute("CREATE TABLE mds_quality_measures (id VARCHAR)")
    connection.close()
    archives = write_three_trend_archives(tmp_path / "archives")

    with pytest.raises(ValueError, match="missing required TASK-0013 tables"):
        build_measure_trend_database(
            source,
            archives,
            BOUNDARY_CONFIG,
            tmp_path / "external-output" / "run-incomplete",
        )


def test_builder_requires_exact_three_inventoried_vintages(tmp_path: Path) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    archives = write_three_trend_archives(tmp_path / "archives")

    with pytest.raises(ValueError, match="exactly the three inventoried archive vintages"):
        build_measure_trend_database(
            source,
            archives[:2],
            BOUNDARY_CONFIG,
            tmp_path / "external-output" / "run-incomplete-vintages",
        )


def test_builder_rolls_back_partial_trend_tables_and_removes_staging(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import snf_quality_intelligence.measure_trend_database as trend_database

    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    archives = write_three_trend_archives(tmp_path / "archives")
    output = tmp_path / "external-output" / "run-rollback"
    create_table = trend_database._create_table

    def fail_on_observations(
        connection: Any,
        table: str,
        columns: Any,
        rows: Any,
        json_fields: Any = None,
    ) -> None:
        if table == "measure_trend_observations":
            raise RuntimeError("synthetic publication failure")
        create_table(connection, table, columns, rows, json_fields)

    monkeypatch.setattr(trend_database, "_create_table", fail_on_observations)

    with pytest.raises(RuntimeError, match="synthetic publication failure"):
        trend_database.build_measure_trend_database(
            source,
            archives,
            BOUNDARY_CONFIG,
            output,
        )

    assert not output.exists()
    assert list(output.parent.glob(".*.staging-*")) == []
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash


def test_cli_builds_trend_database_from_explicit_archives(tmp_path: Path) -> None:
    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    archives = write_three_trend_archives(tmp_path / "archives")
    output_root = tmp_path / "cli-runs"
    args = [
        "--base-database",
        str(source),
        "--boundary-config",
        str(BOUNDARY_CONFIG),
        "--output-dir",
        str(output_root),
    ]
    for vintage, archive in archives:
        args.extend(["--archive", f"{vintage}={archive}"])

    completed = subprocess.run(
        [sys.executable, "-m", "snf_quality_intelligence.measure_trend_database", *args],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        check=False,
        text=True,
    )

    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result["status"] == "success"
    assert Path(result["database_path"]).is_file()
    assert result["source_tables_unchanged"] is True
    assert result["counts"]["version_count"] == 18


def test_builder_rejects_corrupt_duckdb_input_before_staging(tmp_path: Path) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "corrupt.duckdb"
    source.write_bytes(b"this is not a DuckDB database")
    archives = write_three_trend_archives(tmp_path / "archives")

    with pytest.raises(duckdb.Error):
        build_measure_trend_database(
            source,
            archives,
            BOUNDARY_CONFIG,
            tmp_path / "external-output" / "run-corrupt",
        )


def test_builder_rejects_unmapped_measure_and_does_not_publish(tmp_path: Path) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    archives = write_three_trend_archives(tmp_path / "archives")
    vintage = ARCHIVE_VINTAGES[-1]
    unmapped_archive = write_trend_archive(
        tmp_path / f"unmapped-{vintage}.zip",
        vintage,
        claims_code="999",
    )
    archives[-1] = (vintage, unmapped_archive)
    output = tmp_path / "external-output" / "run-unmapped"

    with pytest.raises(ValueError, match="Claims measure 999 has no approved crosswalk"):
        build_measure_trend_database(source, archives, BOUNDARY_CONFIG, output)

    assert not output.exists()


def test_builder_rejects_duplicate_archive_paths_for_distinct_vintages(
    tmp_path: Path,
) -> None:
    from snf_quality_intelligence.measure_trend_database import (
        build_measure_trend_database,
    )

    source = tmp_path / "source.duckdb"
    create_task0013_database(source)
    archives = write_three_trend_archives(tmp_path / "archives")
    archives[-1] = (archives[-1][0], archives[0][1])

    with pytest.raises(ValueError, match="(?i)archive ZIP paths must be unique"):
        build_measure_trend_database(
            source,
            archives,
            BOUNDARY_CONFIG,
            tmp_path / "external-output" / "run-duplicate-archive",
        )
