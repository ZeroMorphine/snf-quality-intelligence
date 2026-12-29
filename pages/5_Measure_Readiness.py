"""Read-only measure history, comparability, and forecast-policy summary."""

from __future__ import annotations

import os
from typing import Any

import duckdb
import streamlit as st

from snf_quality_intelligence.measure_coverage_audit import audit_measure_coverage
from snf_quality_intelligence.presentation import page_header


def _policy_label(value: str | None, labels: dict[str, str]) -> str:
    if not value:
        return "Not recorded"
    return labels.get(value, value.replace("_", " ").capitalize())


def _history_summary(measure: dict[str, Any]) -> str:
    grains = measure["observation_summary"].get("by_grain", {})
    counts = (
        ("mds_quarter", "quarterly MDS results"),
        ("mds_four_quarter_window", "rolling four-quarter windows"),
        ("mds_annual_period", "annual MDS results"),
        ("claims_reporting_period", "claims reporting periods"),
    )
    parts = [
        f"{grains[key]} {label}"
        for key, label in counts
        if grains.get(key, 0)
    ]
    return "; ".join(parts) if parts else "No matched published results"


def _quarterly_display_summary(measure: dict[str, Any]) -> str:
    quarter = measure["quarter_trajectory"]
    points = quarter["displayable_points"]
    if not points:
        grains = measure["observation_summary"].get("by_grain", {})
        if grains.get("mds_annual_period", 0):
            return "Annual MDS results only; no quarterly series"
        if grains.get("claims_reporting_period", 0):
            return "Claims date-range results only; no quarterly series"
        return "No quarterly results available"

    segments = quarter["connected_segments"]
    first = quarter.get("first_displayable_quarter")
    latest = quarter.get("latest_displayable_quarter")
    if first and latest:
        period_range = f" ({first})" if first == latest else f" ({first}–{latest})"
    else:
        period_range = ""
    result_label = "quarterly result" if points == 1 else "quarterly results"
    if segments == 0:
        run_label = "no continuous run"
    elif segments == 1:
        run_label = "one continuous run"
    else:
        run_label = f"{segments} continuous runs"
    return f"{points} {result_label}; {run_label}{period_range}"


def _forecast_use_label(value: str) -> str:
    return _policy_label(
        value,
        {
            "descriptive_only": "Descriptive only",
            "suppressed": "Suppressed",
            "eligible": "Approved for forecasting",
        },
    )


def _leadership_rows(report: dict[str, Any]) -> list[dict[str, str]]:
    """Flatten verified audit fields into a concise, leadership-facing summary."""
    return [
        {
            "Measure code": str(measure["measure_code"]),
            "Measure": str(measure["measure_label"]),
            "Resident group": str(measure["resident_type"]),
            "History available": _history_summary(measure),
            "Quarterly display": _quarterly_display_summary(measure),
            "Forecast use": _forecast_use_label(measure["forecast_disposition"]),
        }
        for measure in report["measures"]
    ]


