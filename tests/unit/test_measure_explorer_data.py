import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from snf_quality_intelligence.measure_explorer_data import load_measure_explorer


OBSERVATION_COLUMNS = (
    "source_family", "ccn", "measure_code", "measure_description", "resident_type",
    "observation_grain", "observation_period_label", "period_start", "period_end",
    "specification_reference", "specification_version", "specification_segment",
    "specification_boundary_status", "resolution_status", "value_state", "occurrence_count",
    "version_ids_json", "source_vintages_json", "archive_hashes_json", "source_files_json",
    "source_row_numbers_json", "within_publication_duplicate", "has_cross_publication_conflict",
    "quarter_value_state", "canonical_score", "canonical_footnote",
    "canonical_adjusted_score", "canonical_observed_score", "canonical_expected_score",
    "overlapping_period_labels_json",
)


def _row(**overrides) -> dict:
    row = {
        "source_family": "mds",
        "ccn": "525554",
        "measure_code": "401",
        "measure_description": "Long-stay measure example",
        "resident_type": "Long-Stay",
        "observation_grain": "mds_quarter",
        "observation_period_label": "2025Q1",
        "period_start": "2025-01-01",
        "period_end": "2025-03-31",
        "specification_reference": "CMS specification",
        "specification_version": "2.0",
        "specification_segment": "CMS specification|2.0",
        "specification_boundary_status": "after",
        "resolution_status": "resolved",
        "value_state": "present",
        "occurrence_count": 3,
        "version_ids_json": json.dumps(["version-a", "version-b"]),
        "source_vintages_json": json.dumps(["2026-06-24", "2026-08-26"]),
        "archive_hashes_json": json.dumps(["a" * 64]),
        "source_files_json": json.dumps(["mds.csv"]),
        "source_row_numbers_json": json.dumps([{"vintage": "2026-06-24", "row_number": 2}]),
        "within_publication_duplicate": False,
        "has_cross_publication_conflict": False,
        "quarter_value_state": "present",
        "canonical_score": "10.5",
        "canonical_footnote": "12",
        "canonical_adjusted_score": None,
        "canonical_observed_score": None,
        "canonical_expected_score": None,
        "overlapping_period_labels_json": "[]",
    }
    row.update(overrides)
    for field in (
        "version_ids_json", "source_vintages_json", "archive_hashes_json",
        "source_files_json", "source_row_numbers_json", "overlapping_period_labels_json",
    ):
        if isinstance(row[field], (list, dict)):
            row[field] = json.dumps(row[field])
    return row


def _build_database(
    path: Path,
    *,
    validation_status: str = "passed",
    source_tables_unchanged: bool = True,
) -> Path:
    connection = duckdb.connect(str(path))
    connection.execute(
        """
        CREATE TABLE measure_trend_observations (
            source_family VARCHAR, ccn VARCHAR, measure_code VARCHAR,
            measure_description VARCHAR, resident_type VARCHAR,
            observation_grain VARCHAR, observation_period_label VARCHAR,
            period_start VARCHAR, period_end VARCHAR,
            specification_reference VARCHAR, specification_version VARCHAR,
            specification_segment VARCHAR, specification_boundary_status VARCHAR,
            resolution_status VARCHAR, value_state VARCHAR, occurrence_count BIGINT,
            version_ids_json VARCHAR, source_vintages_json VARCHAR,
            archive_hashes_json VARCHAR, source_files_json VARCHAR,
            source_row_numbers_json VARCHAR, within_publication_duplicate BOOLEAN,
            has_cross_publication_conflict BOOLEAN, quarter_value_state VARCHAR,
            canonical_score VARCHAR, canonical_footnote VARCHAR,
            canonical_adjusted_score VARCHAR, canonical_observed_score VARCHAR,
            canonical_expected_score VARCHAR, overlapping_period_labels_json VARCHAR
        )
        """
    )
    rows = [
        _row(),
        _row(
            observation_period_label="2025Q2",
            period_start="2025-04-01",
            period_end="2025-06-30",
            value_state="blank/missing",
            canonical_score=None,
            canonical_footnote="",
        ),
        _row(
            observation_period_label="2025Q3",
            period_start="2025-07-01",
            period_end="2025-09-30",
            canonical_score="15.5",
            canonical_footnote="",
        ),
        _row(
            observation_period_label="2025Q4",
            period_start="2025-10-01",
            period_end="2025-12-31",
            resolution_status="cross_publication_conflict",
            value_state="cross-publication-conflict",
            canonical_score=None,
            canonical_footnote=None,
            has_cross_publication_conflict=True,
        ),
        _row(
            observation_grain="mds_four_quarter_window",
            observation_period_label="2024Q1-2024Q4",
            period_start="2024-01-01",
            period_end="2024-12-31",
            canonical_score="11.2",
            canonical_footnote="",
        ),
        _row(
            measure_code="454",
            measure_description="Annual measure example",
            observation_grain="mds_annual_period",
            observation_period_label="2024Q1-2024Q4",
            period_start="2024-01-01",
            period_end="2024-12-31",
            quarter_value_state="annual-quarter-unavailable",
            canonical_score="88",
            canonical_footnote="28",
        ),
        _row(
            source_family="claims",
            measure_code="521",
            measure_description="Claims measure example",
            resident_type="All",
            observation_grain="claims_reporting_period",
            observation_period_label="20250101-20251231",
            period_start="2025-01-01",
            period_end="2025-12-31",
            specification_segment="not_applicable",
            specification_boundary_status="claims_version_retained_not_temporally_segmented",
            canonical_score=None,
            canonical_footnote="",
            canonical_adjusted_score="3.4",
            canonical_observed_score="4.1",
            canonical_expected_score="4.5",
            overlapping_period_labels_json=json.dumps(["20250401-20260331"]),
        ),
        _row(ccn="999999"),
    ]
    placeholders = ", ".join("?" for _ in OBSERVATION_COLUMNS)
    insert = (
        "INSERT INTO measure_trend_observations ("
        + ", ".join(OBSERVATION_COLUMNS)
        + f") VALUES ({placeholders})"
    )
    for row in rows:
        connection.execute(insert, [row[column] for column in OBSERVATION_COLUMNS])

    connection.execute(
        """
        CREATE TABLE measure_trend_run_metadata (
            run_id VARCHAR, created_at_utc VARCHAR, validation_status VARCHAR,
            target_ccn VARCHAR, source_database_sha256_before VARCHAR,
            source_database_sha256_after VARCHAR, source_tables_unchanged BOOLEAN
        )
        """
    )
    connection.execute(
        """
        INSERT INTO measure_trend_run_metadata VALUES
        ('run-001', '2026-12-12T18:46:59Z', ?, '525554', 'a', 'a', ?)
        """,
        [validation_status, source_tables_unchanged],
    )
    connection.close()
    return path


