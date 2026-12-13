from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from snf_quality_intelligence.measure_eligibility import (
    evaluate_measure_eligibility,
    load_measure_deterioration_policy,
    orient_deterioration_change,
)

ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = ROOT / "config" / "measure_deterioration_policy.json"
CROSSWALK_PATH = ROOT / "config" / "benchmark_crosswalk.json"


def _policies() -> dict[tuple[str, str], dict]:
    document = load_measure_deterioration_policy(POLICY_PATH)
    return {
        (item["source_family"], item["measure_code"]): item
        for item in document["measures"]
    }


def test_policy_covers_exactly_the_existing_measure_crosswalk() -> None:
    expected = {
        (item["source_family"], item["measure_code"])
        for item in json.loads(CROSSWALK_PATH.read_text())["entries"]
    }

    actual = {
        (item["source_family"], item["measure_code"])
        for item in load_measure_deterioration_policy(POLICY_PATH)["measures"]
    }

    assert len(actual) == 21
    assert actual == expected


def test_protective_vaccine_measures_use_lower_is_worse_direction() -> None:
    policies = _policies()

    for code in ("415", "430", "454", "472"):
        assert policies[("mds", code)]["direction"] == "lower_is_worse"


def test_adverse_outcome_measures_use_higher_is_worse_direction() -> None:
    policies = _policies()

    for family, code in (
        ("mds", "401"),
        ("mds", "404"),
        ("mds", "406"),
        ("mds", "407"),
        ("mds", "408"),
        ("mds", "409"),
        ("mds", "410"),
        ("mds", "434"),
        ("mds", "451"),
        ("mds", "452"),
        ("mds", "479"),
        ("mds", "480"),
        ("mds", "481"),
        ("claims", "521"),
        ("claims", "522"),
        ("claims", "551"),
        ("claims", "552"),
    ):
        assert policies[(family, code)]["direction"] == "higher_is_worse"


def test_pdc_406_records_scheduled_v19_risk_adjustment_boundary() -> None:
    policy = _policies()[("mds", "406")]
    required = {
        "specification_and_risk_adjustment_segment_required",
        "scheduled_risk_adjustment_update_2027",
    }

    assert policy["specification_version"] == "V16/V18"
    assert required.issubset(set(policy["reason_codes"]))
    assert required.issubset(set(policy["series_notes"]))
    assert policy["forecast_disposition"] == "descriptive_only"


def test_all_numeric_thresholds_and_minimum_history_require_owner_review() -> None:
    for policy in load_measure_deterioration_policy(POLICY_PATH)["measures"]:
        assert policy["meaningful_change_threshold"]["value"] is None
        assert policy["meaningful_change_threshold"]["status"] == "owner_review_required"
        assert policy["history_requirement"]["minimum_independent_periods"] is None
        assert policy["history_requirement"]["status"] == "owner_review_required"


def test_no_measure_is_forecast_eligible_while_remaining_gates_are_unresolved() -> None:
    for policy in load_measure_deterioration_policy(POLICY_PATH)["measures"]:
        result = evaluate_measure_eligibility(policy)
        assert result["status"] != "eligible"


@pytest.mark.parametrize(
    ("direction", "previous", "current", "expected"),
    [
        ("higher_is_worse", "4.25", "5.00", Decimal("0.75")),
        ("lower_is_worse", "96.0", "94.5", Decimal("1.5")),
    ],
)
def test_oriented_change_is_positive_when_outcome_deteriorates(
    direction: str,
    previous: str,
    current: str,
    expected: Decimal,
) -> None:
    assert orient_deterioration_change(previous, current, direction) == expected


def test_oriented_change_rejects_unresolved_direction() -> None:
    with pytest.raises(ValueError, match="direction"):
        orient_deterioration_change("1", "2", "unresolved")


@pytest.mark.parametrize("value", ["NaN", "Infinity", "not-a-number"])
def test_oriented_change_rejects_non_finite_or_invalid_values(value: str) -> None:
    with pytest.raises(ValueError):
        orient_deterioration_change("1", value, "higher_is_worse")


def test_oriented_change_rejects_boolean_values() -> None:
    with pytest.raises(ValueError):
        orient_deterioration_change(True, 2, "higher_is_worse")


def test_suppressed_lifecycle_policy_stays_suppressed_even_when_other_gates_pass() -> None:
    policy = _policies()[("mds", "409")]
    policy["meaningful_change_threshold"] = {
        "status": "approved",
        "value": "1.0",
        "unit": "percentage_points",
    }
    policy["history_requirement"] = {
        "status": "approved",
        "minimum_independent_periods": 8,
    }
    policy["chronological_validation"] = {"status": "passed"}

    result = evaluate_measure_eligibility(
        policy,
        independent_period_count=10,
        series_comparable=True,
    )

    assert result["status"] == "suppressed"
    assert "measure_retirement_scheduled_2027_01_01" in result["reason_codes"]


