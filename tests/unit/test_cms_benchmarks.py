import decimal
import json
import pathlib

import duckdb
import pytest

from snf_quality_intelligence.cms_benchmarks import (
    compute_benchmark_comparisons,
    load_benchmark_crosswalk,
)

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


def write_crosswalk(tmp_path: pathlib.Path, entries: list[dict]) -> pathlib.Path:
    path = tmp_path / "crosswalk.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "dataset_id": "xcdc-v8bm",
                "target_ccn": "525554",
                "entries": entries,
            }
        )
    )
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
