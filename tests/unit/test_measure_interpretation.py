from __future__ import annotations

from decimal import Decimal

import pytest

from snf_quality_intelligence.measure_interpretation import (
    build_descriptive_interpretation,
)


def _policy(
    *,
    family: str = "mds",
    code: str = "401",
    resident_type: str = "Long Stay",
    direction: str = "higher_is_worse",
    direction_status: str = "approved",
    disposition: str = "descriptive_only",
) -> dict:
    return {
        "source_family": family,
        "measure_code": code,
        "resident_type": resident_type,
        "direction": direction,
        "direction_status": direction_status,
        "direction_basis": "An increase in this source score is adverse.",
        "reason_codes": ["scheduled_risk_adjustment_update_2027"] if code == "406" else [],
        "forecast_disposition": disposition,
        "meaningful_change_threshold": {
            "status": "owner_review_required",
            "value": None,
            "unit": "percentage_points",
        },
    }


def _row(
    period: str,
    score: str | None,
    *,
    grain: str = "mds_quarter",
    start: str | None = None,
    end: str | None = None,
    segment: str = "spec-v18",
    boundary_status: str = "after",
    footnote: str = "",
    resolution: str = "resolved",
    value_state: str = "present",
    family: str = "mds",
    code: str = "401",
    resident_type: str = "Long Stay",
) -> dict:
    if grain == "mds_quarter":
        year, quarter = period.split("Q")
        month = (int(quarter) - 1) * 3 + 1
        from calendar import monthrange

        first = f"{year}-{month:02d}-01"
        last_month = month + 2
        last = f"{year}-{last_month:02d}-{monthrange(int(year), last_month)[1]:02d}"
    else:
        first = start or "2024-01-01"
        last = end or "2024-12-31"
    return {
        "source_family": family,
        "measure_code": code,
        "resident_type": resident_type,
        "observation_grain": grain,
        "observation_period_label": period,
        "period_start": start or first,
        "period_end": end or last,
        "specification_segment": segment,
        "specification_boundary_status": boundary_status,
        "resolution_status": resolution,
        "value_state": value_state,
        "canonical_score": score,
        "canonical_footnote": footnote,
    }


def _build(
    rows: list[dict],
    policy: dict | None = None,
    *,
    grain: str = "mds_quarter",
) -> dict:
    return build_descriptive_interpretation(
        rows,
        policy or _policy(),
        observation_grain=grain,
    )


def test_higher_is_worse_reports_adverse_direction_with_exact_change() -> None:
    result = _build([_row("2025Q1", "10.25"), _row("2025Q2", "11.00")])

    assert result["status"] == "comparison_available"
    assert result["source_change"] == Decimal("0.75")
    assert result["change_unit"] == "percentage_points"
    assert result["message"] == "Source score moved in the owner-approved adverse direction."
    assert result["previous_period"] == "2025Q1"
    assert result["current_period"] == "2025Q2"


def test_lower_is_worse_reports_adverse_direction() -> None:
    result = _build(
        [_row("2025Q1", "95.0"), _row("2025Q2", "93.5")],
        _policy(direction="lower_is_worse"),
    )

    assert result["source_change"] == Decimal("-1.5")
    assert result["message"] == "Source score moved in the owner-approved adverse direction."


def test_opposite_direction_is_described_without_clinical_claim() -> None:
    result = _build([_row("2025Q1", "10.0"), _row("2025Q2", "9.5")])

    assert result["message"] == (
        "Source score moved opposite the owner-approved adverse direction."
    )


def test_equal_values_are_described_as_no_numeric_change() -> None:
    result = _build([_row("2025Q1", "10.000"), _row("2025Q2", "10.000")])

    assert result["source_change"] == Decimal("0.000")
    assert result["message"] == "No numeric change."


def test_raw_change_preserves_decimal_precision() -> None:
    result = _build([_row("2025Q1", "1.2300"), _row("2025Q2", "1.2345")])

    assert result["source_change"] == Decimal("0.0045")


def test_limitation_states_thresholds_are_unresolved_and_change_is_descriptive_only() -> None:
    result = _build([_row("2025Q1", "10"), _row("2025Q2", "11")])

    assert "meaningful-change thresholds remain unresolved" in result["limitation"].lower()
    assert "descriptive only" in result["limitation"].lower()


