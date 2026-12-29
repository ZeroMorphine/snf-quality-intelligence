"""Facility Profile page using verified public CMS facility facts."""

from __future__ import annotations

import os
from typing import Any

import duckdb
import streamlit as st

from snf_quality_intelligence.dashboard_data import load_executive_overview
from snf_quality_intelligence.presentation import page_header


def _display(value: Any) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return "Not available"
    return str(value)


def _rating(value: Any) -> str:
    rendered = _display(value)
    return f"{rendered} / 5 stars" if rendered != "Not available" else rendered


def main() -> None:
    page_header("Facility information")

    database_path = os.environ.get("SNF_QUALITY_DATABASE", "").strip()
    if not database_path:
        st.title("Facility Profile")
        st.error(
            "Set SNF_QUALITY_DATABASE to the path of the accepted "
            "TASK-0014 snf_quality_trends.duckdb file."
        )
        st.code(
            "export PYTHONPATH=\"$PWD/src\"\n"
            "SNF_QUALITY_DATABASE=../snf-quality-intelligence-data/duckdb/"
            "task-0014-trends/<run-id>/snf_quality_trends.duckdb "
            "uv run streamlit run app.py",
            language="bash",
        )
        return

    try:
        data = load_executive_overview(database_path)
    except (OSError, ValueError, duckdb.Error) as exc:
        st.title("Facility Profile")
        st.error(f"Facility profile unavailable: {exc}")
        return

    provider = data["provider"]
    ratings = provider["ratings"]

    st.title("Facility Profile")
    st.caption("Verified public CMS provider information")

    with st.container(border=True):
        st.subheader(_display(provider["name"]))
        st.write(
            f"{_display(provider['address'])}, "
            f"{_display(provider['city'])}, {_display(provider['state'])} "
            f"{_display(provider['postal_code'])}"
        )
        identity_columns = st.columns(2)
        identity_columns[0].metric("Certified beds", _display(provider["certified_bed_count"]))
        identity_columns[1].metric("CMS Certification Number", _display(provider["ccn"]))

    st.subheader("CMS star ratings")
    st.caption("Official rating fields are displayed separately; no combined score is calculated.")
    rating_columns = st.columns(4)
    for column, label, key in zip(
        rating_columns,
        (
            "Overall CMS rating",
            "Health inspection rating",
            "Quality measure rating",
            "Staffing rating",
        ),
        ("overall", "health_inspection", "quality_measures", "staffing"),
        strict=True,
    ):
        column.metric(label, _rating(ratings[key]), border=True)

    st.subheader("Public data coverage")
    coverage_columns = st.columns(2)
    coverage_columns[0].metric("MDS source records", f"{data['source_counts']['mds']:,}")
    coverage_columns[1].metric(
        "Medicare claims source records",
        f"{data['source_counts']['claims']:,}",
    )

    st.subheader("Source processing dates")
    processing_rows = [
        {
            "CMS source": "Provider Information",
            "Processing date": _display(data["source_processing_dates"]["provider"]),
        },
        {
            "CMS source": "MDS Quality Measures",
            "Processing date": _display(data["source_processing_dates"]["mds"]),
        },
        {
            "CMS source": "Medicare Claims Quality Measures",
            "Processing date": _display(data["source_processing_dates"]["claims"]),
        },
    ]
    st.dataframe(processing_rows, hide_index=True, width="stretch")
    st.caption(
        "Processing dates describe the selected source records. They are not live facility "
        "operational data or a guarantee that CMS has published a newer release."
    )

    with st.expander("About this profile"):
        st.write(
            "This profile uses verified public facility-level CMS fields from the selected "
            "read-only TASK-0014 database. Provider characteristics not confirmed in the "
            "active source mapping are intentionally omitted."
        )


if __name__ == "__main__":
    main()
