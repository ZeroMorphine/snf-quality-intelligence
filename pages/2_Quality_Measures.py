"""Interactive, source-faithful CMS Quality Measures Explorer."""

from __future__ import annotations

import os
import re
from typing import Any

import duckdb
import streamlit as st

from snf_quality_intelligence.measure_eligibility import (
    load_measure_deterioration_policy,
)
from snf_quality_intelligence.measure_explorer_data import (
    load_measure_explorer,
    prepare_chart_data,
)
from snf_quality_intelligence.measure_interpretation import (
    build_descriptive_interpretation,
)
from snf_quality_intelligence.presentation import page_header

FAMILY_LABELS = {"mds": "MDS Quality Measures", "claims": "Medicare Claims"}
GRAIN_LABELS = {
    "mds_quarter": "MDS quarterly score",
    "mds_four_quarter_window": "MDS four-quarter window",
    "mds_annual_period": "MDS annual period",
    "claims_reporting_period": "Claims reporting period",
}


def _display(value: Any) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return "Not available"
    return str(value)


def _measure_display_name(description: str) -> str:
    """Remove long-/short-stay qualifiers from the UI label, not source data."""
    concise = re.sub(r"\b(?:long|short)[ -]stay\b", "", description, flags=re.IGNORECASE)
    concise = re.sub(r"\(\s*\)", "", concise)
    concise = re.sub(r"\s+", " ", concise).strip(" \t\r\n-–—:;,")
    return concise or description


def _score(row: dict[str, Any], family: str) -> str:
    field = "canonical_score" if family == "mds" else "canonical_adjusted_score"
    return _display(row.get(field))


def _selected_observations(event: Any, series_rows: dict[int, list]) -> list[dict[str, Any]]:
    selection = getattr(event, "selection", None)
    if selection is None and hasattr(event, "get"):
        selection = event.get("selection", {})
    if selection is None:
        return []

    groups = selection.get("selected", []) if hasattr(selection, "get") else []
    selected = []
    for group in groups:
        series_index = group.get("series_index")
        indices = group.get("data_indices", [])
        rows = series_rows.get(series_index, [])
        for index in indices:
            if isinstance(index, int) and 0 <= index < len(rows):
                row = rows[index]
                if row is not None:
                    selected.append(row)
    return selected


def _table_rows(observations: list[dict[str, Any]], family: str) -> list[dict[str, str]]:
    return [
        {
            "Reporting period": row["observation_period_label"],
            "Score": _score(row, family),
            "Footnote": _display(row.get("canonical_footnote")),
            "Value state": _display(row.get("value_state")),
            "Resolution": _display(row.get("resolution_status")),
            "Specification segment": _display(row.get("specification_segment")),
            "Overlapping periods": ", ".join(row.get("overlapping_period_labels", []))
            or "None recorded",
            "Source vintages": ", ".join(row.get("source_vintages", [])),
            "Source files": ", ".join(row.get("source_files", [])),
        }
        for row in observations
    ]


