"""Provider Information health-inspection cycle summary."""

from __future__ import annotations

import os

import duckdb
import streamlit as st

from snf_quality_intelligence.presentation import page_header
from snf_quality_intelligence.survey_deficiency_data import (
    CYCLE_1_FIELDS,
    CYCLE_2_3_FIELDS,
    SURVEY_DEFICIENCY_FIELDS,
    THREE_YEAR_FIELDS,
    load_survey_deficiency_summary,
)

STATE_LABELS = {
    "present": "Present",
    "missing_field": "Missing field",
    "explicit_null": "Explicit null",
    "blank": "Blank",
}


def _display_value(field: dict) -> str:
    if field["state"] != "present":
        return "Not available"
    value = field["value"]
    return str(value)


def _table_rows(fields: dict, keys: tuple[str, ...]) -> list[dict[str, str]]:
    return [
        {
            "CMS field": SURVEY_DEFICIENCY_FIELDS[key],
            "Source field": key,
            "Value": _display_value(fields[key]),
            "Value state": STATE_LABELS[fields[key]["state"]],
        }
        for key in keys
    ]


def main() -> None:
    page_header("Inspection cycles")
    st.title("Survey & Deficiency Summary")
    st.caption(
        "CMS Provider Information inspection-cycle fields for "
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
        data = load_survey_deficiency_summary(database_path)
    except (OSError, ValueError, duckdb.Error) as exc:
        st.error(f"Survey and deficiency summary unavailable: {exc}")
        return

    st.subheader(data["provider_name"])
    st.caption(f"CCN {data['ccn']} · CMS dataset {data['source_dataset_id']}")
    st.caption(
        "Provider Information source processing date: "
        f"{data['source_processing_date'] or 'Not available'}. "
        "This is not the inspection survey date."
    )

    st.info(
        "This page uses the health-inspection cycle summary retained in the "
        "one-row-per-provider CMS Provider Information file. It is not a "
        "citation-level deficiency register."
    )

    fields = data["fields"]
    st.divider()
    st.subheader("Cycle 1 — most recent 12 months")
    st.caption(
        "CMS defines the cycle 1 total as the most recent standard health survey "
        "plus complaint and infection-control surveys from the most recent 12 months."
    )
    st.dataframe(
        _table_rows(fields, CYCLE_1_FIELDS),
        hide_index=True,
        width="stretch",
    )

    st.divider()
    st.subheader("Cycle 2/3 — combined 13–36 months")
    st.caption(
        "CMS defines the combined cycle 2/3 total as the second most recent "
        "standard survey plus complaint and infection-control surveys from "
        "13–36 months ago. The source does not provide a separate cycle 3 "
        "total in this Provider Information field set."
    )
    st.dataframe(
        _table_rows(fields, CYCLE_2_3_FIELDS),
        hide_index=True,
        width="stretch",
    )

    st.divider()
    st.subheader("Three-year summary context")
    st.dataframe(
        _table_rows(fields, THREE_YEAR_FIELDS),
        hide_index=True,
        width="stretch",
    )

    with st.expander("Scope and interpretation"):
        st.write(
            "Provider Information contains aggregate inspection-cycle fields. "
            "The values shown here do not include individual citation tags, "
            "scope/severity, correction status, or a citation-by-citation inspection "
            "timeline. Some published citation counts can include complaints and "
            "infection-control surveys, and not every citation contributes to the "
            "health-inspection rating."
        )
        st.write(
            "Absent keys, explicit nulls, and blank source strings are shown as "
            "Not available with their distinct value states. A numeric zero is "
            "retained as a published zero."
        )
        st.write(
            "No new totals, severity measures, changes, rankings, compliance "
            "conclusions, or operational recommendations are calculated."
        )

    with st.expander("Source lineage"):
        lineage = data.get("lineage") or {}
        if lineage:
            st.write(f"Bronze snapshot: {lineage.get('bronze_snapshot_id', 'Not available')}")
            st.write(f"Bronze page: {lineage.get('bronze_page_file', 'Not available')}")
            st.write(f"Bronze record index: {lineage.get('bronze_record_index', 'Not available')}")
        else:
            st.caption("Bronze snapshot lineage is not available in this database.")
        source_hash = data.get("source_record_sha256")
        if source_hash:
            st.caption("Source record SHA-256")
            st.code(source_hash)

    st.caption(
        "Public facility-level CMS source data for human review. This summary is "
        "not a current compliance determination and does not replace review of "
        "official inspection or citation records."
    )


if __name__ == "__main__":
    main()