def _readiness_rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for measure in report["measures"]:
        observations = measure["observation_summary"]
        grains = observations.get("by_grain", {})
        quarter = measure["quarter_trajectory"]
        threshold = measure.get("meaningful_change_threshold") or {}
        history = measure.get("history_requirement") or {}
        chronological = measure.get("chronological_validation") or {}
        first = quarter.get("first_displayable_quarter")
        latest = quarter.get("latest_displayable_quarter")

        rows.append(
            {
                "Source family": measure["source_family"],
                "Measure code": measure["measure_code"],
                "Measure": measure["measure_label"],
                "Resident group": measure["resident_type"],
                "Published results (all periods)": observations["total"],
                "MDS quarterly results": grains.get("mds_quarter", 0),
                "Rolling 4-quarter results": grains.get("mds_four_quarter_window", 0),
                "Annual MDS results": grains.get("mds_annual_period", 0),
                "Claims reporting periods": grains.get("claims_reporting_period", 0),
                "Quarterly results shown": quarter["displayable_points"],
                "Continuous quarterly runs": quarter["connected_segments"],
                "Longest run (quarters)": quarter["longest_consecutive_points"],
                "Definition-consistent segments": quarter["specification_segments"],
                "Risk-adjustment segments": quarter.get("risk_adjustment_segments", 0),
                "Quarters crossing recalibration date": quarter.get(
                    "risk_adjustment_boundary_observations", 0
                ),
                "Quarterly display status": _policy_label(
                    quarter.get("display_state"),
                    {
                        "consecutive_quarter_segments_available": (
                            "Compatible quarterly runs available"
                        ),
                        "no_displayable_points": "No quarterly series to display",
                    },
                ),
                "Quarter range": f"{first}–{latest}" if first and latest else "—",
                "Forecast use": _forecast_use_label(measure["forecast_disposition"]),
                "Direction approval": _policy_label(
                    measure.get("direction_status"),
                    {
                        "proposed_from_measure_definition": "Proposed — owner review needed",
                        "approved": "Owner approved",
                    },
                ),
                "Meaningful-change threshold": _policy_label(
                    threshold.get("status"),
                    {
                        "owner_review_required": "Owner review needed",
                        "approved": "Approved",
                    },
                ),
                "Minimum history rule": _policy_label(
                    history.get("status"),
                    {
                        "owner_review_required": "Owner review needed",
                        "approved": "Approved",
                    },
                ),
                "Time-ordered forecast testing": _policy_label(
                    chronological.get("status"),
                    {
                        "not_started": "Not started",
                        "completed": "Completed",
                        "passed": "Passed",
                        "failed": "Failed",
                    },
                ),
            }
        )
    return rows


def _specification_label(value: dict[str, Any] | None) -> str:
    if not value:
        return "—"
    reference = value.get("reference")
    version = value.get("version")
    if reference and version:
        return f"{reference} ({version})"
    return str(reference or version or "—")


def _timeline_status_label(value: str | None) -> str:
    if not value:
        return "—"
    return {
        "scheduled_hybrid_respecification": "Scheduled — hybrid definition change",
        "scheduled_removal_from_nhqi": "Scheduled — removal from the quality initiative",
        "scheduled_risk_adjustment_recalibration": "Scheduled — risk-adjustment update",
    }.get(value, value.replace("_", " ").capitalize())


def _timeline_rows(report: dict[str, Any]) -> list[dict[str, str]]:
    rows = []
    for event in report["specification_timeline"]:
        before = _specification_label(event.get("before"))
        after = _specification_label(event.get("after"))
        specification_change = (
            f"{before} → {after}"
            if before != "—" or after != "—"
            else "—"
        )
        rows.append(
            {
                "Effective date": str(event.get("effective_date") or "—"),
                "Measure code": str(event.get("measure_code") or "—"),
                "Event": str(event.get("event_type") or "—").replace("_", " "),
                "Definition change": specification_change,
                "Status": _timeline_status_label(event.get("status")),
                "Description": str(event.get("description") or "—"),
                "Source": str(event.get("source") or "—"),
            }
        )
    return rows


