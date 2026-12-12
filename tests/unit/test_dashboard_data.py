import hashlib
from pathlib import Path

import duckdb
import pytest

from snf_quality_intelligence.dashboard_data import load_executive_overview


def _build_database(
    path: Path,
    *,
    duplicate_provider: bool = False,
    validation_status: str = "passed",
    source_tables_unchanged: bool = True,
) -> Path:
    connection = duckdb.connect(str(path))
    connection.execute(
        """
        CREATE TABLE provider_information (
            ccn VARCHAR,
            provider_name VARCHAR,
            provider_address VARCHAR,
            city VARCHAR,
            state VARCHAR,
            postal_code VARCHAR,
            certified_bed_count VARCHAR,
            overall_rating VARCHAR,
            health_inspection_rating VARCHAR,
            quality_measure_rating VARCHAR,
            staffing_rating VARCHAR,
            source_processing_date VARCHAR
        )
        """
    )
    provider = (
        "525554", "Bethel Home — Miravida Living", "225 N Eagle St",
        "Oshkosh", "WI", "54902", "100", "4", "3", "5", None, "2026-10-01",
    )
    connection.execute(
        "INSERT INTO provider_information VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        provider,
    )
    if duplicate_provider:
        connection.execute(
            "INSERT INTO provider_information VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            provider,
        )

    for table in ("mds_quality_measures", "medicare_claims_quality_measures"):
        connection.execute(
            f"CREATE TABLE {table} ("
            "ccn VARCHAR, measure_code VARCHAR, source_processing_date VARCHAR)"
        )
    connection.execute(
        "INSERT INTO mds_quality_measures SELECT '525554', '401', '2026-10-01' FROM range(17)"
    )
    connection.execute(
        "INSERT INTO medicare_claims_quality_measures "
        "SELECT '525554', '521', '2026-10-01' FROM range(4)"
    )

    connection.execute("CREATE TABLE benchmark_comparisons (status VARCHAR)")
    connection.execute(
        "INSERT INTO benchmark_comparisons VALUES " + ", ".join(
            ["('context_only')"] * 20 + ["('suppressed')"]
        )
    )

    connection.execute(
        """
        CREATE TABLE measure_observation_versions (
            ccn VARCHAR,
            source_family VARCHAR,
            observation_grain VARCHAR,
            quarter_value_state VARCHAR,
            specification_boundary_status VARCHAR
        )
        """
    )
    connection.execute(
        """
        INSERT INTO measure_observation_versions VALUES
            ('525554', 'mds', 'mds_quarter', 'present', 'before'),
            ('525554', 'mds', 'mds_four_quarter_window', 'present', 'crosses_boundary'),
            ('525554', 'mds', 'mds_annual_period', 'annual-quarter-unavailable',
             'no_documented_boundary'),
            ('525554', 'claims', 'claims_reporting_period', 'present', 'no_documented_boundary')
        """
    )

    connection.execute(
        """
        CREATE TABLE measure_trend_observations (
            ccn VARCHAR,
            source_family VARCHAR,
            observation_grain VARCHAR,
            resolution_status VARCHAR,
            has_cross_publication_conflict BOOLEAN,
            within_publication_duplicate BOOLEAN,
            overlapping_period_labels_json VARCHAR
        )
        """
    )
    connection.execute(
        """
        INSERT INTO measure_trend_observations VALUES
            ('525554', 'mds', 'mds_quarter', 'resolved', false, false, '[]'),
            ('525554', 'mds', 'mds_four_quarter_window', 'resolved', false, false, '[]'),
            ('525554', 'mds', 'mds_annual_period', 'resolved', false, false, '[]'),
            ('525554', 'claims', 'claims_reporting_period', 'resolved', false, false,
             '["20250101-20251231", "20250401-20260331"]')
        """
    )
    connection.execute(
        """
        CREATE TABLE measure_trend_run_metadata (
            run_id VARCHAR,
            created_at_utc VARCHAR,
            validation_status VARCHAR,
            target_ccn VARCHAR,
            source_database_sha256_before VARCHAR,
            source_database_sha256_after VARCHAR,
            boundary_config_sha256 VARCHAR,
            crosswalk_sha256 VARCHAR,
            archive_manifest_json VARCHAR,
            source_tables_unchanged BOOLEAN
        )
        """
    )
    connection.execute(
        """
        INSERT INTO measure_trend_run_metadata VALUES
            ('run-001', '2026-12-12T18:46:52Z', ?, '525554',
             'a', 'a', 'b', 'c',
             '[{"vintage":"2026-06-24","archive_sha256":"d"}]', ?)
        """,
        [validation_status, source_tables_unchanged],
    )
    connection.close()
    return path