def main() -> None:
    page_header("Measure history")
    st.title("Quality Measures")
    st.caption("Explore source-reported history for Bethel Home — Miravida Living · CCN 525554")

    database_path = os.environ.get("SNF_QUALITY_DATABASE", "").strip()
    if not database_path:
        st.error(
            "Set SNF_QUALITY_DATABASE to the accepted TASK-0014 "
            "snf_quality_trends.duckdb file before opening the explorer."
        )
        return

    try:
        data = load_measure_explorer(database_path)
        policy_document = load_measure_deterioration_policy()
    except (OSError, ValueError, duckdb.Error) as exc:
        st.error(f"Quality Measures data unavailable: {exc}")
        return

    policy_by_key = {
        (item["source_family"], item["measure_code"], item["resident_type"]): item
        for item in policy_document["measures"]
    }

    observations = data["observations"]
    if not observations:
        st.info(
            "No canonical observations are available for this facility in the selected database."
        )
        return

    families = sorted({row["source_family"] for row in observations})
    default_family = "mds" if "mds" in families else families[0]
    with st.container(border=True):
        st.subheader("Choose a measure")
        primary_filters = st.columns(2)
        family = primary_filters[0].selectbox(
            "Source family",
            families,
            index=families.index(default_family),
            format_func=lambda value: FAMILY_LABELS.get(value, value),
            key="quality_measure_source",
        )
        family_rows = [row for row in observations if row["source_family"] == family]

        measure_codes = sorted({row["measure_code"] for row in family_rows})
        descriptions_by_code = {
            code: sorted(
                {row["measure_description"] for row in family_rows if row["measure_code"] == code}
            )
            for code in measure_codes
        }
        selected_measure_code = primary_filters[1].selectbox(
            "Measure",
            measure_codes,
            format_func=lambda code: (
                f"{code} — {_measure_display_name(descriptions_by_code[code][0])}"
            ),
            key=f"quality_measure_{family}",
        )
        measure_rows = [
            row for row in family_rows if row["measure_code"] == selected_measure_code
        ]
        measure_descriptions = descriptions_by_code[selected_measure_code]
        measure_description = measure_descriptions[0]
        display_measure_description = _measure_display_name(measure_description)

        refinement_filters = st.columns(2)
        resident_types = sorted({row["resident_type"] for row in measure_rows})
        resident_type = refinement_filters[0].selectbox(
            "Resident type",
            resident_types,
            key=f"quality_resident_{family}_{selected_measure_code}",
        )
        resident_rows = [
            row for row in measure_rows if row["resident_type"] == resident_type
        ]

        grain_order = (
            "mds_quarter",
            "mds_four_quarter_window",
            "mds_annual_period",
            "claims_reporting_period",
        )
        grains = sorted(
            {row["observation_grain"] for row in resident_rows},
            key=grain_order.index,
        )
        grain = refinement_filters[1].selectbox(
            "Reporting grain",
            grains,
            format_func=lambda value: GRAIN_LABELS.get(value, value),
            key=f"quality_grain_{family}_{selected_measure_code}_{resident_type}",
        )

    selected_rows = [
        row for row in resident_rows if row["observation_grain"] == grain
    ]
    prepared = prepare_chart_data(
        selected_rows,
        source_family=family,
        observation_grain=grain,
    )

    display_descriptions = sorted({_measure_display_name(value) for value in measure_descriptions})
    if len(display_descriptions) > 1:
        st.caption(
            "CMS measure labels vary across these canonical observations: "
            + " · ".join(display_descriptions)
        )
    st.caption(
        "The initial view uses a stable first available MDS measure by code, not a performance "
        "ranking. Change any filter to explore another measure or reporting grain."
    )
    summary_columns = st.columns(3)
    summary_columns[0].metric("Canonical observations", f"{len(selected_rows):,}")
    summary_columns[1].metric("Resolved numeric points", f"{prepared['plotted_count']:,}")
    summary_columns[2].metric("Retained but not plotted", f"{prepared['excluded_count']:,}")

    if family == "claims" and any(
        row["overlapping_period_labels"] for row in selected_rows
    ):
        st.warning(
            "Some claims reporting periods overlap. They are displayed as separate reporting "
            "windows, not independent samples; no period deltas are calculated."
        )
    if grain == "mds_annual_period" and any(
        row.get("quarter_value_state") == "annual-quarter-unavailable"
        for row in selected_rows
    ):
        st.info(
            "Footnote 28 marks annual MDS values whose quarterly values are unavailable. "
            "The chart shows annual observations only; it does not create quarterly values."
        )
    if any(
        row.get("specification_boundary_status") == "crosses_boundary"
        for row in selected_rows
    ):
        st.info(
            "This view contains a reporting window that crosses a CMS specification boundary. "
            "The window is shown as a separate point; no quarterly line bridges that boundary."
        )

    policy = policy_by_key.get((family, selected_measure_code, resident_type), {})
    interpretation = build_descriptive_interpretation(
        selected_rows,
        policy,
        observation_grain=grain,
    )

    st.subheader("Descriptive interpretation")
    if interpretation["status"] == "comparison_available":
        change = interpretation["source_change"]
        previous_score = interpretation["previous_score"]
        current_score = interpretation["current_score"]
        change_unit = interpretation["change_unit"].replace("_", " ")
        interpretation_columns = st.columns(3)
        interpretation_columns[0].metric(
            "Previous source score",
            f"{interpretation['previous_period']}: {previous_score:f}",
        )
        interpretation_columns[1].metric(
            "Latest source score",
            f"{interpretation['current_period']}: {current_score:f}",
        )
        interpretation_columns[2].metric(
            "Observed change",
            f"{change:+f} {change_unit}",
        )
        st.info(interpretation["message"])
        st.caption(f"Direction basis: {interpretation['direction_basis']}")
    else:
        st.info(interpretation["message"])
        latest_state = interpretation.get("latest_observation_state")
        if latest_state:
            period = latest_state.get("reporting_period") or "Not available"
            numeric_state = (
                "finite numeric source score available"
                if latest_state.get("has_finite_numeric_source_score")
                else "no finite numeric source score available"
            )
            details = [
                f"Resolution: {latest_state.get('resolution_status', 'not recorded')}",
                f"Value state: {latest_state.get('value_state', 'not recorded')}",
                numeric_state,
            ]
            if latest_state.get("source_footnote"):
                details.append(f"Source footnote: {latest_state['source_footnote']}")
            st.caption(
                f"Latest source observation: {period} · " + " · ".join(details)
            )
    st.caption(interpretation["limitation"])

    st.divider()
    st.subheader(display_measure_description)
    st.caption(
        f"{FAMILY_LABELS[family]} · Measure {selected_measure_code} · {GRAIN_LABELS[grain]} · "
        f"Resident type: {resident_type}"
    )

    if prepared["plotted_count"]:
        chart_spec = {
            "tooltip": {
                "trigger": "axis" if grain == "mds_quarter" else "item",
                "confine": True,
            },
            "legend": {
                "show": len(prepared["series"]) > 1,
                "top": 8,
            },
            "aria": {"enabled": True},
            "grid": {
                "left": 72,
                "right": 24,
                "top": 52 if len(prepared["series"]) > 1 else 28,
                "bottom": 60,
                "containLabel": True,
            },
            "dataset": prepared["datasets"],
            "xAxis": {
                "type": "category",
                "data": prepared["categories"],
                "name": "Reporting period",
                "axisLabel": {
                    "rotate": 25 if family == "claims" else 0,
                    "hideOverlap": True,
                },
            },
            "yAxis": {"type": "value", "name": "Source-reported score", "scale": True},
            "series": prepared["series"],
        }
        if grain == "mds_quarter":
            chart_spec["tooltip"]["axisPointer"] = {"type": "cross"}
        if len(prepared["categories"]) > 12:
            chart_spec["dataZoom"] = [
                {"type": "slider", "height": 16, "bottom": 8}
            ]

        event = st.echarts_chart(
            chart_spec,
            theme="streamlit",
            renderer="svg",
            height=430,
            key=f"quality_chart_{family}_{selected_measure_code}_{resident_type}_{grain}",
            on_select="rerun",
            alt=(
                f"{display_measure_description} for {FAMILY_LABELS[family]} and resident type "
                f"{resident_type}, shown as {GRAIN_LABELS[grain]}. Footnotes, reporting "
                "periods, status, and source lineage are available in the tooltip and table."
            ),
        )
        selected = _selected_observations(event, prepared["series_rows"])
        if selected:
            st.subheader("Selected observation details")
            st.dataframe(_table_rows(selected, family), hide_index=True, width="stretch")
            with st.expander("Source lineage for selected observation"):
                for row in selected:
                    st.write(f"Reporting period: {row['observation_period_label']}")
                    st.json(
                        {
                            "Source version IDs": row["version_ids"],
                            "CMS archive vintages": row["source_vintages"],
                            "Archive SHA-256": row["archive_hashes"],
                            "Source files": row["source_files"],
                            "Source row numbers": row["source_row_numbers"],
                        }
                    )
        else:
            st.caption(
                "Select a point to inspect its period, footnote, specification, and "
                "source details. "
                "The complete filtered table is always available below."
            )
    else:
        st.info(
            "No resolved numeric values are available to plot for this selection. "
            "The source observations remain available in the table below."
        )

    st.subheader("All filtered observations")
    st.dataframe(_table_rows(selected_rows, family), hide_index=True, width="stretch")

    with st.expander("How to read this view"):
        st.write(
            "Only resolved, present, finite numeric scores are plotted. Footnotes remain "
            "annotations and do not silently suppress an otherwise valid score. Missing, "
            "blank, conflicting, and ambiguous observations remain in the table. MDS quarterly "
            "lines are separated by specification segment and broken at missing quarters. "
            "Four-quarter MDS windows, annual MDS values, and claims reporting periods are "
            "shown as unconnected points."
        )

    with st.expander("Data lineage and validation"):
        run = data["run_metadata"]
        st.write(f"Trend run: {run['run_id']}")
        st.write(f"Validation status: {run['validation_status']}")
        st.write(f"Source tables unchanged: {run['source_tables_unchanged']}")
        st.write("TASK-0013 source database SHA-256 before and after the trend build")
        st.code(run["source_database_sha256_before"])
        st.code(run["source_database_sha256_after"])


if __name__ == "__main__":
    main()