def test_approved_policy_requires_all_runtime_evidence_to_be_eligible() -> None:
    policy = {
        "forecast_disposition": "descriptive_only",
        "reason_codes": [],
        "direction": "higher_is_worse",
        "direction_status": "approved",
        "meaningful_change_threshold": {
            "status": "approved",
            "value": "1.0",
            "unit": "percentage_points",
            "method": "owner-approved method",
            "rationale": "approved evidence",
        },
        "history_requirement": {
            "status": "approved",
            "minimum_independent_periods": 4,
            "unit": "distinct_comparable_reporting_periods",
            "rationale": "owner-approved independent-period design",
        },
        "chronological_validation": {"status": "passed"},
    }

    result = evaluate_measure_eligibility(
        policy,
        independent_period_count=4,
        series_comparable=True,
    )

    assert result["status"] == "eligible"
    assert result["reason_codes"] == []


def test_incomplete_history_and_validation_keep_measure_descriptive_only() -> None:
    policy = {
        "forecast_disposition": "descriptive_only",
        "reason_codes": [],
        "meaningful_change_threshold": {
            "status": "approved",
            "value": "1.0",
            "unit": "percentage_points",
        },
        "history_requirement": {
            "status": "approved",
            "minimum_independent_periods": 8,
        },
        "chronological_validation": {"status": "not_started"},
    }

    result = evaluate_measure_eligibility(
        policy,
        independent_period_count=3,
        series_comparable=True,
    )

    assert result["status"] == "descriptive_only"
    assert "insufficient_independent_periods" in result["reason_codes"]
    assert "chronological_validation_incomplete" in result["reason_codes"]


def test_claims_overlapping_periods_do_not_count_as_comparable_series() -> None:
    policy = {
        "forecast_disposition": "descriptive_only",
        "reason_codes": [],
        "meaningful_change_threshold": {
            "status": "approved",
            "value": "0.1",
            "unit": "percentage_points",
        },
        "history_requirement": {
            "status": "approved",
            "minimum_independent_periods": 8,
        },
        "chronological_validation": {"status": "passed"},
    }

    result = evaluate_measure_eligibility(
        policy,
        independent_period_count=12,
        series_comparable=False,
    )

    assert result["status"] == "descriptive_only"
    assert "series_comparability_not_established" in result["reason_codes"]



def test_missing_direction_approval_never_allows_forecast_eligibility() -> None:
    policy = {
        "forecast_disposition": "descriptive_only",
        "reason_codes": [],
        "direction": "higher_is_worse",
        "meaningful_change_threshold": {
            "status": "approved",
            "value": "1.0",
            "unit": "percentage_points",
        },
        "history_requirement": {
            "status": "approved",
            "minimum_independent_periods": 4,
        },
        "chronological_validation": {"status": "passed"},
    }

    result = evaluate_measure_eligibility(
        policy,
        independent_period_count=4,
        series_comparable=True,
    )

    assert result["status"] == "descriptive_only"
    assert "direction_owner_review_required" in result["reason_codes"]


def test_invalid_policy_disposition_never_allows_forecast_eligibility() -> None:
    policy = {
        "forecast_disposition": "unexpected",
        "reason_codes": [],
        "direction": "higher_is_worse",
        "direction_status": "approved",
        "meaningful_change_threshold": {
            "status": "approved",
            "value": "1.0",
            "unit": "percentage_points",
        },
        "history_requirement": {
            "status": "approved",
            "minimum_independent_periods": 4,
        },
        "chronological_validation": {"status": "passed"},
    }

    result = evaluate_measure_eligibility(
        policy,
        independent_period_count=4,
        series_comparable=True,
    )

    assert result["status"] == "descriptive_only"
    assert "policy_disposition_invalid" in result["reason_codes"]


def test_approved_history_minimum_must_be_at_least_two_periods(tmp_path: Path) -> None:
    document = json.loads(POLICY_PATH.read_text())
    document["measures"][0]["history_requirement"] = {
        "status": "approved",
        "minimum_independent_periods": 1,
        "unit": "distinct_comparable_reporting_periods",
        "rationale": "too few for a temporal change",
    }
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(document))

    with pytest.raises(ValueError, match="at least two independent periods"):
        load_measure_deterioration_policy(policy_path)



def test_lifecycle_dates_and_suppression_reasons_are_explicit() -> None:
    policies = _policies()
    expected = {
        "409": ("scheduled_removal_from_nhqi", "2027-01-01"),
        "410": ("scheduled_hybrid_respecification", "2027-01-01"),
        "472": ("scheduled_removal_from_nhqi", "2027-01-01"),
        "481": ("hybrid_respecification_effective", "2026-01-01"),
    }

    for code, (status, effective_date) in expected.items():
        policy = policies[("mds", code)]
        assert policy["measure_lifecycle"]["status"] == status
        assert policy["measure_lifecycle"]["effective_date"] == effective_date
        assert evaluate_measure_eligibility(policy)["status"] == "suppressed"


