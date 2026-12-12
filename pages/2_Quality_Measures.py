"""Source-faithful CMS measure exploration with explicit benchmark context."""

from __future__ import annotations

import os
import re
from decimal import Decimal
from typing import Any

import duckdb
import streamlit as st

from snf_quality_intelligence.dashboard_data import load_benchmark_context
from snf_quality_intelligence.measure_explorer_data import (
    load_measure_explorer,
    prepare_chart_data,
)

FAMILY_LABELS = {"mds": "MDS Quality Measures", "claims": "Medicare Claims"}
GRAIN_LABELS = {
    "mds_quarter": "MDS quarterly score",
    "mds_four_quarter_window": "MDS four-quarter window",
    "mds_annual_period": "MDS annual period",
    "claims_reporting_period": "Claims reporting period",
}
DISPLAY_TABLE_FIELDS = (
    "Reporting period",
    "Source-reported value",
    "Footnote",
    "Value state",
    "Resolution",
    "Specification",
)


def _display(value: Any) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return "Not available"
    return str(value)


def _measure_display_name(description: str) -> str:
    """Remove stay qualifiers from visible labels, not from source records."""
    concise = re.sub(
        r"\b(?:long|short)[ -]stay\b", "", description, flags=re.IGNORECASE
    )
    concise = re.sub(r"\(\s*\)", "", concise)
    concise = re.sub(r"\s+", " ", concise).strip(" \t\r\n-–—:;,")
    return concise or description


def _measure_option_label(code: str, description: str, limit: int = 58) -> str:
    label = f"{code} — {_measure_display_name(description)}"
    return label if len(label) <= limit else f"{label[: limit - 1].rstrip()}…"


def _resident_key(value: str) -> str:
    """Match the CMS spacing/hyphen variants without mixing populations."""
    return re.sub(r"[\s-]+", "", value).casefold()


def _score(row: dict[str, Any], family: str) -> str:
    field = "canonical_score" if family == "mds" else "canonical_adjusted_score"
    return _display(row.get(field))


def _selected_observations(
    event: Any, series_rows: dict[int, list]
) -> list[dict[str, Any]]:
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


def _table_rows(
    observations: list[dict[str, Any]], family: str
) -> list[dict[str, str]]:
    return [
        {
            "Reporting period": row["observation_period_label"],
            "Source-reported value": _score(row, family),
            "Footnote": _display(row.get("canonical_footnote")),
            "Value state": _display(row.get("value_state")),
            "Resolution": _display(row.get("resolution_status")),
            "Specification": _display(row.get("specification_segment")),
        }
        for row in observations
    ]


def _lineage_rows(observations: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "Reporting period": row["observation_period_label"],
            "CMS archive vintages": ", ".join(row.get("source_vintages", [])),
            "Source files": ", ".join(row.get("source_files", [])),
            "Source row numbers": _display(row.get("source_row_numbers")),
            "Archive SHA-256": ", ".join(row.get("archive_hashes", [])),
        }
        for row in observations
    ]


def _find_benchmark_context(
    comparisons: list[dict[str, Any]],
    *,
    family: str,
    measure_code: str,
    resident_type: str,
) -> dict[str, Any] | None:
    resident_key = _resident_key(resident_type)
    return next(
        (
            row
            for row in comparisons
            if row["source_family"] == family
            and row["measure_code"] == measure_code
            and _resident_key(row["resident_type"]) == resident_key
        ),
        None,
    )


def _benchmark_value(value: Any, unit: str) -> str:
    rendered = _display(value)
    if unit == "percentage":
        return f"{rendered}%"
    return rendered


