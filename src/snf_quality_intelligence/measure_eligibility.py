from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POLICY_PATH = ROOT / "config" / "measure_deterioration_policy.json"
CROSSWALK_PATH = ROOT / "config" / "benchmark_crosswalk.json"
DIRECTIONS = {"higher_is_worse", "lower_is_worse"}
DISPOSITIONS = {"descriptive_only", "suppressed"}


def _read_json(path: str | Path, label: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {label}: {exc}") from exc


def _decimal(value: Any) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("Measure scores must be finite decimal values")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Measure scores must be finite decimal values") from exc
    if not number.is_finite():
        raise ValueError("Measure scores must be finite decimal values")
    return number


def orient_deterioration_change(
    previous: Any,
    current: Any,
    direction: str,
) -> Decimal:
    """Return a positive value when the measure moves in its adverse direction."""
    before = _decimal(previous)
    after = _decimal(current)
    if direction == "higher_is_worse":
        return after - before
    if direction == "lower_is_worse":
        return before - after
    raise ValueError("Measure deterioration direction is unresolved or invalid")


def _validate_threshold(threshold: Any, expected_unit: str, code: str) -> None:
    if not isinstance(threshold, dict) or threshold.get("unit") != expected_unit:
        raise ValueError(f"Measure {code} has an invalid threshold unit")
    status = threshold.get("status")
    value = threshold.get("value")
    if status == "owner_review_required":
        if value is not None:
            raise ValueError(f"Measure {code} cannot set an unapproved threshold value")
    elif status == "approved":
        if value is None or _decimal(value) <= 0:
            raise ValueError(f"Measure {code} requires a positive approved threshold")
        if not all(
            isinstance(threshold.get(field), str) and threshold[field].strip()
            for field in ("method", "rationale")
        ):
            raise ValueError(
                f"Measure {code} threshold approval requires method and rationale"
            )
    else:
        raise ValueError(f"Measure {code} has an invalid threshold status")


def _validate_history(history: Any, code: str) -> None:
    if not isinstance(history, dict):
        raise ValueError(f"Measure {code} has no history requirement")
    if history.get("unit") != "distinct_comparable_reporting_periods":
        raise ValueError(f"Measure {code} has an invalid history requirement unit")
    status = history.get("status")
    minimum = history.get("minimum_independent_periods")
    if status == "owner_review_required":
        if minimum is not None:
            raise ValueError(f"Measure {code} cannot set an unapproved history minimum")
    elif status == "approved":
        if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 2:
            raise ValueError(f"Measure {code} requires at least two independent periods")
        if not isinstance(history.get("rationale"), str) or not history["rationale"].strip():
            raise ValueError(f"Measure {code} history approval requires rationale")
    else:
        raise ValueError(f"Measure {code} has an invalid history requirement status")


def load_measure_deterioration_policy(
    path: str | Path = DEFAULT_POLICY_PATH,
) -> dict[str, Any]:
    """Load and validate the measure policy against the current source crosswalk."""
    document = _read_json(path, "measure deterioration policy")
    crosswalk = _read_json(CROSSWALK_PATH, "benchmark crosswalk")
    if (
        not isinstance(document, dict)
        or document.get("schema_version") != "1.0"
        or document.get("target_ccn") != "525554"
        or not isinstance(document.get("measures"), list)
    ):
        raise ValueError("Unsupported measure deterioration policy or target CCN")
    if not isinstance(crosswalk, dict) or not isinstance(crosswalk.get("entries"), list):
        raise ValueError("Benchmark crosswalk is invalid")

    expected = {}
    for item in crosswalk["entries"]:
        key = (item["source_family"], item["measure_code"])
        if key in expected:
            raise ValueError(f"Benchmark crosswalk contains duplicate measure key: {key}")
        expected[key] = item
    measures = document["measures"]
    actual = {}
    for policy in measures:
        if not isinstance(policy, dict):
            raise ValueError("Each measure policy must be an object")
        key = (policy.get("source_family"), policy.get("measure_code"))
        if key in actual:
            raise ValueError(f"Duplicate measure policy: {key}")
        actual[key] = policy
    if set(actual) != set(expected):
        raise ValueError("Measure policies must match the complete benchmark crosswalk")

    for key, policy in actual.items():
        source = expected[key]
        code = key[1]
        if (
            policy.get("resident_type") != source["resident_type"]
            or policy.get("measure_label") != source["p1_column"]
            or policy.get("value_unit") != source["unit"]
            or policy.get("specification_reference") != source["specification_reference"]
            or policy.get("specification_version") != source["specification_version"]
        ):
            raise ValueError(f"Measure policy {code} does not match the source crosswalk")
        if policy.get("direction") not in DIRECTIONS:
            raise ValueError(f"Measure {code} has an unresolved or invalid direction")
        if (
            not isinstance(policy.get("direction_basis"), str)
            or not policy["direction_basis"].strip()
        ):
            raise ValueError(f"Measure {code} requires a direction rationale")
        if policy.get("direction_status") not in {
            "proposed_from_measure_definition",
            "approved",
        }:
            raise ValueError(f"Measure {code} has an invalid direction status")
        if policy.get("forecast_disposition") not in DISPOSITIONS:
            raise ValueError(f"Measure {code} has an invalid forecast disposition")
        reasons = policy.get("reason_codes")
        if not isinstance(reasons, list) or not all(
            isinstance(reason, str) and reason for reason in reasons
        ):
            raise ValueError(f"Measure {code} has invalid reason codes")
        if policy["forecast_disposition"] == "suppressed" and not reasons:
            raise ValueError(f"Suppressed measure {code} requires reason codes")
        _validate_threshold(
            policy.get("meaningful_change_threshold"),
            source["difference_unit"],
            code,
        )
        _validate_history(policy.get("history_requirement"), code)
        validation = policy.get("chronological_validation")
        if not isinstance(validation, dict) or validation.get("status") not in {
            "not_started",
            "passed",
        }:
            raise ValueError(f"Measure {code} has an invalid chronological validation state")

        required_reasons = set()
        if policy.get("direction_status") != "approved":
            required_reasons.add("direction_owner_review_required")
        if policy["meaningful_change_threshold"]["status"] != "approved":
            required_reasons.add("meaningful_change_threshold_unresolved")
        if policy["history_requirement"]["status"] != "approved":
            required_reasons.add("minimum_history_requirement_unresolved")
        if validation["status"] != "passed":
            required_reasons.add("chronological_validation_incomplete")
        if policy["forecast_disposition"] == "descriptive_only" and not required_reasons.issubset(
            set(reasons)
        ):
            raise ValueError(
                f"Descriptive-only measure {code} is missing required forecast gate reasons"
            )

    return document


def evaluate_measure_eligibility(
    policy: dict[str, Any],
    *,
    independent_period_count: int | None = None,
    series_comparable: bool | None = None,
) -> dict[str, Any]:
    """Fail closed when direction, threshold, history, comparability, or validation is open."""
    raw_reasons = policy.get("reason_codes", [])
    reasons = (
        [reason for reason in raw_reasons if isinstance(reason, str)]
        if isinstance(raw_reasons, list)
        else ["policy_reason_codes_invalid"]
    )
    disposition = policy.get("forecast_disposition")
    if disposition == "suppressed":
        return {"status": "suppressed", "reason_codes": list(dict.fromkeys(reasons))}
    if disposition != "descriptive_only":
        reasons.append("policy_disposition_invalid")

    if (
        policy.get("direction_status") != "approved"
        or policy.get("direction") not in DIRECTIONS
    ):
        reasons.append("direction_owner_review_required")

    threshold = policy.get("meaningful_change_threshold", {})
    threshold_value = threshold.get("value")
    if threshold.get("status") != "approved" or threshold_value is None:
        reasons.append("meaningful_change_threshold_unresolved")
    else:
        try:
            if _decimal(threshold_value) <= 0:
                reasons.append("meaningful_change_threshold_invalid")
        except ValueError:
            reasons.append("meaningful_change_threshold_invalid")
        if not all(
            isinstance(threshold.get(field), str) and threshold[field].strip()
            for field in ("method", "rationale")
        ):
            reasons.append("meaningful_change_threshold_method_unresolved")

    history = policy.get("history_requirement", {})
    minimum = history.get("minimum_independent_periods")
    if history.get("status") != "approved" or minimum is None:
        reasons.append("minimum_history_requirement_unresolved")
    elif (
        isinstance(minimum, bool)
        or not isinstance(minimum, int)
        or minimum < 2
    ):
        reasons.append("minimum_history_requirement_invalid")
    else:
        if (
            history.get("unit") != "distinct_comparable_reporting_periods"
            or not isinstance(history.get("rationale"), str)
            or not history["rationale"].strip()
        ):
            reasons.append("history_requirement_rationale_unresolved")
        if independent_period_count is None:
            reasons.append("independent_period_count_unavailable")
        elif (
            isinstance(independent_period_count, bool)
            or not isinstance(independent_period_count, int)
            or independent_period_count < minimum
        ):
            reasons.append("insufficient_independent_periods")

    if series_comparable is not True:
        reasons.append("series_comparability_not_established")

    validation = policy.get("chronological_validation", {})
    if validation.get("status") != "passed":
        reasons.append("chronological_validation_incomplete")

    reasons = list(dict.fromkeys(reasons))
    return {
        "status": "eligible" if not reasons else "descriptive_only",
        "reason_codes": reasons,
    }
