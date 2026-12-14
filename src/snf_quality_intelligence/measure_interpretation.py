from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from .measure_coverage_audit import RISK_ADJUSTMENT_UPDATES, risk_adjustment_segment
from .measure_eligibility import orient_deterioration_change

SUPPORTED_GRAINS = {
    ("mds", "mds_quarter"),
    ("mds", "mds_annual_period"),
    ("mds", "mds_four_quarter_window"),
    ("claims", "claims_reporting_period"),
}
LIMITATION = (
    "Meaningful-change thresholds remain unresolved; this observed difference is descriptive "
    "only. It is not a meaningful-deterioration finding or alert, clinical conclusion, causal "
    "explanation, quality rating, or forecast."
)
QUARTER_LABEL = re.compile(r"(\d{4})Q([1-4])\Z")


def _withheld(
    message: str,
    *,
    current: dict[str, Any] | None = None,
    latest_observation_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "status": "comparison_withheld",
        "message": message,
        "limitation": LIMITATION,
        "previous_period": None,
        "current_period": current.get("observation_period_label") if current else None,
        "previous_score": None,
        "current_score": None,
        "source_change": None,
        "change_unit": None,
        "direction_basis": None,
        "latest_observation_state": (
            _observation_state(current) if current else latest_observation_state
        ),
    }


def _score(row: dict[str, Any]) -> Decimal | None:
    value = row.get("canonical_score")
    if value is None or isinstance(value, bool):
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return result if result.is_finite() else None


def _row_problem(row: dict[str, Any], label: str) -> str | None:
    if row.get("resolution_status") != "resolved":
        return f"The {label} observation is unresolved or conflicting."
    if row.get("value_state") != "present":
        return f"The {label} observation is blank, missing, or unavailable."
    if row.get("specification_boundary_status") == "crosses_boundary":
        return f"The {label} observation crosses a CMS specification boundary."
    footnote = row.get("canonical_footnote")
    if footnote is not None and str(footnote).strip():
        return f"The {label} observation has source footnote {footnote}; comparison is withheld."
    if _score(row) is None:
        return f"The {label} observation does not contain a finite numeric source score."
    return None


def _quarter_ordinal(label: Any) -> int:
    match = QUARTER_LABEL.fullmatch(str(label))
    if match is None:
        raise ValueError(f"Invalid MDS quarter label: {label!r}")
    year, quarter = (int(value) for value in match.groups())
    return year * 4 + quarter - 1


def _iso_date(row: dict[str, Any], field: str) -> date:
    try:
        return date.fromisoformat(str(row[field])[:10])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {field} for reporting period") from exc


def _observation_state(row: dict[str, Any]) -> dict[str, Any]:
    footnote = row.get("canonical_footnote")
    return {
        "reporting_period": row.get("observation_period_label"),
        "resolution_status": row.get("resolution_status") or "not recorded",
        "value_state": row.get("value_state") or "not recorded",
        "has_finite_numeric_source_score": _score(row) is not None,
        "source_footnote": footnote if footnote is not None and str(footnote).strip() else None,
    }


def _latest_observation_state(
    rows: list[dict[str, Any]],
    observation_grain: str,
) -> dict[str, Any] | None:
    if not rows:
        return None
    try:
        if observation_grain == "mds_quarter":
            keyed_rows = [
                (_quarter_ordinal(row.get("observation_period_label")), row)
                for row in rows
            ]
        else:
            keyed_rows = [(_iso_date(row, "period_end"), row) for row in rows]
    except ValueError:
        return {
            "reporting_period": "Not determinable from invalid period metadata",
            "resolution_status": "latest period undetermined",
            "value_state": "not determined",
            "has_finite_numeric_source_score": False,
            "source_footnote": None,
        }

    latest_key = max(key for key, _ in keyed_rows)
    latest_rows = [row for key, row in keyed_rows if key == latest_key]
    if len(latest_rows) > 1:
        labels = sorted(
            {str(row.get("observation_period_label") or "Not labeled") for row in latest_rows}
        )
        return {
            "reporting_period": "; ".join(labels),
            "resolution_status": "duplicate or ambiguous",
            "value_state": "ambiguous",
            "has_finite_numeric_source_score": False,
            "source_footnote": None,
        }
    return _observation_state(latest_rows[0])


def _specification_segment_problem(
    previous: dict[str, Any],
    current: dict[str, Any],
) -> str | None:
    previous_segment = previous.get("specification_segment")
    current_segment = current.get("specification_segment")
    if not all(
        isinstance(segment, str) and segment.strip()
        for segment in (previous_segment, current_segment)
    ):
        return "Cannot compare because the CMS specification segment is missing or invalid."
    if previous_segment != current_segment:
        return "Cannot compare across a CMS specification boundary."
    return None


