from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import duckdb
import pytest

from snf_quality_intelligence.measure_coverage_audit import audit_measure_coverage

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = REPOSITORY_ROOT / "config"
CCN = "525554"


def _observation(
    *,
    family: str,
    code: str,
    resident_type: str,
    grain: str,
    period: str,
    start: str,
    end: str,
    segment: str,
    boundary_status: str,
    resolution: str = "resolved",
    value_state: str = "present",
    score: str | None = "1.0",
    footnote: str = "",
    delta: str | None = None,
    overlaps: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "source_family": family,
        "ccn": CCN,
        "measure_code": code,
        "measure_description": f"Measure {code}",
        "resident_type": resident_type,
        "observation_grain": grain,
        "observation_period_label": period,
        "period_start": start,
        "period_end": end,
        "specification_reference": segment.split("|")[0],
        "specification_version": segment.split("|")[-1],
        "specification_segment": segment,
        "specification_boundary_status": boundary_status,
        "resolution_status": resolution,
        "value_state": value_state,
        "canonical_score": score,
        "canonical_footnote": footnote,
        "score_change_from_prior_quarter": delta,
        "overlapping_period_labels_json": json.dumps(overlaps or []),
    }


def _database(path: Path, observations: list[dict[str, Any]]) -> None:
    connection = duckdb.connect(str(path))
    try:
        connection.execute(
            """
            CREATE TABLE measure_trend_observations (
                source_family VARCHAR,
                ccn VARCHAR,
                measure_code VARCHAR,
                measure_description VARCHAR,
                resident_type VARCHAR,
                observation_grain VARCHAR,
                observation_period_label VARCHAR,
                period_start VARCHAR,
                period_end VARCHAR,
                specification_reference VARCHAR,
                specification_version VARCHAR,
                specification_segment VARCHAR,
                specification_boundary_status VARCHAR,
                resolution_status VARCHAR,
                value_state VARCHAR,
                canonical_score VARCHAR,
                canonical_footnote VARCHAR,
                score_change_from_prior_quarter VARCHAR,
                overlapping_period_labels_json VARCHAR
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE measure_observation_versions (
                ccn VARCHAR,
                version_id VARCHAR
            )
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
                version_count BIGINT,
                observation_count BIGINT,
                source_tables_unchanged BOOLEAN
            )
            """
        )
        columns = list(observations[0]) if observations else []
        if columns:
            connection.executemany(
                f"INSERT INTO measure_trend_observations "
                f"({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
                [tuple(row[column] for column in columns) for row in observations],
            )
        connection.executemany(
            "INSERT INTO measure_observation_versions VALUES (?, ?)",
            [(CCN, f"version-{index}") for index in range(8)],
        )
        connection.execute(
            """
            INSERT INTO measure_trend_run_metadata VALUES
            ('test-run', '2026-12-12T00:00:00+00:00', 'passed', ?,
             ?, ?, 8, ?, true)
            """,
            [CCN, "a" * 64, "a" * 64, len(observations)],
        )
    finally:
        connection.close()