def _render_benchmark_context(row: dict[str, Any] | None) -> None:
    st.subheader("Wisconsin and U.S. context")
    if row is None:
        st.info(
            "No approved Wisconsin or U.S. context mapping exists for this exact "
            "source family, measure, and resident population."
        )
        return

    status = row["status"]
    if status == "suppressed":
        st.warning(
            "Benchmark values are suppressed for this measure. No facility, Wisconsin, "
            "or U.S. benchmark numbers are displayed here."
        )
        st.write(row["suppression_reason"])
        st.caption(
            f"CMS benchmark source: State US Averages · processing date "
            f"{row['benchmark_processing_date']}"
        )
        return

    unit = row["unit"]
    if status == "context_only":
        st.info(
            "These are separate source values for context, not a direct comparison. "
            "The benchmark publication does not establish the matching measure period "
            "and specification, so no facility-minus-benchmark delta is calculated."
        )
    else:
        st.caption(
            "The stored crosswalk marks this measure as comparable. Differences below "
            "are the approved facility-minus-benchmark values."
        )

    columns = st.columns(3, gap="large")
    columns[0].metric(
        "Facility value in benchmark crosswalk",
        _benchmark_value(row["facility_value"], unit),
    )
    columns[1].metric(
        "Wisconsin",
        _benchmark_value(row["wi_benchmark_value"], unit),
    )
    columns[2].metric(
        "U.S. national",
        _benchmark_value(row["nation_benchmark_value"], unit),
    )
    if unit == "rate_per_1000_long_stay_resident_days":
        st.caption("Unit: source-reported rate per 1,000 long-stay resident days.")
    elif unit == "percentage":
        st.caption("Unit: source-reported percentage. A percentage-point delta is not inferred.")

    facility_period = _display(row["published_measure_period"])
    st.caption(
        f"Facility source reporting period: {facility_period} · "
        f"facility source processing date: {_display(row['p0_processing_date'])}."
    )
    st.caption(
        "CMS State US Averages benchmark processing date: "
        f"{_display(row['benchmark_processing_date'])}. This is a processing date, "
        "not a published benchmark measure period."
    )
    st.caption(
        "The facility value shown here is the crosswalk's selected source value. "
        "It is not necessarily the same grain or period as the chart above."
    )
    st.write(f"**Crosswalk rationale:** {row['rationale']}")

    if status == "comparable":
        delta_unit = (
            "percentage points"
            if row["difference_unit"] == "percentage_points"
            else row["difference_unit"]
        )
        st.write(
            f"Facility minus Wisconsin: {_display(row['delta_wi'])} {delta_unit}"
        )
        st.write(
            f"Facility minus U.S.: {_display(row['delta_nation'])} {delta_unit}"
        )


def _render_evidence_review(
    observations: list[dict[str, Any]],
    *,
    prepared: dict[str, Any],
    family: str,
    grain: str,
) -> None:
    unresolved = sum(row["resolution_status"] != "resolved" for row in observations)
    non_present = sum(row["value_state"] != "present" for row in observations)
    footnoted = sum(bool(row.get("canonical_footnote")) for row in observations)
    duplicates = sum(bool(row.get("within_publication_duplicate")) for row in observations)
    conflicts = sum(bool(row.get("has_cross_publication_conflict")) for row in observations)
    overlaps = sum(bool(row.get("overlapping_period_labels")) for row in observations)
    boundaries = sum(
        row.get("specification_boundary_status") == "crosses_boundary"
        for row in observations
    )

    st.subheader("Evidence review")
    review_columns = st.columns(4, gap="large")
    review_metrics = (
        ("Not plotted", prepared["excluded_count"]),
        ("Unresolved", unresolved),
        ("Footnoted", footnoted),
        ("Duplicate/conflict flags", duplicates + conflicts),
    )
    for column, (label, value) in zip(review_columns, review_metrics, strict=True):
        column.metric(label, f"{value:,}")

    reasons = []
    if non_present:
        reasons.append(
            f"{non_present} observations have a missing or non-present source value state"
        )
    if unresolved:
        reasons.append(f"{unresolved} observations are not resolved")
    if footnoted:
        reasons.append(f"{footnoted} observations carry source footnotes")
    if duplicates or conflicts:
        reasons.append(
            f"{duplicates} duplicate and {conflicts} cross-publication conflict flags "
            "are retained"
        )
    if overlaps:
        reasons.append(f"{overlaps} observations contain overlapping reporting windows")
    if boundaries:
        reasons.append(f"{boundaries} observations cross a CMS specification boundary")

    if reasons:
        for reason in reasons:
            st.write(f"- {reason}")
        st.caption(
            "Review the source definition, reporting period, value state, and lineage "
            "for the affected observations before drawing an operational conclusion."
        )
    else:
        st.caption(
            "No unresolved, missing-value, footnote, duplicate, conflict, overlap, or "
            "specification-boundary flags are present in this selected view."
        )

    if family == "claims" and overlaps:
        st.warning(
            "Claims reporting windows are not independent samples. They are shown as "
            "separate source periods; no sequential period delta is calculated."
        )
    if grain == "mds_annual_period" and any(
        row.get("quarter_value_state") == "annual-quarter-unavailable"
        for row in observations
    ):
        st.info(
            "Footnote 28 indicates unavailable quarterly values for annual MDS records. "
            "No quarterly observations are synthesized."
        )