def test_policy_includes_current_cms_direction_and_specification_sources() -> None:
    for policy in load_measure_deterioration_policy(POLICY_PATH)["measures"]:
        assert policy["evidence"]["cms_quality_measure_interpretation"].startswith(
            "https://data.cms.gov/"
        )
        assert policy["evidence"]["cms_measure_specifications"].startswith(
            "https://www.cms.gov/"
        )



def test_approved_threshold_requires_method_and_rationale(tmp_path: Path) -> None:
    document = json.loads(POLICY_PATH.read_text())
    document["measures"][0]["meaningful_change_threshold"] = {
        "status": "approved",
        "value": "1.0",
        "unit": "percentage_points",
        "method": None,
        "rationale": None,
    }
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(document))

    with pytest.raises(ValueError, match="threshold approval requires method and rationale"):
        load_measure_deterioration_policy(policy_path)


def test_approved_history_requires_rationale(tmp_path: Path) -> None:
    document = json.loads(POLICY_PATH.read_text())
    document["measures"][0]["history_requirement"] = {
        "status": "approved",
        "minimum_independent_periods": 8,
        "unit": "distinct_comparable_reporting_periods",
        "rationale": "",
    }
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(document))

    with pytest.raises(ValueError, match="history approval requires rationale"):
        load_measure_deterioration_policy(policy_path)


def test_eligibility_requires_documented_threshold_and_history_methods() -> None:
    policy = {
        "forecast_disposition": "descriptive_only",
        "reason_codes": [],
        "direction": "higher_is_worse",
        "direction_status": "approved",
        "meaningful_change_threshold": {
            "status": "approved",
            "value": "1.0",
            "unit": "percentage_points",
        },
        "history_requirement": {
            "status": "approved",
            "minimum_independent_periods": 4,
        },
        "chronological_validation": {"status": "passed"},
    }

    result = evaluate_measure_eligibility(
        policy,
        independent_period_count=4,
        series_comparable=True,
    )

    assert result["status"] == "descriptive_only"
    assert "meaningful_change_threshold_method_unresolved" in result["reason_codes"]
    assert "history_requirement_rationale_unresolved" in result["reason_codes"]



def test_history_requirement_unit_must_count_distinct_reporting_periods(
    tmp_path: Path,
) -> None:
    document = json.loads(POLICY_PATH.read_text())
    document["measures"][0]["history_requirement"]["unit"] = "publication_vintages"
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(document))

    with pytest.raises(ValueError, match="invalid history requirement unit"):
        load_measure_deterioration_policy(policy_path)



def test_policy_specification_version_matches_source_crosswalk(tmp_path: Path) -> None:
    document = json.loads(POLICY_PATH.read_text())
    document["measures"][0]["specification_version"] = "unreviewed-version"
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(document))

    with pytest.raises(ValueError, match="does not match the source crosswalk"):
        load_measure_deterioration_policy(policy_path)



def test_every_descriptive_policy_records_all_remaining_forecast_gates() -> None:
    required = {
        "meaningful_change_threshold_unresolved",
        "minimum_history_requirement_unresolved",
        "chronological_validation_incomplete",
    }

    for policy in load_measure_deterioration_policy(POLICY_PATH)["measures"]:
        if policy["forecast_disposition"] == "descriptive_only":
            assert required.issubset(set(policy["reason_codes"]))


def test_owner_approved_direction_mapping_is_recorded_for_all_21_measures() -> None:
    document = load_measure_deterioration_policy(POLICY_PATH)
    policies = _policies()
    expected_higher = {
        ("mds", code)
        for code in (
            "401", "404", "406", "407", "408", "409", "410",
            "434", "451", "452", "479", "480", "481",
        )
    } | {
        ("claims", code) for code in ("521", "522", "551", "552")
    }
    expected_lower = {
        ("mds", code) for code in ("415", "430", "454", "472")
    }

    decision = document["owner_decision_record"]["direction_mapping"]
    assert document["policy_status"] == "owner_direction_approved_remaining_gates_open"
    assert decision["status"] == "approved"
    assert decision["approved_on"] == "2026-12-13"
    assert len(policies) == 21
    assert {
        key for key, item in policies.items() if item["direction"] == "higher_is_worse"
    } == expected_higher
    assert {
        key for key, item in policies.items() if item["direction"] == "lower_is_worse"
    } == expected_lower

    for policy in policies.values():
        assert policy["direction_status"] == "approved"
        assert "direction_owner_review_required" not in policy["reason_codes"]
        assert policy["meaningful_change_threshold"]["status"] == "owner_review_required"
        assert policy["meaningful_change_threshold"]["value"] is None
        assert policy["history_requirement"]["status"] == "owner_review_required"
        assert policy["history_requirement"]["minimum_independent_periods"] is None
        assert policy["chronological_validation"]["status"] == "not_started"