def _sample_observations() -> list[dict[str, Any]]:
    rows = [
        _observation(
            family="mds", code="401", resident_type="Long Stay",
            grain="mds_quarter", period="2025Q3", start="2025-07-01",
            end="2025-09-30", segment="N028.03|V16",
            boundary_status="before",
        ),
        _observation(
            family="mds", code="401", resident_type="Long Stay",
            grain="mds_quarter", period="2025Q4", start="2025-10-01",
            end="2025-12-31", segment="N028.03|V16",
            boundary_status="before", delta="0.1",
        ),
        _observation(
            family="mds", code="401", resident_type="Long Stay",
            grain="mds_quarter", period="2026Q1", start="2026-01-01",
            end="2026-03-31", segment="N028.04|V18",
            boundary_status="after",
        ),
        _observation(
            family="mds", code="401", resident_type="Long Stay",
            grain="mds_quarter", period="2026Q2", start="2026-04-01",
            end="2026-06-30", segment="N028.04|V18",
            boundary_status="after", delta="0.2",
        ),
        _observation(
            family="mds", code="404", resident_type="Long Stay",
            grain="mds_quarter", period="2025Q4", start="2025-10-01",
            end="2025-12-31", segment="N029.03|V16/V18",
            boundary_status="no_documented_boundary", footnote="A",
        ),
        _observation(
            family="mds", code="404", resident_type="Long Stay",
            grain="mds_quarter", period="2026Q1", start="2026-01-01",
            end="2026-03-31", segment="N029.03|V16/V18",
            boundary_status="no_documented_boundary",
        ),
        _observation(
            family="mds", code="404", resident_type="Long Stay",
            grain="mds_quarter", period="2026Q2", start="2026-04-01",
            end="2026-06-30", segment="N029.03|V16/V18",
            boundary_status="no_documented_boundary", delta="0.1",
        ),
        _observation(
            family="mds", code="407", resident_type="Long Stay",
            grain="mds_quarter", period="2025Q3", start="2025-07-01",
            end="2025-09-30", segment="N024.02|V16/V18",
            boundary_status="no_documented_boundary",
            resolution="cross_publication_conflict",
            value_state="cross-publication-conflict", score=None,
        ),
        _observation(
            family="mds", code="407", resident_type="Long Stay",
            grain="mds_quarter", period="2025Q4", start="2025-10-01",
            end="2025-12-31", segment="N024.02|V16/V18",
            boundary_status="no_documented_boundary",
            value_state="blank/missing", score=None,
        ),
        _observation(
            family="mds", code="454", resident_type="Long Stay",
            grain="mds_annual_period", period="2024Q3-2025Q2",
            start="2024-07-01", end="2025-06-30",
            segment="N016.03|annual", boundary_status="no_documented_boundary",
        ),
        _observation(
            family="claims", code="521", resident_type="Short Stay",
            grain="claims_reporting_period", period="20241001-20250930",
            start="2024-10-01", end="2025-09-30",
            segment="claims|June 2025", boundary_status="not_applicable",
            overlaps=["20250101-20251231"],
        ),
        _observation(
            family="claims", code="521", resident_type="Short Stay",
            grain="claims_reporting_period", period="20250101-20251231",
            start="2025-01-01", end="2025-12-31",
            segment="claims|June 2025", boundary_status="not_applicable",
            overlaps=["20241001-20250930"],
        ),
    ]
    # The rolling MDS window is kept separate from quarter-native points.
    rows.append(
        _observation(
            family="mds", code="401", resident_type="Long Stay",
            grain="mds_four_quarter_window", period="2025Q3-2026Q2",
            start="2025-07-01", end="2026-06-30",
            segment="crosses_boundary", boundary_status="crosses_boundary",
        )
    )
    return rows


def _by_code(report: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (item["source_family"], item["measure_code"]): item
        for item in report["measures"]
    }


def test_audit_reports_all_policy_measures_including_zero_observation_rows(
    tmp_path: Path,
) -> None:
    database = tmp_path / "trends.duckdb"
    _database(database, _sample_observations())

    report = audit_measure_coverage(database, config_dir=CONFIG_DIR)

    assert report["audit_status"] == "passed"
    assert report["audit_mode"] == "read_only"
    assert report["target_ccn"] == CCN
    assert len(report["measures"]) == 21
    assert report["summary"]["policy_measure_count"] == 21
    assert report["summary"]["forecast_eligible_count"] == 0
    assert any(
        item["event_type"] == "scheduled_risk_adjustment_update"
        and item["effective_date"] == "2027-01-01"
        and item["measure_code"] == "451"
        for item in report["specification_timeline"]
    )
    assert any(
        item["event_type"] == "scheduled_risk_adjustment_update"
        and item["effective_date"] == "2027-01-01"
        and item["measure_code"] == "406"
        for item in report["specification_timeline"]
    )

    measures = _by_code(report)
    assert measures[("mds", "406")]["observation_summary"]["total"] == 0
    assert measures[("mds", "406")]["observation_summary"]["coverage_state"] == (
        "no_observations"
    )



def test_quarter_trajectories_split_at_risk_adjustment_recalibration(
    tmp_path: Path,
) -> None:
    rows = [
        _observation(
            family="mds", code="406", resident_type="Long Stay",
            grain="mds_quarter", period="2026Q3", start="2026-07-01",
            end="2026-09-30", segment="N026.03|V16/V18",
            boundary_status="no_documented_boundary",
        ),
        _observation(
            family="mds", code="406", resident_type="Long Stay",
            grain="mds_quarter", period="2026Q4", start="2026-10-01",
            end="2026-12-31", segment="N026.03|V16/V18",
            boundary_status="no_documented_boundary", delta="0.1",
        ),
        _observation(
            family="mds", code="406", resident_type="Long Stay",
            grain="mds_quarter", period="2027Q1", start="2027-01-01",
            end="2027-03-31", segment="N026.03|V16/V18",
            boundary_status="no_documented_boundary", delta="0.2",
        ),
        _observation(
            family="mds", code="406", resident_type="Long Stay",
            grain="mds_quarter", period="2027Q2", start="2027-04-01",
            end="2027-06-30", segment="N026.03|V16/V18",
            boundary_status="no_documented_boundary", delta="0.3",
        ),
    ]
    database = tmp_path / "trends.duckdb"
    _database(database, rows)

    report = audit_measure_coverage(database)
    trajectory = _by_code(report)[("mds", "406")]["quarter_trajectory"]

    assert trajectory["displayable_points"] == 4
    assert trajectory["connected_segments"] == 2
    assert trajectory["specification_segments"] == 1
    assert trajectory["risk_adjustment_segments"] == 2
    assert trajectory["adjacent_score_differences_available"] == 2


