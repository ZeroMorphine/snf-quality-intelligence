import hashlib
from pathlib import Path

import duckdb
import pytest

from snf_quality_intelligence.dashboard_data import (
    load_benchmark_context,
    load_executive_overview,
)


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

    benchmark_columns = """
        source_family VARCHAR,
        p1_column VARCHAR,
        measure_code VARCHAR,
        resident_type VARCHAR,
        published_measure_period VARCHAR,
        unit VARCHAR,
        difference_unit VARCHAR,
        specification_reference VARCHAR,
        specification_version VARCHAR,
        temporal_basis VARCHAR,
        status VARCHAR,
        rationale VARCHAR,
        benchmark_processing_date VARCHAR,
        p0_processing_date VARCHAR,
        facility_value VARCHAR,
        wi_benchmark_value VARCHAR,
        nation_benchmark_value VARCHAR,
        delta_wi VARCHAR,
        delta_nation VARCHAR,
        suppression_reason VARCHAR
    """
    connection.execute(f"CREATE TABLE benchmark_comparisons ({benchmark_columns})")
    benchmark_rows = []
    mds_measures = [
        ("401", "Long Stay"), ("404", "Long Stay"), ("406", "Long Stay"),
        ("407", "Long Stay"), ("408", "Long Stay"), ("409", "Long Stay"),
        ("410", "Long Stay"), ("415", "Long Stay"), ("430", "Short Stay"),
        ("434", "Short Stay"), ("451", "Long Stay"), ("452", "Long Stay"),
        ("454", "Long Stay"), ("472", "Short Stay"), ("479", "Long Stay"),
        ("480", "Long Stay"),
    ]
    claims_measures = [
        ("521", "Short Stay"), ("522", "Short Stay"),
        ("551", "Long Stay"), ("552", "Long Stay"),
    ]
    for family, measures, period in (
        ("mds", mds_measures, "2025Q3-2026Q2"),
        ("claims", claims_measures, "20250401-20260331"),
    ):
        for measure_code, resident_type in measures:
            unit = (
                "rate_per_1000_long_stay_resident_days"
                if measure_code in {"551", "552"}
                else "percentage"
            )
            benchmark_rows.append(
                (
                    family, f"CMS measure {measure_code}", measure_code, resident_type,
                    period, unit, "percentage_points", f"spec-{measure_code}",
                    "V18", "benchmark reporting period not established", "context_only",
                    "Processing date is not a matched reporting period.",
                    "2026-11-01", "2026-10-01", "10.5", "8.4", "9.1",
                    None, None, None,
                )
            )
    benchmark_rows.append(
        (
            "mds", "CMS antipsychotic measure", "481", "Long Stay",
            "2025Q3-2026Q2", "percentage", "percentage_points", "N031.04",
            "legacy-to-hybrid", "Specification transition", "suppressed",
            "The measure period crosses a definition transition.",
            "2026-11-01", "2026-10-01", None, None, None, None, None,
            "Measure period crosses the legacy-to-hybrid transition.",
        )
    )
    connection.executemany(
        "INSERT INTO benchmark_comparisons VALUES (" + ", ".join(["?"] * 20) + ")",
        benchmark_rows,
    )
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
            'benchmark-run-001', '2026-12-12T07:02:50Z', 'xcdc-v8bm',
            '525554', '2026-12-12T06:36:09Z', '2026-11-01',
            '/external/p0.duckdb', 'a' || repeat('a', 63),
            'config/benchmark_crosswalk.json', 'b' || repeat('b', 63),
            54, 21, 0, 20, 1, true
        )
        """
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


def test_loads_benchmark_context_with_separate_source_values_and_dates(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "benchmark-context.duckdb")

    result = load_benchmark_context(database)

    assert result["status_counts"] == {
        "context_only": 20,
        "suppressed": 1,
        "comparable": 0,
    }
    context = next(
        row for row in result["comparisons"]
        if row["source_family"] == "mds" and row["measure_code"] == "401"
    )
    assert context["facility_value"] == "10.5"
    assert context["wi_benchmark_value"] == "8.4"
    assert context["nation_benchmark_value"] == "9.1"
    assert context["published_measure_period"] == "2025Q3-2026Q2"
    assert context["p0_processing_date"] == "2026-10-01"
    assert context["benchmark_processing_date"] == "2026-11-01"
    assert context["delta_wi"] is None
    assert context["delta_nation"] is None

    suppressed = next(
        row for row in result["comparisons"] if row["measure_code"] == "481"
    )
    assert suppressed["status"] == "suppressed"
    assert all(
        suppressed[field] is None
        for field in (
            "facility_value", "wi_benchmark_value", "nation_benchmark_value",
            "delta_wi", "delta_nation",
        )
    )
    assert "legacy-to-hybrid" in suppressed["suppression_reason"]
    assert result["run_metadata"]["source_dataset_id"] == "xcdc-v8bm"
    assert result["run_metadata"]["p0_table_invariance_verified"] is True


def test_context_only_benchmark_data_loader_rejects_any_delta(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "invalid-context.delta.duckdb")
    connection = duckdb.connect(str(database))
    connection.execute(
        "UPDATE benchmark_comparisons SET delta_wi = '1.2' "
        "WHERE status = 'context_only' AND measure_code = '401'"
    )
    connection.close()

    with pytest.raises(ValueError, match="context_only.*delta|delta.*context_only"):
        load_benchmark_context(database)


def test_benchmark_data_loader_rejects_numeric_values_on_suppressed_rows(
    tmp_path: Path,
) -> None:
    database = _build_database(tmp_path / "invalid-context.suppressed.duckdb")
    connection = duckdb.connect(str(database))
    connection.execute(
        "UPDATE benchmark_comparisons SET wi_benchmark_value = '7.2' "
        "WHERE status = 'suppressed'"
    )
    connection.close()

    with pytest.raises(ValueError, match="suppressed.*numeric|numeric.*suppressed"):
        load_benchmark_context(database)


def test_benchmark_data_loader_reconciles_run_metadata_counts(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "invalid-context.counts.duckdb")
    connection = duckdb.connect(str(database))
    connection.execute(
        "UPDATE benchmark_run_metadata SET context_only_count = 19"
    )
    connection.close()

    with pytest.raises(ValueError, match="benchmark.*count|count.*benchmark"):
        load_benchmark_context(database)


def test_benchmark_context_loader_preserves_database_hash(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "benchmark-read-only.duckdb")
    before = hashlib.sha256(database.read_bytes()).hexdigest()

    load_benchmark_context(database)

    after = hashlib.sha256(database.read_bytes()).hexdigest()
    assert after == before
