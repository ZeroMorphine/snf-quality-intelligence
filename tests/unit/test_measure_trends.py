from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any

import duckdb
import pytest

CCN = "525554"
ROOT = Path(__file__).resolve().parents[2]
BOUNDARY_CONFIG = ROOT / "config" / "measure_specification_boundaries.json"

MDS_QUARTER_SCORE_FIELDS = tuple(f"Q{i} Measure Score" for i in range(1, 5))
MDS_QUARTER_FOOTNOTE_FIELDS = tuple(
    f"Footnote for Q{i} Measure Score" for i in range(1, 5)
)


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


def occurrence(
    row: dict[str, str],
    *,
    source_row_number: int,
    duplicate_key_status: str = "unique",
) -> dict[str, Any]:
    return {
        "source_row_number": source_row_number,
        "natural_key": {
            "Measure Code": row["Measure Code"],
            "Resident type": row["Resident type"],
            "Measure Period": row["Measure Period"],
        },
        "duplicate_key_status": duplicate_key_status,
        "row": row,
    }


def dataset(rows: list[dict[str, Any]], family: str) -> dict[str, Any]:
    return {
        "present": True,
        "filename": f"NH_QualityMsr_{family.upper()}_test.csv",
        "row_count": len(rows),
        "rows": rows,
    }


def archive_data(
    *,
    mds_rows: list[dict[str, Any]] | None = None,
    claims_rows: list[dict[str, Any]] | None = None,
    vintage: str = "2026-06-24",
    archive_hash: str = "a" * 64,
) -> dict[str, Any]:
    mds_rows = [mds_row()] if mds_rows is None else mds_rows
    claims_rows = [claims_row()] if claims_rows is None else claims_rows
    return {
        "target_ccn": CCN,
        "archives": [
            {
                "vintage": vintage,
                "archive": f"/archives/{vintage}.zip",
                "sha256": archive_hash,
                "datasets": {
                    "mds": dataset(
                        [
                            occurrence(row, source_row_number=index + 2)
                            for index, row in enumerate(mds_rows)
                        ],
                        "mds",
                    ),
                    "claims": dataset(
                        [
                            occurrence(row, source_row_number=index + 2)
                            for index, row in enumerate(claims_rows)
                        ],
                        "claims",
                    ),
                },
            }
        ],
    }


def load_boundaries() -> dict[str, Any]:
    from snf_quality_intelligence.measure_trends import load_specification_boundaries

    return load_specification_boundaries(BOUNDARY_CONFIG)


def build_versions(
    source_data: dict[str, Any],
) -> list[dict[str, Any]]:
    from snf_quality_intelligence.measure_trends import (
        build_measure_observation_versions,
    )

    return build_measure_observation_versions(source_data, load_boundaries())