def _comparison(
    previous: dict[str, Any],
    current: dict[str, Any],
    policy: dict[str, Any],
    *,
    change_unit: str,
) -> dict[str, Any]:
    previous_score = _score(previous)
    current_score = _score(current)
    if previous_score is None or current_score is None:
        return _withheld(
            "A comparable pair must contain two finite numeric source scores.",
            current=current,
        )

    source_change = current_score - previous_score
    oriented_change = orient_deterioration_change(
        previous_score,
        current_score,
        policy["direction"],
    )
    if oriented_change > 0:
        message = "Source score moved in the owner-approved adverse direction."
    elif oriented_change < 0:
        message = "Source score moved opposite the owner-approved adverse direction."
    else:
        message = "No numeric change."

    return {
        "status": "comparison_available",
        "message": message,
        "limitation": LIMITATION,
        "previous_period": previous["observation_period_label"],
        "current_period": current["observation_period_label"],
        "previous_score": previous_score,
        "current_score": current_score,
        "source_change": source_change,
        "change_unit": change_unit,
        "direction_basis": policy["direction_basis"],
        "latest_observation_state": _observation_state(current),
    }


def _quarter_comparison(
    observations: list[dict[str, Any]],
    policy: dict[str, Any],
    *,
    change_unit: str,
) -> dict[str, Any]:
    by_period: dict[int, list[dict[str, Any]]] = {}
    try:
        for row in observations:
            ordinal = _quarter_ordinal(row.get("observation_period_label"))
            by_period.setdefault(ordinal, []).append(row)
    except ValueError as exc:
        return _withheld(str(exc))

    latest_ordinal = max(by_period)
    latest_rows = by_period[latest_ordinal]
    current_label = latest_rows[0]["observation_period_label"]
    if len(latest_rows) != 1:
        return _withheld(
            f"Duplicate observations exist for the latest quarter {current_label}.",
        )
    current = latest_rows[0]

    current_problem = _row_problem(current, "latest")
    if current_problem:
        return _withheld(current_problem, current=current)

    previous_ordinal = latest_ordinal - 1
    previous_rows = by_period.get(previous_ordinal)
    if not previous_rows:
        year, quarter_index = divmod(previous_ordinal, 4)
        expected_period = f"{year:04d}Q{quarter_index + 1}"
        return _withheld(
            f"Cannot compare: the immediately preceding calendar quarter "
            f"{expected_period} is missing.",
            current=current,
        )
    if len(previous_rows) != 1:
        return _withheld(
            f"Duplicate observations exist for the immediately preceding quarter "
            f"{previous_rows[0]['observation_period_label']}.",
            current=current,
        )
    previous = previous_rows[0]

    previous_problem = _row_problem(previous, "preceding")
    if previous_problem:
        return _withheld(previous_problem, current=current)
    segment_problem = _specification_segment_problem(previous, current)
    if segment_problem:
        return _withheld(segment_problem, current=current)

    try:
        previous_start = _iso_date(previous, "period_start")
        previous_end = _iso_date(previous, "period_end")
        current_start = _iso_date(current, "period_start")
        current_end = _iso_date(current, "period_end")
    except ValueError:
        return _withheld(
            "A reporting quarter has invalid dates for comparison.",
            current=current,
        )
    if previous_start > previous_end or current_start > current_end:
        return _withheld(
            "A reporting quarter has a start date after its end date.",
            current=current,
        )

    effective_dates = [
        effective_date
        for reason, effective_date in RISK_ADJUSTMENT_UPDATES.items()
        if reason in policy.get("reason_codes", [])
    ]
    try:
        previous_risk_segment = risk_adjustment_segment(previous, effective_dates)
        current_risk_segment = risk_adjustment_segment(current, effective_dates)
    except ValueError:
        return _withheld(
            "A reporting quarter has invalid dates for risk-adjustment comparison.",
            current=current,
        )
    if previous_risk_segment is None or current_risk_segment is None:
        return _withheld(
            "A reporting quarter crosses a risk-adjustment recalibration boundary.",
            current=current,
        )
    if previous_risk_segment != current_risk_segment:
        return _withheld(
            "Cannot compare across a risk-adjustment recalibration boundary.",
            current=current,
        )

    return _comparison(previous, current, policy, change_unit=change_unit)