def test_policy_must_match_source_family_measure_and_resident_type() -> None:
    result = _build(
        [_row("2025Q1", "10"), _row("2025Q2", "11")],
        _policy(resident_type="Short Stay"),
    )

    assert result["status"] == "comparison_withheld"
    assert result["source_change"] is None
    assert "policy" in result["message"].lower()


@pytest.mark.parametrize(
    ("direction", "direction_status"),
    [("higher_is_worse", "owner_review_required"), ("unknown", "approved")],
)
def test_unapproved_or_invalid_direction_withholds_directional_interpretation(
    direction: str,
    direction_status: str,
) -> None:
    result = _build(
        [_row("2025Q1", "10"), _row("2025Q2", "11")],
        _policy(direction=direction, direction_status=direction_status),
    )

    assert result["status"] == "comparison_withheld"
    assert result["source_change"] is None


def test_suppressed_measure_withholds_interpretation() -> None:
    result = _build(
        [_row("2025Q1", "10"), _row("2025Q2", "11")],
        _policy(disposition="suppressed"),
    )

    assert result["status"] == "suppressed"
    assert result["source_change"] is None


@pytest.mark.parametrize("score", ["NaN", "Infinity", "-Infinity", "not-a-number", None, True])
def test_invalid_latest_score_withholds_comparison(score: object) -> None:
    result = _build([_row("2025Q1", "10"), _row("2025Q2", score)])

    assert result["status"] == "comparison_withheld"
    assert result["source_change"] is None


def test_quarter_comparison_requires_the_immediately_preceding_quarter() -> None:
    result = _build([_row("2025Q1", "10"), _row("2025Q3", "12")])

    assert result["status"] == "comparison_withheld"
    assert "2025Q2" in result["message"]
    assert result["source_change"] is None


def test_invalid_latest_period_does_not_fall_back_to_an_older_valid_pair() -> None:
    result = _build(
        [
            _row("2025Q1", "10"),
            _row("2025Q2", "11"),
            _row("2025Q3", None, value_state="blank/missing"),
        ]
    )

    assert result["status"] == "comparison_withheld"
    assert result["current_period"] == "2025Q3"
    assert result["source_change"] is None


def test_withheld_comparison_preserves_latest_observation_state() -> None:
    result = _build([_row("2025Q1", "10"), _row("2025Q3", "12")])

    assert result["status"] == "comparison_withheld"
    assert result["latest_observation_state"] == {
        "reporting_period": "2025Q3",
        "resolution_status": "resolved",
        "value_state": "present",
        "has_finite_numeric_source_score": True,
        "source_footnote": None,
    }


def test_duplicate_latest_period_is_not_resolved_by_arbitrary_selection() -> None:
    result = _build(
        [
            _row("2025Q1", "10"),
            _row("2025Q2", "11"),
            _row("2025Q2", "12"),
        ]
    )

    assert result["status"] == "comparison_withheld"
    assert "duplicate" in result["message"].lower()
    assert result["source_change"] is None


def test_specification_segment_boundary_withholds_comparison() -> None:
    result = _build(
        [
            _row("2025Q1", "10", segment="spec-v16"),
            _row("2025Q2", "11", segment="spec-v18"),
        ]
    )

    assert result["status"] == "comparison_withheld"
    assert "specification" in result["message"].lower()
    assert result["source_change"] is None


def test_footnoted_latest_value_withholds_comparison() -> None:
    result = _build(
        [_row("2025Q1", "10"), _row("2025Q2", "11", footnote="12")]
    )

    assert result["status"] == "comparison_withheld"
    assert "footnote" in result["message"].lower()
    assert result["source_change"] is None


def test_cross_boundary_latest_value_withholds_comparison() -> None:
    result = _build(
        [
            _row("2025Q1", "10"),
            _row("2025Q2", "11", boundary_status="crosses_boundary"),
        ]
    )

    assert result["status"] == "comparison_withheld"
    assert "boundary" in result["message"].lower()
    assert result["source_change"] is None


def test_quarterly_pair_cannot_cross_risk_adjustment_recalibration() -> None:
    result = _build(
        [
            _row("2026Q4", "10", code="406"),
            _row("2027Q1", "11", code="406"),
        ],
        _policy(code="406"),
    )

    assert result["status"] == "comparison_withheld"
    assert "risk-adjustment" in result["message"].lower()
    assert result["source_change"] is None