def resolve(versions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from snf_quality_intelligence.measure_trends import (
        resolve_measure_trend_observations,
    )

    return resolve_measure_trend_observations(versions)


def test_loads_only_the_five_reviewed_mds_boundaries() -> None:
    boundaries = load_boundaries()

    assert boundaries["schema_version"] == "1.0"
    assert boundaries["target_ccn"] == CCN
    by_code = {item["measure_code"]: item for item in boundaries["boundaries"]}
    assert set(by_code) == {"401", "451", "479", "480", "481"}
    assert {item["effective_date"] for item in by_code.values()} == {"2026-01-01"}
    assert by_code["401"]["before"] == {
        "reference": "N028.03",
        "version": "V16",
    }
    assert by_code["401"]["after"] == {
        "reference": "N028.04",
        "version": "V18",
    }
    assert by_code["481"]["before"]["reference"] == "N031.04"
    assert by_code["481"]["after"]["reference"] == "N047.01"


def test_rejects_invalid_boundary_configuration(tmp_path: Path) -> None:
    config = tmp_path / "boundaries.json"
    config.write_text(
        '{"schema_version":"1.0","target_ccn":"525554","boundaries":[]}',
        encoding="utf-8",
    )

    from snf_quality_intelligence.measure_trends import load_specification_boundaries

    with pytest.raises(ValueError, match="five reviewed MDS boundaries"):
        load_specification_boundaries(config)


def test_mds_q1_through_q4_map_oldest_to_newest_and_keep_window_value() -> None:
    versions = build_versions(archive_data())
    quarters = [row for row in versions if row["observation_grain"] == "mds_quarter"]
    windows = [
        row for row in versions
        if row["observation_grain"] == "mds_four_quarter_window"
    ]

    assert [row["observation_period_label"] for row in quarters] == [
        "2025Q3",
        "2025Q4",
        "2026Q1",
        "2026Q2",
    ]
    assert [row["quarter_slot"] for row in quarters] == ["Q1", "Q2", "Q3", "Q4"]
    assert [row["raw_score"] for row in quarters] == [
        "10.000",
        "10.125",
        "10.250",
        "10.300",
    ]
    assert [row["period_start"] for row in quarters] == [
        "2025-07-01",
        "2025-10-01",
        "2026-01-01",
        "2026-04-01",
    ]
    assert [row["period_end"] for row in quarters] == [
        "2025-09-30",
        "2025-12-31",
        "2026-03-31",
        "2026-06-30",
    ]
    assert len(windows) == 1
    assert windows[0]["observation_period_label"] == "2025Q3-2026Q2"
    assert windows[0]["raw_score"] == "10.169"
    assert windows[0]["specification_boundary_status"] == "crosses_boundary"


@pytest.mark.parametrize(
    "period",
    [
        "2025Q3-2026Q1",
        "2025Q4-2026Q2",
        "2026Q2-2025Q3",
        "2025-2026",
        "2025Q5-2026Q4",
    ],
)
def test_rejects_malformed_reversed_or_non_four_quarter_mds_periods(
    period: str,
) -> None:
    source = archive_data(
        mds_rows=[mds_row(**{"Measure Period": period})],
    )

    with pytest.raises(ValueError, match="exactly four contiguous quarters"):
        build_versions(source)


@pytest.mark.parametrize("measure_code", ["454", "472"])
def test_footnote_28_creates_one_annual_observation_without_quarter_rows(
    measure_code: str,
) -> None:
    overrides = {"Measure Code": measure_code}
    if measure_code == "472":
        overrides["Resident type"] = "Short Stay"
    overrides.update({field: "" for field in MDS_QUARTER_SCORE_FIELDS})
    overrides.update({field: "28" for field in MDS_QUARTER_FOOTNOTE_FIELDS})
    overrides["Four Quarter Average Score"] = "6.250"
    source = archive_data(mds_rows=[mds_row(**overrides)])

    versions = build_versions(source)
    mds_versions = [row for row in versions if row["source_family"] == "mds"]

    assert len(mds_versions) == 1
    annual = mds_versions[0]
    assert annual["observation_grain"] == "mds_annual_period"
    assert annual["raw_score"] == "6.250"
    assert annual["quarter_value_state"] == "annual-quarter-unavailable"
    assert annual["raw_quarter_footnotes"] == {
        "Q1": "28",
        "Q2": "28",
        "Q3": "28",
        "Q4": "28",
    }


def test_footnote_28_with_a_quarter_score_fails_closed() -> None:
    source = archive_data(
        mds_rows=[
            mds_row(
                **{
                    "Q1 Measure Score": "1.0",
                    "Footnote for Q1 Measure Score": "28",
                }
            )
        ],
    )

    with pytest.raises(ValueError, match="footnote 28 but contains a quarterly score"):
        build_versions(source)


def test_blank_zero_and_other_footnotes_remain_distinct() -> None:
    source = archive_data(
        mds_rows=[
            mds_row(
                **{
                    "Q1 Measure Score": "0",
                    "Footnote for Q1 Measure Score": "1",
                    "Q2 Measure Score": "",
                    "Footnote for Q2 Measure Score": "",
                    "Q3 Measure Score": "3.5",
                    "Footnote for Q3 Measure Score": "A",
                }
            )
        ],
    )

    quarters = [
        row for row in build_versions(source)
        if row["observation_grain"] == "mds_quarter"
    ]

    assert quarters[0]["raw_score"] == "0"
    assert quarters[0]["value_state"] == "present"
    assert quarters[0]["raw_footnote"] == "1"
    assert quarters[1]["raw_score"] == ""
    assert quarters[1]["value_state"] == "blank/missing"
    assert quarters[2]["raw_footnote"] == "A"


def test_identical_repeated_quarters_collapse_but_keep_both_versions() -> None:
    row = mds_row()
    source = archive_data(mds_rows=[row], vintage="2026-06-24")
    second = archive_data(
        mds_rows=[{**row, "Processing Date": "2026-08-01"}],
        vintage="2026-08-26",
        archive_hash="b" * 64,
    )
    source["archives"].extend(second["archives"])

    versions = build_versions(source)
    canonical = resolve(versions)
    q1 = next(
        item for item in canonical
        if item["observation_grain"] == "mds_quarter"
        and item["observation_period_label"] == "2025Q3"
    )

    assert q1["resolution_status"] == "resolved"
    assert q1["canonical_score"] == "10.000"
    assert q1["occurrence_count"] == 2
    assert len(q1["version_ids"]) == 2


def test_conflicting_publication_score_or_footnote_has_no_canonical_value() -> None:
    original = mds_row()
    revised = mds_row(**{"Q1 Measure Score": "12.000"})
    source = archive_data(mds_rows=[original], vintage="2026-06-24")
    second = archive_data(
        mds_rows=[revised],
        vintage="2026-08-26",
        archive_hash="b" * 64,
    )
    source["archives"].extend(second["archives"])

    q1 = next(
        item for item in resolve(build_versions(source))
        if item["observation_grain"] == "mds_quarter"
        and item["observation_period_label"] == "2025Q3"
    )

    assert q1["resolution_status"] == "cross_publication_conflict"
    assert q1["value_state"] == "cross-publication-conflict"
    assert q1["canonical_score"] is None
    assert q1["occurrence_count"] == 2
    assert q1["has_cross_publication_conflict"]


def test_duplicate_natural_keys_within_one_archive_remain_ambiguous() -> None:
    original = mds_row()
    duplicate = mds_row(**{"Q1 Measure Score": "99.0"})
    source = archive_data(mds_rows=[original, duplicate])
    for item in source["archives"][0]["datasets"]["mds"]["rows"]:
        item["duplicate_key_status"] = "duplicate_key_ambiguous"

    q1 = next(
        item for item in resolve(build_versions(source))
        if item["observation_grain"] == "mds_quarter"
        and item["observation_period_label"] == "2025Q3"
    )

    assert q1["resolution_status"] == "duplicate_key_ambiguous"
    assert q1["value_state"] == "duplicate-key-ambiguous"
    assert q1["canonical_score"] is None
    assert q1["occurrence_count"] == 2
    assert not q1["has_cross_publication_conflict"]


def test_claims_keep_exact_date_ranges_and_report_overlapping_windows() -> None:
    claims = [
        claims_row(**{"Measure Period": "20241001-20250930"}),
        claims_row(**{"Measure Period": "20250101-20251231"}),
        claims_row(**{"Measure Period": "20250401-20260331"}),
    ]
    source = archive_data(mds_rows=[], claims_rows=claims)
    versions = build_versions(source)
    canonical = resolve(versions)
    periods = [
        row for row in canonical
        if row["source_family"] == "claims"
    ]

    assert {row["observation_grain"] for row in periods} == {
        "claims_reporting_period"
    }
    assert {(row["period_start"], row["period_end"]) for row in periods} == {
        ("2024-10-01", "2025-09-30"),
        ("2025-01-01", "2025-12-31"),
        ("2025-04-01", "2026-03-31"),
    }
    assert all(len(row["overlapping_period_labels"]) == 2 for row in periods)
    assert all("score_change_from_prior_quarter" not in row for row in periods)
    assert all(row["canonical_adjusted_score"] == "0.10" for row in periods)


@pytest.mark.parametrize(
    "period",
    ["20250101-20241231", "20251301-20260331", "2025-01-01/2025-12-31"],
)
def test_rejects_invalid_or_reversed_claims_periods(period: str) -> None:
    source = archive_data(
        mds_rows=[],
        claims_rows=[claims_row(**{"Measure Period": period})],
    )

    with pytest.raises(ValueError, match="valid YYYYMMDD-YYYYMMDD"):
        build_versions(source)


def test_specification_boundary_splits_quarters_and_blocks_cross_boundary_delta() -> None:
    source = archive_data(
        mds_rows=[
            mds_row(
                **{
                    "Q1 Measure Score": "1",
                    "Q2 Measure Score": "2",
                    "Q3 Measure Score": "3",
                    "Q4 Measure Score": "4",
                }
            )
        ],
        claims_rows=[],
    )
    versions = build_versions(source)
    quarters = [row for row in versions if row["observation_grain"] == "mds_quarter"]
    canonical = resolve(versions)
    trend = {
        row["observation_period_label"]: row
        for row in canonical
        if row["observation_grain"] == "mds_quarter"
    }

    by_period = {row["observation_period_label"]: row for row in quarters}
    assert by_period["2025Q3"]["specification_segment"] == "N028.03|V16"
    assert by_period["2026Q1"]["specification_segment"] == "N028.04|V18"
    assert trend["2025Q3"].get("score_change_from_prior_quarter") is None
    assert trend["2025Q4"]["score_change_from_prior_quarter"] == "1"
    assert trend["2026Q1"].get("score_change_from_prior_quarter") is None
    assert trend["2026Q2"]["score_change_from_prior_quarter"] == "1"


def test_quarter_differences_require_present_consecutive_unfootnoted_values() -> None:
    source = archive_data(
        mds_rows=[
            mds_row(
                **{
                    "Q1 Measure Score": "1.000",
                    "Footnote for Q1 Measure Score": "A",
                    "Q2 Measure Score": "",
                    "Q3 Measure Score": "3.125",
                    "Q4 Measure Score": "3.250",
                }
            )
        ],
        claims_rows=[],
    )

    trend = {
        row["observation_period_label"]: row
        for row in resolve(build_versions(source))
        if row["observation_grain"] == "mds_quarter"
    }

    assert trend["2025Q3"].get("score_change_from_prior_quarter") is None
    assert trend["2025Q4"].get("score_change_from_prior_quarter") is None
    assert trend["2026Q1"].get("score_change_from_prior_quarter") is None
    assert trend["2026Q2"]["score_change_from_prior_quarter"] == "0.125"



def test_overlapping_mds_windows_in_same_publication_do_not_duplicate_quarters() -> None:
    source = archive_data(
        mds_rows=[
            mds_row(**{"Measure Period": "2024Q3-2025Q2"}),
            mds_row(**{"Measure Period": "2025Q1-2025Q4"}),
        ],
    )

    canonical = resolve(build_versions(source))
    shared_quarter = next(
        item for item in canonical
        if item["observation_grain"] == "mds_quarter"
        and item["observation_period_label"] == "2025Q1"
    )

    assert shared_quarter["resolution_status"] == "duplicate_key_ambiguous"
    assert shared_quarter["canonical_score"] is None
    assert shared_quarter["occurrence_count"] == 2


def test_footnote_only_revision_is_a_publication_conflict() -> None:
    original = mds_row()
    revised = mds_row(**{"Footnote for Q1 Measure Score": "1"})
    source = archive_data(mds_rows=[original], vintage="2026-06-24")
    second = archive_data(
        mds_rows=[revised],
        vintage="2026-08-26",
        archive_hash="b" * 64,
    )
    source["archives"].extend(second["archives"])

    q1 = next(
        item for item in resolve(build_versions(source))
        if item["observation_grain"] == "mds_quarter"
        and item["observation_period_label"] == "2025Q3"
    )

    assert q1["resolution_status"] == "cross_publication_conflict"
    assert q1["canonical_score"] is None


def test_quarter_difference_uses_decimal_precision_without_float_rounding() -> None:
    source = archive_data(
        mds_rows=[
            mds_row(
                **{
                    "Q1 Measure Score": "1.0000000000000000001",
                    "Q2 Measure Score": "1.0000000000000000003",
                    "Q3 Measure Score": "",
                    "Q4 Measure Score": "",
                }
            )
        ],
        claims_rows=[],
    )

    trend = {
        row["observation_period_label"]: row
        for row in resolve(build_versions(source))
        if row["observation_grain"] == "mds_quarter"
    }

    assert trend["2025Q4"]["score_change_from_prior_quarter"] == (
        "2E-19"
    )



def test_retains_existing_crosswalk_specification_metadata_for_both_families() -> None:
    source = archive_data(
        mds_rows=[mds_row(**{"Measure Code": "404"})],
        claims_rows=[claims_row(**{"Measure Code": "521"})],
    )
    versions = build_versions(source)
    mds_version = next(
        item for item in versions
        if item["source_family"] == "mds" and item["observation_grain"] == "mds_quarter"
    )
    claims_version = next(
        item for item in versions if item["source_family"] == "claims"
    )

    assert mds_version["specification_reference"] == "N029.03 (V16/V18)"
    assert mds_version["specification_version"] == "V16/V18"
    assert mds_version["specification_segment"] == "N029.03 (V16/V18)|V16/V18"
    assert "June 2025 update" in claims_version["specification_reference"]
    assert "June 2025 technical specification" in claims_version["specification_version"]
    assert claims_version["specification_segment"] == "not_applicable"
    assert claims_version["specification_boundary_status"] == (
        "claims_version_retained_not_temporally_segmented"
    )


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
) -> Path:
    mds = mds_row(**{"Processing Date": vintage})
    claims = claims_row(**{"Processing Date": vintage})
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        if include_mds:
            archive.writestr("NH_QualityMsr_MDS_test.csv", _csv_content([mds]))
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


def test_cli_builds_trend_database_from_explicit_archives(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from snf_quality_intelligence.measure_trend_database import main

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

    assert main(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "success"
    assert Path(result["database_path"]).is_file()
    assert result["source_tables_unchanged"] is True
    assert result["counts"]["version_count"] == 18