def test_loads_canonical_observations_and_parses_source_lineage(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "trends.duckdb")

    result = load_measure_explorer(database)

    assert len(result["observations"]) == 7
    assert result["run_metadata"]["run_id"] == "run-001"
    quarter = next(
        row for row in result["observations"]
        if row["observation_period_label"] == "2025Q1"
    )
    assert quarter["observation_period_label"] == "2025Q1"
    assert quarter["source_vintages"] == ["2026-06-24", "2026-08-26"]
    assert quarter["version_ids"] == ["version-a", "version-b"]
    claims = next(row for row in result["observations"] if row["source_family"] == "claims")
    assert claims["canonical_adjusted_score"] == "3.4"
    assert claims["overlapping_period_labels"] == ["20250401-20260331"]


def test_rejects_missing_database(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="DuckDB database"):
        load_measure_explorer(tmp_path / "missing.duckdb")


@pytest.mark.parametrize(
    ("validation_status", "source_tables_unchanged"),
    [("failed", True), ("passed", False)],
)
def test_rejects_unvalidated_trend_run(
    tmp_path: Path,
    validation_status: str,
    source_tables_unchanged: bool,
) -> None:
    database = _build_database(
        tmp_path / "trends.duckdb",
        validation_status=validation_status,
        source_tables_unchanged=source_tables_unchanged,
    )

    with pytest.raises(ValueError, match="TASK-0014"):
        load_measure_explorer(database)


def test_rejects_unknown_observation_grain(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "trends.duckdb")
    connection = duckdb.connect(str(database))
    row = _row(observation_grain="future_unknown_grain")
    placeholders = ", ".join("?" for _ in OBSERVATION_COLUMNS)
    connection.execute(
        "INSERT INTO measure_trend_observations VALUES (" + placeholders + ")",
        [row[column] for column in OBSERVATION_COLUMNS],
    )
    connection.close()

    with pytest.raises(ValueError, match="Unsupported TASK-0014 observation grain"):
        load_measure_explorer(database)


def test_rejects_invalid_lineage_json(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "trends.duckdb")
    connection = duckdb.connect(str(database))
    connection.execute(
        """
        UPDATE measure_trend_observations
        SET source_vintages_json = 'not-json'
        WHERE observation_period_label = '2025Q1'
        """
    )
    connection.close()

    with pytest.raises(ValueError, match="Invalid JSON in source_vintages_json"):
        load_measure_explorer(database)


def test_database_hash_is_unchanged_by_explorer_load(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "trends.duckdb")
    before = hashlib.sha256(database.read_bytes()).hexdigest()

    load_measure_explorer(database)

    after = hashlib.sha256(database.read_bytes()).hexdigest()
    assert after == before