def main() -> None:
    page_header("Data coverage")
    st.title("Measure Readiness")
    st.caption(
        "Bethel Home — Miravida Living · Oshkosh, Wisconsin · CCN 525554"
    )
    st.info(
        "This is a data-history and comparability view, not a quality rating. "
        "It shows which published results are available and where reporting periods, "
        "measure-definition changes, or risk-adjustment recalibrations limit like-for-like "
        "comparisons. It does not judge care performance or predict future outcomes."
    )

    with st.expander("How to interpret this page", expanded=False):
        st.markdown(
            """
**Reporting periods are not interchangeable.** MDS means Minimum Data Set.
Quarterly MDS results are quarter-specific. Rolling four-quarter windows overlap
and are not independent reporting periods. Annual results stay annual.
Claims date ranges may overlap and are not quarterly results.

**Quarterly runs show what can be displayed together.** A run is a sequence of
consecutive quarterly results that the audit considers compatible. A measure-definition
change or risk-adjustment recalibration starts a separate run. Recalibration can change
model coefficients without changing the measure reference; do not join those periods
into one continuous trend.

**Forecast status is a policy decision, not a performance rating.** “Descriptive
only” means the measure may be reviewed descriptively but has no approved forecast.
“Suppressed” means the current policy excludes it from forecasting. Neither status
means the facility is performing well or poorly.

**Missing is not zero.** An empty or unavailable result is not evidence of a zero
score. Use the Quality Measures page to inspect source-reported values and reporting
periods before discussing a measure in QAPI review.
"""
        )

    database_path = os.environ.get("SNF_QUALITY_DATABASE", "").strip()
    if not database_path:
        st.error(
            "Set SNF_QUALITY_DATABASE to the accepted TASK-0014 "
            "snf_quality_trends.duckdb file before opening Measure Readiness."
        )
        return

    try:
        report = audit_measure_coverage(database_path)
    except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
        st.error(f"Measure readiness data unavailable: {exc}")
        return

    database = report["database"]
    if not database["unchanged"]:
        st.error(
            "The accepted TASK-0014 database SHA-256 changed during the audit. "
            "Results are hidden; investigate the input artifact before continuing."
        )
        return

    summary = report["summary"]
    metric_definitions = (
        (
            "Measures in scope",
            summary["policy_measure_count"],
            "Number of measure definitions included in this audit.",
        ),
        (
            "Measures with quarterly results",
            summary["measures_with_displayable_quarter_points"],
            "Measures with quarterly results that can be displayed under current "
            "history and definition rules. This is not forecast eligibility.",
        ),
        (
            "Continuous quarterly segments",
            summary["connected_quarter_segments"],
            "Total separate runs of compatible quarterly results across all measures. "
            "This is a segment count, not a measure count or forecast count.",
        ),
        (
            "Measures approved for forecasting",
            summary["forecast_eligible_count"],
            "Measures that have cleared the required forecast policy and validation "
            "gates. This is not a quality score.",
        ),
    )
    metrics = st.columns(4)
    for column, (label, value, help_text) in zip(metrics, metric_definitions, strict=True):
        column.metric(label, f"{value:,}", help=help_text)

    if summary["forecast_eligible_count"] == 0:
        st.info(
            "No measures are approved for forecasting. This is an "
            "evidence and policy safeguard—not a performance rating. The "
            "source-score directions are owner-approved; meaningful-change "
            "thresholds and minimum independent-period rules remain unresolved; "
            "time-ordered forecast testing has not started."
        )

    unmapped = summary.get("unmapped_observation_keys", [])
    if unmapped:
        keys = "; ".join(
            f"{item['source_family']} / {item['measure_code']} / {item['resident_type']}"
            for item in unmapped
        )
        st.warning(f"Unmapped observation keys are present: {keys}")

    st.subheader("At-a-glance measure history")
    st.caption(
        "This summary keeps reporting-period types separate and shows whether "
        "quarterly results form one run or multiple runs."
    )
    st.dataframe(_leadership_rows(report), hide_index=True, width="stretch")

    with st.expander("Detailed audit fields", expanded=False):
        st.caption(
            "Definition-consistent segments describe the measure definition; risk-adjustment "
            "segments describe distinct coefficient eras. Quarters crossing a scheduled "
            "recalibration date are not displayed. Status text is translated for readability; "
            "the source policy and eligibility rules are unchanged."
        )
        st.dataframe(_readiness_rows(report), hide_index=True, width="stretch")

    st.subheader("Specification, lifecycle and risk-adjustment timeline")
    st.caption(
        "These dates include measure-definition, lifecycle, and risk-adjustment changes, "
        "not resident outcomes or reporting periods. Check them before comparing results."
    )
    timeline = _timeline_rows(report)
    if timeline:
        st.dataframe(timeline, hide_index=True, width="stretch")
    else:
        st.info(
            "No specification, lifecycle, or scheduled risk-adjustment events are recorded."
        )

    run = report.get("source_run", {})
    database = report.get("database", {})
    st.caption(
        f"Source run: {run.get('run_id', 'not recorded')} · "
        f"Read-only database hash unchanged: {database.get('unchanged', False)}"
    )
    st.caption(
        "Use the Quality Measures page to inspect source-reported values, interactive "
        "quarterly trajectories, annual and claims results, and observation lineage."
    )


if __name__ == "__main__":
    main()