def _annual_comparison(
    observations: list[dict[str, Any]],
    policy: dict[str, Any],
    *,
    change_unit: str,
) -> dict[str, Any]:
    by_end_date: dict[date, list[dict[str, Any]]] = {}
    try:
        dates = {
            id(row): (_iso_date(row, "period_start"), _iso_date(row, "period_end"))
            for row in observations
        }
    except ValueError as exc:
        return _withheld(str(exc))

    if any(start > end for start, end in dates.values()):
        return _withheld("An annual reporting period has a start date after its end date.")

    for row in observations:
        by_end_date.setdefault(dates[id(row)][1], []).append(row)

    latest_end = max(by_end_date)
    latest_rows = by_end_date[latest_end]
    if len(latest_rows) != 1:
        return _withheld("Duplicate observations exist for the latest annual reporting period.")
    current = latest_rows[0]

    current_problem = _row_problem(current, "latest")
    if current_problem:
        return _withheld(current_problem, current=current)

    previous_ends = [period_end for period_end in by_end_date if period_end < latest_end]
    if not previous_ends:
        return _withheld(
            "A preceding annual reporting period is not available for comparison.",
            current=current,
        )
    previous_end = max(previous_ends)
    previous_rows = by_end_date[previous_end]
    if len(previous_rows) != 1:
        return _withheld("Duplicate observations exist for the preceding annual reporting period.")
    previous = previous_rows[0]

    previous_problem = _row_problem(previous, "preceding")
    if previous_problem:
        return _withheld(previous_problem, current=current)
    previous_start, previous_end = dates[id(previous)]
    current_start, current_end = dates[id(current)]
    if previous_end >= current_start:
        return _withheld(
            "Annual reporting periods overlap; comparison is withheld.", current=current
        )
    if previous_end + timedelta(days=1) != current_start:
        return _withheld(
            "Annual reporting periods are not consecutive; a gap exists between them.",
            current=current,
        )
    if previous_start >= current_start:
        return _withheld(
            "Annual reporting periods are not in chronological order.",
            current=current,
        )
    segment_problem = _specification_segment_problem(previous, current)
    if segment_problem:
        return _withheld(
            segment_problem.replace("compare", "compare annual values"),
            current=current,
        )

    return _comparison(previous, current, policy, change_unit=change_unit)


def build_descriptive_interpretation(
    observations: list[dict[str, Any]],
    policy: dict[str, Any],
    *,
    observation_grain: str,
) -> dict[str, Any]:
    """Describe only the latest comparable source-score movement for one measure."""
    rows = list(observations)
    key = (
        policy.get("source_family"),
        policy.get("measure_code"),
        policy.get("resident_type"),
    )
    if not all(isinstance(value, str) and value.strip() for value in key):
        return _withheld("A complete canonical policy key is unavailable.")
    if any(
        (row.get("source_family"), row.get("measure_code"), row.get("resident_type")) != key
        for row in rows
    ):
        return _withheld("The selected observations do not match one exact measure policy key.")
    if any(row.get("observation_grain") != observation_grain for row in rows):
        return _withheld("The selected observations contain more than one reporting grain.")

    if (key[0], observation_grain) not in SUPPORTED_GRAINS:
        return _withheld("The source family and reporting grain are not a supported combination.")
    latest_state = _latest_observation_state(rows, observation_grain)
    if policy.get("forecast_disposition") == "suppressed":
        return {
            **_withheld(
                "This measure is suppressed by its lifecycle or series policy.",
                latest_observation_state=latest_state,
            ),
            "status": "suppressed",
        }
    if policy.get("forecast_disposition") != "descriptive_only":
        return _withheld(
            "The measure policy disposition is missing or invalid.",
            latest_observation_state=latest_state,
        )

    if observation_grain in {"mds_four_quarter_window", "claims_reporting_period"}:
        return {
            **_withheld(
                "This reporting grain is context only: rolling four-quarter windows and claims "
                "reporting periods are not treated as sequential independent observations.",
                latest_observation_state=latest_state,
            ),
            "status": "context_only",
        }
    if not rows:
        return _withheld(
            "No observations are available for the selected measure and reporting grain."
        )
    if policy.get("direction_status") != "approved" or policy.get("direction") not in {
        "higher_is_worse",
        "lower_is_worse",
    }:
        return _withheld(
            "An owner-approved source-score direction is not available for this measure.",
            latest_observation_state=latest_state,
        )
    if not isinstance(policy.get("direction_basis"), str) or not policy["direction_basis"].strip():
        return _withheld(
            "The owner-approved source-score direction rationale is unavailable.",
            latest_observation_state=latest_state,
        )

    threshold = policy.get("meaningful_change_threshold")
    change_unit = threshold.get("unit") if isinstance(threshold, dict) else None
    if not isinstance(change_unit, str) or not change_unit.strip():
        return _withheld(
            "The configured source-score difference unit is unavailable.",
            latest_observation_state=latest_state,
        )

    if observation_grain == "mds_quarter":
        result = _quarter_comparison(rows, policy, change_unit=change_unit)
    elif observation_grain == "mds_annual_period":
        result = _annual_comparison(rows, policy, change_unit=change_unit)
    else:
        return _withheld(
            "The selected reporting grain is not supported.",
            latest_observation_state=latest_state,
        )
    if result.get("latest_observation_state") is None:
        result["latest_observation_state"] = latest_state
    return result