def test_invalid_quarter_dates_withhold_instead_of_raising() -> None:
    result = _build(
        [
            _row("2026Q3", "10", code="406"),
            _row("2026Q4", "11", code="406", start="not-a-date"),
        ],
        _policy(code="406"),
    )

    assert result["status"] == "comparison_withheld"
    assert "date" in result["message"].lower()
    assert result["source_change"] is None


@pytest.mark.parametrize("segment", [None, "", "   "])
def test_quarter_comparison_withholds_when_specification_segment_is_missing(
    segment: str | None,
) -> None:
    result = _build(
        [
            _row("2025Q1", "10", segment=segment),
            _row("2025Q2", "11", segment=segment),
        ]
    )

    assert result["status"] == "comparison_withheld"
    assert "specification segment" in result["message"].lower()
    assert result["source_change"] is None


def test_annual_comparison_withholds_when_specification_segment_is_missing() -> None:
    result = _build(
        [
            _annual("FY2024", "2024-01-01", "2024-12-31", "10", segment=None),
            _annual("FY2025", "2025-01-01", "2025-12-31", "11", segment=None),
        ],
        grain="mds_annual_period",
    )

    assert result["status"] == "comparison_withheld"
    assert "specification segment" in result["message"].lower()
    assert result["source_change"] is None


def test_quarter_date_validation_is_required_without_risk_adjustment_updates() -> None:
    result = _build(
        [
            _row("2025Q1", "10", code="401"),
            _row("2025Q2", "11", code="401", start="not-a-date"),
        ],
        _policy(code="401"),
    )

    assert result["status"] == "comparison_withheld"
    assert "date" in result["message"].lower()
    assert result["source_change"] is None


def test_quarter_that_straddles_risk_adjustment_date_is_not_comparable() -> None:
    from snf_quality_intelligence.measure_coverage_audit import risk_adjustment_segment

    row = _row(
        "2026Q1",
        "10",
        start="2026-01-01",
        end="2026-03-31",
    )

    assert risk_adjustment_segment(row, ["2026-02-15"]) is None


def _annual(
    period: str,
    start: str,
    end: str,
    score: str,
    *,
    segment: str = "annual-v1",
) -> dict:
    return _row(
        period,
        score,
        grain="mds_annual_period",
        start=start,
        end=end,
        segment=segment,
    )


def test_consecutive_non_overlapping_annual_periods_can_be_compared() -> None:
    result = _build(
        [
            _annual("FY2024", "2024-01-01", "2024-12-31", "10"),
            _annual("FY2025", "2025-01-01", "2025-12-31", "11"),
        ],
        grain="mds_annual_period",
    )

    assert result["status"] == "comparison_available"
    assert result["source_change"] == Decimal("1")


def test_annual_period_gap_withholds_comparison() -> None:
    result = _build(
        [
            _annual("FY2023", "2023-01-01", "2023-12-31", "10"),
            _annual("FY2025", "2025-01-01", "2025-12-31", "11"),
        ],
        grain="mds_annual_period",
    )

    assert result["status"] == "comparison_withheld"
    assert "consecutive" in result["message"].lower()


def test_annual_overlapping_periods_withhold_comparison() -> None:
    result = _build(
        [
            _annual("FY2024", "2024-01-01", "2024-12-31", "10"),
            _annual("FY2025", "2024-07-01", "2025-06-30", "11"),
        ],
        grain="mds_annual_period",
    )

    assert result["status"] == "comparison_withheld"
    assert "overlap" in result["message"].lower()


def test_four_quarter_windows_are_context_only() -> None:
    result = _build(
        [
            _row("2024Q1-2024Q4", "10", grain="mds_four_quarter_window"),
            _row("2025Q1-2025Q4", "11", grain="mds_four_quarter_window"),
        ],
        grain="mds_four_quarter_window",
    )

    assert result["status"] == "context_only"
    assert result["source_change"] is None


def test_claims_reporting_periods_are_context_only() -> None:
    result = _build(
        [
            _row(
                "20250101-20251231", "10",
                grain="claims_reporting_period", family="claims",
            ),
            _row(
                "20250401-20260331", "11",
                grain="claims_reporting_period", family="claims",
            ),
        ],
        _policy(family="claims", direction="higher_is_worse"),
        grain="claims_reporting_period",
    )

    assert result["status"] == "context_only"
    assert result["source_change"] is None
