"""Descriptive staffing and source-context view for the target nursing home."""

from __future__ import annotations

import os
from typing import Any

import duckdb
import streamlit as st

from snf_quality_intelligence.presentation import page_header
from snf_quality_intelligence.staffing_benchmark_data import (
    load_staffing_benchmark_context,
)

GROUPS = (
    ("rating", "Staffing rating"),
    ("reported_hours", "Reported staffing hours"),
    ("turnover", "Turnover and administrator movement"),
    ("case_mix", "Case-mix staffing"),
    ("facility_only", "Facility-only adjusted and case-mix values"),
)

VALUE_STATES = {
    "present": "Present",
    "missing_field": "Missing field",
    "explicit_null": "Explicit null",
    "blank": "Blank",
    "missing_value": "Not present in source",
    "not_applicable": "Not applicable",
}


def _value_text(field: dict[str, Any]) -> str:
    state = field["state"]
    if state == "present":
        return str(field["value"])
    if state == "not_applicable":
        return "Not applicable"
    return f"Not available ({VALUE_STATES.get(state, state)})"


def _context_rows(
    entries: list[dict[str, Any]],
    *,
    include_wisconsin: bool,
) -> list[dict[str, str]]:
    rows = []
    for entry in entries:
        row = {
            "Measure": entry["label"],
            "Facility": _value_text(entry["facility"]),
            "U.S. national": _value_text(entry["national"]),
            "Unit": entry["unit"],
            "Status": "Context only",
        }
        if include_wisconsin:
            row["Wisconsin"] = _value_text(entry["wisconsin"])
            row = {
                "Measure": row["Measure"],
                "Facility": row["Facility"],
                "Wisconsin": row["Wisconsin"],
                "U.S. national": row["U.S. national"],
                "Unit": row["Unit"],
                "Status": row["Status"],
            }
        rows.append(row)
    return rows


def _facility_rows(entries: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "Measure": entry["label"],
            "Facility value": _value_text(entry["facility"]),
            "Unit": entry["unit"],
            "Value state": VALUE_STATES.get(
                entry["facility"]["state"], entry["facility"]["state"]
            ),
        }
        for entry in entries
    ]


def main() -> None:
    page_header("Workforce")
    st.title("Staffing & Benchmark Context")
    st.caption(
        "Public CMS staffing, turnover, and case-mix fields for "
        "Bethel Home — Miravida Living · CCN 525554"
    )

    database_path = os.environ.get("SNF_QUALITY_DATABASE", "").strip()
    if not database_path:
        st.error(
            "Set SNF_QUALITY_DATABASE to the accepted TASK-0014 "
            "snf_quality_trends.duckdb file before opening this page."
        )
        return

    try:
        data = load_staffing_benchmark_context(database_path)
    except (OSError, ValueError, duckdb.Error) as exc:
        st.error(f"Staffing context unavailable: {exc}")
        return

    st.subheader(data["provider_name"])
    st.caption(f"CCN {data['ccn']} · P0 dataset {data['provider_dataset_id']}")
    st.caption(
        "Provider Information processing date: "
        f"{data['provider_source_processing_date'] or 'Not available'}."
    )
    st.caption(
        "State US Averages processing date: "
        f"{data['benchmark_processing_date'] or 'Not available'}."
    )
    st.info(
        "Facility, Wisconsin, and U.S. values are shown as separate source context. "
        "The CMS State US Averages file supplies a processing date, not a matched "
        "staffing reporting period. These values are not an aligned comparison: "
        "no deltas and no rankings are calculated."
    )

    for group_key, title in GROUPS:
        group_entries = [
            entry for entry in data["entries"] if entry["group"] == group_key
        ]
        if not group_entries:
            continue

        st.divider()
        st.subheader(title)
        state_national = [
            entry for entry in group_entries
            if entry["geography_policy"] == "WI_AND_NATION"
        ]
        national_only = [
            entry for entry in group_entries
            if entry["geography_policy"] == "NATION_ONLY"
        ]
        facility_only = [
            entry for entry in group_entries
            if entry["geography_policy"] == "FACILITY_ONLY"
        ]

        if state_national:
            st.caption("Fields published with separate Wisconsin and U.S. values.")
            st.dataframe(
                _context_rows(state_national, include_wisconsin=True),
                hide_index=True,
                width="stretch",
            )
        if national_only:
            st.subheader("U.S.-only fields")
            st.caption(
                "CMS does not publish a Wisconsin value for these State US Averages "
                "columns. No Wisconsin column is shown."
            )
            st.dataframe(
                _context_rows(national_only, include_wisconsin=False),
                hide_index=True,
                width="stretch",
            )
        if facility_only:
            st.caption("These Provider Information fields have no crosswalked P1 counterpart.")
            st.dataframe(
                _facility_rows(facility_only),
                hide_index=True,
                width="stretch",
            )

    st.divider()
    st.subheader("CMS source footnotes")
    footnote_rows = [
        {
            "Source footnote": note["label"],
            "Value": _value_text(note["facility"]),
            "Value state": VALUE_STATES.get(
                note["facility"]["state"], note["facility"]["state"]
            ),
        }
        for note in data["footnotes"]
    ]
    if footnote_rows:
        st.dataframe(footnote_rows, hide_index=True, width="stretch")
    else:
        st.info("No staffing footnote fields were retained in the selected provider record.")

    with st.expander("Source lineage and interpretation"):
        run = data["run_metadata"]
        st.write(f"TASK-0013 benchmark run: {run['run_id']}")
        st.write(f"P1 dataset: {run['source_dataset_id']}")
        st.write(f"P0 table invariance verified: {run['p0_table_invariance_verified']}")
        st.write("P0 source database SHA-256 recorded by TASK-0013")
        st.code(run["source_p0_database_sha256"])
        st.write("TASK-0013 quality-measure crosswalk SHA-256")
        st.code(run["source_task13_crosswalk_sha256"])
        st.write("TASK-0019 staffing crosswalk SHA-256")
        st.code(run["staffing_crosswalk_sha256"])
        st.write(
            "Provider Information and State US Averages are separate source publications. "
            "Their processing dates do not define an equivalent staffing measurement period."
        )

    st.caption(
        "This page reports source values only. It does not assess staffing adequacy, "
        "causality, regulatory compliance, performance rank, or a need for operational action."
    )


if __name__ == "__main__":
    main()
