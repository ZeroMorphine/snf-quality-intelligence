"""Read-only measure coverage, history, and policy-gate summary."""

from __future__ import annotations

import os
from typing import Any

import duckdb
import streamlit as st

from snf_quality_intelligence.measure_coverage_audit import audit_measure_coverage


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
                "Resident type": measure["resident_type"],
                "Canonical observations": observations["total"],
                "MDS quarter observations": grains.get("mds_quarter", 0),
                "Rolling four-quarter windows": grains.get("mds_four_quarter_window", 0),
                "Annual MDS periods": grains.get("mds_annual_period", 0),
                "Claims reporting periods": grains.get("claims_reporting_period", 0),
                "Displayable quarter points": quarter["displayable_points"],
                "Connected descriptive segments": quarter["connected_segments"],
                "Longest consecutive run": quarter["longest_consecutive_points"],
                "Specification segments": quarter["specification_segments"],
                "Quarter display state": quarter["display_state"],
                "Quarter range": f"{first}–{latest}" if first and latest else "—",
                "Forecast disposition": measure["forecast_disposition"],
                "Direction status": measure["direction_status"],
                "Threshold status": threshold.get("status", "not recorded"),
                "History status": history.get("status", "not recorded"),
                "Chronological validation": chronological.get("status", "not recorded"),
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
                "Specification change": specification_change,
                "Status": str(event.get("status") or "—"),
                "Description": str(event.get("description") or "—"),
                "Source": str(event.get("source") or "—"),
            }
        )
    return rows


def main() -> None:
    st.set_page_config(page_title="Measure Readiness", layout="wide")
    st.title("Measure Readiness")
    st.caption(
        "Per-measure descriptive history coverage and specification lifecycle for "
        "Bethel Home — Miravida Living · CCN 525554."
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
    metrics = st.columns(4)
    for column, label, value in zip(
        metrics,
        (
            "Configured measures",
            "Measures with quarter points",
            "Connected descriptive segments",
            "Forecast-eligible measures",
        ),
        (
            summary["policy_measure_count"],
            summary["measures_with_displayable_quarter_points"],
            summary["connected_quarter_segments"],
            summary["forecast_eligible_count"],
        ),
        strict=True,
    ):
        column.metric(label, f"{value:,}")

    if summary["forecast_eligible_count"] == 0:
        st.info(
            "No measures are currently forecast-eligible. Descriptive coverage and "
            "connected chart segments do not satisfy forecast policy or validation gates."
        )

    unmapped = summary.get("unmapped_observation_keys", [])
    if unmapped:
        keys = "; ".join(
            f"{item['source_family']} / {item['measure_code']} / {item['resident_type']}"
            for item in unmapped
        )
        st.warning(f"Unmapped observation keys are present: {keys}")

    st.subheader("Per-measure readiness")
    st.caption(
        "Observation grains are kept separate. Connected segments describe chartable "
        "quarter sequences only; they are not forecast eligibility or deterioration labels."
    )
    st.dataframe(_readiness_rows(report), hide_index=True, width="stretch")

    st.subheader("Specification and lifecycle timeline")
    timeline = _timeline_rows(report)
    if timeline:
        st.dataframe(timeline, hide_index=True, width="stretch")
    else:
        st.info("No specification, lifecycle, or scheduled risk-adjustment events are recorded.")

    run = report.get("source_run", {})
    database = report.get("database", {})
    st.caption(
        f"Source run: {run.get('run_id', 'not recorded')} · "
        f"Read-only database hash unchanged: {database.get('unchanged', False)}"
    )
    st.caption(
        "Use the Quality Measures page to inspect source-reported values, interactive "
        "quarterly trajectories, native-grain annual/claims views, and observation lineage."
    )


if __name__ == "__main__":
    main()