def main() -> None:
    st.title("Quality Measures")
    st.caption(
        "Source-reported CMS history for Bethel Home — Miravida Living · CCN 525554"
    )

    database_path = os.environ.get("SNF_QUALITY_DATABASE", "").strip()
    if not database_path:
        st.error(
            "Set SNF_QUALITY_DATABASE to the accepted TASK-0014 "
            "snf_quality_trends.duckdb file before opening the explorer."
        )
        return

    try:
        data = load_measure_explorer(database_path)
    except (OSError, ValueError, duckdb.Error) as exc:
        st.error(f"Quality Measures data unavailable: {exc}")
        return

    observations = data["observations"]
    if not observations:
        st.info(
            "No canonical observations are available for this facility in the selected database."
        )
        return

    try:
        benchmark_data = load_benchmark_context(database_path)
    except (OSError, ValueError, duckdb.Error) as exc:
        st.error(f"Wisconsin/U.S. benchmark context unavailable: {exc}")
        return

    families = sorted({row["source_family"] for row in observations})
    default_family = "mds" if "mds" in families else families[0]
    with st.container(border=True):
        st.subheader("Explore a measure")
        primary_filters = st.columns([1, 2], gap="large")
        family = primary_filters[0].selectbox(
            "Source",
            families,
            index=families.index(default_family),
            format_func=lambda value: FAMILY_LABELS.get(value, value),
            key="quality_measure_source",
        )
        family_rows = [row for row in observations if row["source_family"] == family]

        measure_codes = sorted({row["measure_code"] for row in family_rows})
        descriptions_by_code = {
            code: sorted(
                {
                    row["measure_description"]
                    for row in family_rows
                    if row["measure_code"] == code
                }
            )
            for code in measure_codes
        }
        selected_measure_code = primary_filters[1].selectbox(
            "Quality measure",
            measure_codes,
            format_func=lambda code: _measure_option_label(
                code, descriptions_by_code[code][0]
            ),
            key=f"quality_measure_{family}",
        )
        measure_rows = [
            row for row in family_rows if row["measure_code"] == selected_measure_code
        ]
        measure_descriptions = descriptions_by_code[selected_measure_code]
        measure_description = measure_descriptions[0]
        display_measure_description = _measure_display_name(measure_description)

        refinement_filters = st.columns(2, gap="large")
        resident_types = sorted({row["resident_type"] for row in measure_rows})
        resident_type = refinement_filters[0].selectbox(
            "Resident population",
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

    display_descriptions = sorted(
        {_measure_display_name(value) for value in measure_descriptions}
    )
    if len(display_descriptions) > 1:
        st.caption(
            "CMS descriptions vary across the selected measure's source history: "
            + " · ".join(display_descriptions)
        )

    st.subheader(display_measure_description)
    st.caption(
        f"{FAMILY_LABELS[family]} · Measure {selected_measure_code} · "
        f"{GRAIN_LABELS[grain]} · Resident population: {resident_type}"
    )
    summary_columns = st.columns(3, gap="large")
    summary_columns[0].metric("Source observations", f"{len(selected_rows):,}")
    summary_columns[1].metric("Resolved numeric points", f"{prepared['plotted_count']:,}")
    summary_columns[2].metric("Retained but not plotted", f"{prepared['excluded_count']:,}")

    if family == "claims" and any(
        row["overlapping_period_labels"] for row in selected_rows
    ):
        st.warning(
            "Some claims reporting periods overlap. They are separate reporting windows, "
            "not independent samples; no period deltas are calculated."
        )
    if any(
        row.get("specification_boundary_status") == "crosses_boundary"
        for row in selected_rows
    ):
        st.info(
            "This view contains a reporting window that crosses a CMS specification boundary. "
            "The window is shown as a separate point; no quarterly line bridges that boundary."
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
                "right": 28,
                "top": 48 if len(prepared["series"]) > 1 else 28,
                "bottom": 68,
                "containLabel": True,
            },
            "dataset": prepared["datasets"],
            "xAxis": {
                "type": "category",
                "data": prepared["categories"],
                "name": "Reporting period",
                "nameLocation": "middle",
                "nameGap": 42,
                "axisLabel": {
                    "rotate": 22 if family == "claims" else 0,
                    "hideOverlap": True,
                    "margin": 12,
                },
            },
            "yAxis": {
                "type": "value",
                "name": "Source-reported score",
                "nameLocation": "middle",
                "nameGap": 54,
                "scale": True,
            },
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
            height=400,
            key=f"quality_chart_{family}_{selected_measure_code}_{resident_type}_{grain}",
            on_select="rerun",
            alt=(
                f"{display_measure_description} for {FAMILY_LABELS[family]} and "
                f"{resident_type}, shown as {GRAIN_LABELS[grain]}. Exact periods, "
                "footnotes, status, and provenance are available below."
            ),
        )
        selected = _selected_observations(event, prepared["series_rows"])
        if selected:
            st.subheader("Selected observation")
            st.dataframe(
                _table_rows(selected, family),
                hide_index=True,
                width="stretch",
            )
            with st.expander("Selected observation source lineage"):
                st.dataframe(
                    _lineage_rows(selected),
                    hide_index=True,
                    width="stretch",
                )
                for row in selected:
                    st.json(
                        {
                            "Source version IDs": row["version_ids"],
                            "Source row numbers": row["source_row_numbers"],
                        }
                    )
        else:
            st.caption(
                "Select a chart point to inspect its exact period and source lineage. "
                "The complete filtered observation table remains available below."
            )
    else:
        st.info(
            "No resolved numeric values are available to plot for this selection. "
            "The original source observations remain available in the table."
        )

    st.divider()
    st.subheader("All filtered observations")
    st.dataframe(
        _table_rows(selected_rows, family),
        hide_index=True,
        width="stretch",
    )
    with st.expander("Source provenance for all filtered observations"):
        st.dataframe(
            _lineage_rows(selected_rows),
            hide_index=True,
            width="stretch",
        )

    benchmark_row = _find_benchmark_context(
        benchmark_data["comparisons"],
        family=family,
        measure_code=selected_measure_code,
        resident_type=resident_type,
    )
    _render_benchmark_context(benchmark_row)
    _render_evidence_review(
        selected_rows,
        prepared=prepared,
        family=family,
        grain=grain,
    )

    with st.expander("How to read this view"):
        st.write(
            "Only resolved, present, finite numeric scores are plotted. Footnotes remain "
            "annotations and do not silently suppress an otherwise valid score. Missing, "
            "blank, conflicting, and ambiguous observations remain in the table. MDS "
            "quarterly lines are separated by specification segment and broken at missing "
            "quarters. Four-quarter MDS windows, annual MDS values, and claims reporting "
            "periods are shown as unconnected points."
        )

    with st.expander("Data lineage and validation"):
        run = data["run_metadata"]
        benchmark_run = benchmark_data["run_metadata"]
        st.write(f"TASK-0014 trend run: {run['run_id']}")
        st.write(f"Validation status: {run['validation_status']}")
        st.write(f"Source tables unchanged: {run['source_tables_unchanged']}")
        st.code(run["source_database_sha256_before"])
        st.code(run["source_database_sha256_after"])
        st.write(f"TASK-0013 benchmark run: {benchmark_run['run_id']}")
        st.write(
            f"TASK-0013 benchmark processing date: "
            f"{benchmark_run['benchmark_processing_date']}"
        )
        st.write("TASK-0013 P0 source database SHA-256")
        st.code(benchmark_run["source_p0_database_sha256"])
        st.write("TASK-0013 crosswalk SHA-256")
        st.code(benchmark_run["crosswalk_sha256"])


if __name__ == "__main__":
    main()