def test_loads_facility_ratings_source_counts_and_trend_grains(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "overview.duckdb")

    result = load_executive_overview(database)

    assert result["provider"]["name"] == "Bethel Home — Miravida Living"
    assert result["provider"]["ratings"] == {
        "overall": "4",
        "health_inspection": "3",
        "quality_measures": "5",
        "staffing": None,
    }
    assert result["source_counts"] == {"mds": 17, "claims": 4}
    assert result["trend_counts"]["version_count"] == 4
    assert result["trend_counts"]["observation_count"] == 4
    assert result["trend_counts"]["grain_counts"] == {
        "mds_quarter": 1,
        "mds_four_quarter_window": 1,
        "mds_annual_period": 1,
        "claims_reporting_period": 1,
    }


def test_preserves_benchmark_dispositions_and_temporal_limitations(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "overview.duckdb")

    result = load_executive_overview(database)

    assert result["benchmark_counts"] == {
        "context_only": 20,
        "suppressed": 1,
        "comparable": 0,
    }
    assert result["limitations"]["claims_observations_with_overlaps"] == 1
    assert result["limitations"]["claims_overlap_references"] == 2
    assert result["limitations"]["annual_quarter_unavailable_versions"] == 1
    assert result["limitations"]["mds_boundary_crossings"] == 1
    assert result["limitations"]["cross_publication_conflicts"] == 0
    assert result["limitations"]["ambiguous_duplicates"] == 0


def test_includes_run_and_source_processing_provenance(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "overview.duckdb")

    result = load_executive_overview(database)

    assert result["run_metadata"]["run_id"] == "run-001"
    assert result["run_metadata"]["source_database_sha256_before"] == "a"
    assert result["run_metadata"]["source_database_sha256_after"] == "a"
    assert result["run_metadata"]["boundary_config_sha256"] == "b"
    assert result["run_metadata"]["crosswalk_sha256"] == "c"
    assert result["run_metadata"]["archive_manifest"] == [
        {"vintage": "2026-06-24", "archive_sha256": "d"}
    ]
    assert result["source_processing_dates"] == {
        "provider": "2026-10-01",
        "mds": "2026-10-01",
        "claims": "2026-10-01",
    }


def test_rejects_missing_database(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="DuckDB database"):
        load_executive_overview(tmp_path / "missing.duckdb")


def test_rejects_observation_grains_without_an_explicit_dashboard_label(
    tmp_path: Path,
) -> None:
    database = _build_database(tmp_path / "overview.duckdb")
    connection = duckdb.connect(str(database))
    connection.execute(
        """
        INSERT INTO measure_trend_observations
        VALUES ('525554', 'mds', 'unknown_grain', 'resolved', false, false, '[]')
        """
    )
    connection.close()

    with pytest.raises(ValueError, match="Unsupported TASK-0014 observation grains"):
        load_executive_overview(database)


def test_rejects_duplicate_provider_rows(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "overview.duckdb", duplicate_provider=True)

    with pytest.raises(ValueError, match="exactly one provider"):
        load_executive_overview(database)


@pytest.mark.parametrize(
    ("validation_status", "source_tables_unchanged"),
    [("failed", True), ("passed", False)],
)
def test_rejects_unverified_trend_run(
    tmp_path: Path,
    validation_status: str,
    source_tables_unchanged: bool,
) -> None:
    database = _build_database(
        tmp_path / "overview.duckdb",
        validation_status=validation_status,
        source_tables_unchanged=source_tables_unchanged,
    )

    with pytest.raises(ValueError, match="TASK-0014"):
        load_executive_overview(database)


def test_database_file_is_unchanged_by_overview_load(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "overview.duckdb")
    before = hashlib.sha256(database.read_bytes()).hexdigest()

    load_executive_overview(database)

    after = hashlib.sha256(database.read_bytes()).hexdigest()
    assert after == before
