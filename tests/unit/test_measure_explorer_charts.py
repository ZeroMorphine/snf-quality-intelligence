import pytest

from snf_quality_intelligence.measure_explorer_data import prepare_chart_data


def _row(
    period: str,
    value: str | None,
    *,
    segment: str = "CMS spec|2.0",
    status: str = "resolved",
    value_state: str = "present",
    footnote: str = "",
    family: str = "mds",
    grain: str = "mds_quarter",
) -> dict:
    return {
        "source_family": family,
        "measure_code": "401",
        "measure_description": "Example CMS measure",
        "resident_type": "Long-Stay",
        "observation_grain": grain,
        "observation_period_label": period,
        "specification_segment": segment,
        "resolution_status": status,
        "value_state": value_state,
        "canonical_score": value,
        "canonical_adjusted_score": value if family == "claims" else None,
        "canonical_footnote": footnote,
        "period_start": period,
        "period_end": period,
    }


def test_quarter_series_breaks_for_missing_periods_and_specification_segments() -> None:
    rows = [
        _row("2025Q1", "10.5", footnote="12"),
        _row("2025Q2", None, value_state="blank/missing"),
        _row("2025Q3", "15.5"),
        _row("2025Q4", "16.0", segment="CMS spec|3.0"),
    ]

    chart = prepare_chart_data(rows, source_family="mds", observation_grain="mds_quarter")

    assert chart["categories"] == ["2025Q1", "2025Q2", "2025Q3", "2025Q4"]
    assert len(chart["series"]) == 2
    first_segment = chart["datasets"][0]["source"]
    second_segment = chart["datasets"][1]["source"]
    assert [row["Score"] for row in first_segment] == [10.5, None, 15.5, None]
    assert [row["Score"] for row in second_segment] == [None, None, None, 16.0]
    assert first_segment[0]["Footnote"] == "12"
    assert chart["series_rows"][0][0]["canonical_footnote"] == "12"
    assert chart["series_rows"][0][1] is None
    assert chart["plotted_count"] == 3
    assert chart["excluded_count"] == 1


def test_excludes_invalid_or_unresolved_values_but_keeps_them_out_of_plotted_rows() -> None:
    rows = [
        _row("2025Q1", "10.5"),
        _row("2025Q2", None, value_state="blank/missing"),
        _row("2025Q3", "12.5", status="cross_publication_conflict"),
        _row("2025Q4", "NaN"),
        _row("2026Q1", "Infinity"),
    ]

    chart = prepare_chart_data(rows, source_family="mds", observation_grain="mds_quarter")

    assert chart["plotted_count"] == 1
    assert chart["excluded_count"] == 4
    assert [row["Score"] for row in chart["datasets"][0]["source"]] == [
        10.5, None, None, None, None
    ]


def test_claims_and_annual_observations_use_unconnected_points() -> None:
    claims = [
        _row(
            "20250101-20251231",
            "3.4",
            family="claims",
            grain="claims_reporting_period",
        ),
        _row(
            "20250401-20260331",
            "3.8",
            family="claims",
            grain="claims_reporting_period",
        ),
    ]

    chart = prepare_chart_data(
        claims,
        source_family="claims",
        observation_grain="claims_reporting_period",
    )

    assert chart["series"][0]["type"] == "scatter"
    assert [
        (row["Reporting period"], row["Score"])
        for row in chart["datasets"][0]["source"]
    ] == [
        ("20250101-20251231", 3.4),
        ("20250401-20260331", 3.8),
    ]
    assert chart["series"][0]["selectedMode"] == "single"
    assert len(chart["series_rows"][0]) == 2


def test_footnoted_present_annual_value_remains_plottable() -> None:
    row = _row(
        "2024Q1-2024Q4",
        "88",
        footnote="28",
        grain="mds_annual_period",
    )

    chart = prepare_chart_data(
        [row],
        source_family="mds",
        observation_grain="mds_annual_period",
    )

    assert chart["plotted_count"] == 1
    assert chart["series_rows"][0][0]["canonical_footnote"] == "28"


def test_rejects_invalid_family_and_grain_combinations() -> None:
    with pytest.raises(ValueError, match="Unsupported source family/grain"):
        prepare_chart_data(
            [_row("2025Q1", "10")],
            source_family="claims",
            observation_grain="mds_quarter",
        )