def test_quarter_trajectories_split_at_specification_boundaries(
    tmp_path: Path,
) -> None:
    database = tmp_path / "trends.duckdb"
    _database(database, _sample_observations())

    measures = _by_code(audit_measure_coverage(database, config_dir=CONFIG_DIR))
    quarter_summary = measures[("mds", "401")]["quarter_trajectory"]

    assert quarter_summary["displayable_points"] == 4
    assert quarter_summary["specification_segments"] == 2
    assert quarter_summary["connected_segments"] == 2
    assert quarter_summary["longest_consecutive_points"] == 2
    assert quarter_summary["adjacent_score_differences_available"] == 2
    assert quarter_summary["cross_boundary_observations"] == 0


def test_footnoted_quarters_remain_visible_but_are_annotated(
    tmp_path: Path,
) -> None:
    database = tmp_path / "trends.duckdb"
    _database(database, _sample_observations())

    measures = _by_code(audit_measure_coverage(database, config_dir=CONFIG_DIR))
    quarter_summary = measures[("mds", "404")]["quarter_trajectory"]

    assert quarter_summary["displayable_points"] == 3
    assert quarter_summary["footnoted_points"] == 1
    assert quarter_summary["unfootnoted_points"] == 2
    assert quarter_summary["connected_segments"] == 1
    assert quarter_summary["longest_consecutive_points"] == 3
    assert quarter_summary["adjacent_score_differences_available"] == 1


def test_conflicted_and_missing_quarters_are_not_plotted_as_values(
    tmp_path: Path,
) -> None:
    database = tmp_path / "trends.duckdb"
    _database(database, _sample_observations())

    measures = _by_code(audit_measure_coverage(database, config_dir=CONFIG_DIR))
    quarter_summary = measures[("mds", "407")]["quarter_trajectory"]

    assert quarter_summary["displayable_points"] == 0
    assert quarter_summary["conflict_or_duplicate_observations"] == 1
    assert quarter_summary["blank_or_missing_observations"] == 1


def test_annual_and_rolling_windows_remain_separate_from_quarter_trajectory(
    tmp_path: Path,
) -> None:
    database = tmp_path / "trends.duckdb"
    _database(database, _sample_observations())

    measures = _by_code(audit_measure_coverage(database, config_dir=CONFIG_DIR))

    assert measures[("mds", "454")]["annual_history"]["periods"] == 1
    assert measures[("mds", "401")]["rolling_window_context"]["periods"] == 1
    assert measures[("mds", "401")]["quarter_trajectory"]["displayable_points"] == 4


def test_claims_windows_are_reported_as_overlapping_exact_periods_not_a_trajectory(
    tmp_path: Path,
) -> None:
    database = tmp_path / "trends.duckdb"
    _database(database, _sample_observations())

    measures = _by_code(audit_measure_coverage(database, config_dir=CONFIG_DIR))
    claims = measures[("claims", "521")]["claims_history"]

    assert claims["exact_reporting_periods"] == 2
    assert claims["periods_with_overlaps"] == 2
    assert claims["quarterization"] == "prohibited"
    assert claims["period_to_period_delta"] == "prohibited"


def test_audit_preserves_database_hash_and_reports_source_run_metadata(
    tmp_path: Path,
) -> None:
    database = tmp_path / "trends.duckdb"
    _database(database, _sample_observations())
    before = hashlib.sha256(database.read_bytes()).hexdigest()

    report = audit_measure_coverage(database, config_dir=CONFIG_DIR)

    after = hashlib.sha256(database.read_bytes()).hexdigest()
    assert before == after
    assert report["database"]["sha256_before"] == before
    assert report["database"]["sha256_after"] == after
    assert report["source_run"]["run_id"] == "test-run"
    assert report["source_run"]["source_tables_unchanged"] is True
    assert report["source_run"]["source_database_sha256_before"] == "a" * 64
    assert report["source_run"]["source_database_sha256_after"] == "a" * 64


def test_audit_fails_closed_when_required_trend_tables_are_missing(
    tmp_path: Path,
) -> None:
    database = tmp_path / "incomplete.duckdb"
    connection = duckdb.connect(str(database))
    connection.execute("CREATE TABLE unrelated (value INTEGER)")
    connection.close()

    with pytest.raises(ValueError, match="missing required trend tables"):
        audit_measure_coverage(database, config_dir=CONFIG_DIR)
