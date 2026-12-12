"""Contract tests for the TASK-0020 measure eligibility configuration."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "measure_deterioration_eligibility.json"


@pytest.fixture(scope="module")
def config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def by_code(config: dict) -> dict[str, dict]:
    return {item["measure_code"]: item for item in config["measures"]}


def test_configuration_identity_and_complete_observed_code_set(config: dict) -> None:
    assert config["schema_version"] == "1.0"
    assert config["task_id"] == "TASK-0020"
    assert config["target_ccn"] == "525554"
    assert config["as_of_date"] == "2026-12-12"
    assert config["decision_authority"] == "repository_owner"

    codes = [item["measure_code"] for item in config["measures"]]
    assert len(codes) == 21
    assert len(codes) == len(set(codes))
    assert set(codes) == {
        "401", "404", "406", "407", "408", "409", "410", "415", "430",
        "434", "451", "452", "454", "472", "479", "480", "481",
        "521", "522", "551", "552",
    }


def test_source_families_and_direction_sets_are_measure_specific(
    config: dict, by_code: dict[str, dict]
) -> None:
    assert {code for code, row in by_code.items() if row["source_family"] == "mds"} == {
        "401", "404", "406", "407", "408", "409", "410", "415", "430",
        "434", "451", "452", "454", "472", "479", "480", "481",
    }
    assert {code for code, row in by_code.items() if row["source_family"] == "claims"} == {
        "521", "522", "551", "552",
    }
    decrease_is_deterioration = {"415", "430", "454", "472"}
    for code, row in by_code.items():
        expected = (
            "decrease_is_deterioration"
            if code in decrease_is_deterioration
            else "increase_is_deterioration"
        )
        assert row["deterioration_direction"] == expected
        assert row["direction_basis"] == "measure_construct_interpretation"
        assert row["direction_is_cms_alert_rule"] is False


def test_observation_grains_and_forecast_targets_match_source_family(
    by_code: dict[str, dict]
) -> None:
    annual_codes = {"454", "472"}
    for code, row in by_code.items():
        if row["source_family"] == "mds":
            assert row["forecast_target_field"] == "canonical_score"
            expected_grain = "mds_annual_period" if code in annual_codes else "mds_quarter"
            assert row["observation_grain"] == expected_grain
        else:
            assert row["observation_grain"] == "claims_reporting_period"
            assert row["forecast_target_field"] == "canonical_adjusted_score"
            assert "canonical_observed_score" in row["context_only_fields"]
            assert "canonical_expected_score" in row["context_only_fields"]

    assert by_code["551"]["metric_unit"] == "events_per_1000_long_stay_resident_days"
    assert by_code["552"]["metric_unit"] == "events_per_1000_long_stay_resident_days"


def test_no_numeric_threshold_or_forecast_is_authorized(
    config: dict, by_code: dict[str, dict]
) -> None:
    assert config["threshold_policy"]["numeric_thresholds_set"] == 0
    assert config["threshold_policy"]["no_automatic_deterioration_label_until_threshold_approved"]
    assert all(row["forecast_eligible"] is False for row in by_code.values())
    for row in by_code.values():
        threshold = row["threshold"]
        assert threshold["value"] is None
        assert threshold["status"] == "not_established"
        assert threshold["requires_owner_approval"] is True
        assert threshold["requires_measure_specific_evidence"] is True


def test_screening_floors_require_chronological_holdouts(config: dict) -> None:
    rules = config["minimum_history_rules"]
    assert rules["mds_quarterly"]["minimum_distinct_periods"] == 12
    assert rules["mds_quarterly"]["minimum_training_periods"] == 8
    assert rules["mds_quarterly"]["minimum_chronological_holdout_periods"] == 4
    assert rules["mds_quarterly"]["requires_consecutive_calendar_quarters"] is True
    assert "mds_four_quarter_window records" in rules["mds_quarterly"]["exclude"]

    assert rules["annual_mds"]["minimum_distinct_periods"] == 8
    assert rules["annual_mds"]["minimum_training_periods"] == 5
    assert rules["annual_mds"]["minimum_chronological_holdout_periods"] == 3
    assert rules["annual_mds"]["requires_same_annual_or_seasonal_definition"] is True

    assert rules["claims_nonoverlapping"]["minimum_distinct_periods"] == 5
    assert rules["claims_nonoverlapping"]["minimum_training_periods"] == 3
    assert rules["claims_nonoverlapping"]["minimum_chronological_holdout_periods"] == 2
    assert rules["claims_nonoverlapping"]["requires_non_overlapping_reporting_windows"] is True


def test_specification_breaks_and_retirements_are_not_stitched(
    by_code: dict[str, dict]
) -> None:
    assert by_code["410"]["series_breaks"][0]["effective_date"] == "2027-01-01"
    assert by_code["410"]["series_breaks"][0]["policy"] == "never_stitch_or_backcast"
    assert by_code["481"]["series_breaks"][0]["effective_date"] == "2026-01-01"
    assert by_code["481"]["series_breaks"][0]["policy"] == "never_stitch_or_backcast"

    for code in ("409", "472"):
        event = by_code[code]["lifecycle_events"][0]
        assert event["event"] == "removed_from_nhqi"
        assert event["effective_date"] == "2027-01-01"

    for code in ("401", "451", "479", "480"):
        assert by_code[code]["specification_boundaries"]
    for code in ("522", "552"):
        assert by_code[code]["claims_specification"]["section_gg_change_applies"] is True
    for code in ("521", "551"):
        assert by_code[code]["claims_specification"]["section_gg_change_applies"] is False
    for code in ("521", "522", "551", "552"):
        assert by_code[code]["claims_specification"]["effective_boundary_date"] is None


def test_owner_authorization_does_not_expand_into_modeling(config: dict) -> None:
    authorization = config["owner_authorization"]
    assert authorization["status"] == "approved"
    assert authorization["approved_scope"].endswith("only.")
    assert "TASK-0021 baseline forecasts" in authorization["exclusions"]
    assert config["status"] == "draft_owner_review"
    evidence = config["bounded_evidence_disposition"]
    assert evidence["forecast_ready_measure_count_from_this_evidence"] == 0
