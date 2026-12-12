"""Local-first Streamlit application for SNF Quality Intelligence."""

from __future__ import annotations

import os
from typing import Any

import duckdb
import streamlit as st

from snf_quality_intelligence.dashboard_data import load_executive_overview


def _display(value: Any) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return "Not available"
    return str(value)


def _rating(value: Any) -> str:
    return f"Star: {_display(value)}"


def render_executive_overview() -> None:
    database_path = os.environ.get("SNF_QUALITY_DATABASE", "").strip()
    if not database_path:
        st.title("Executive Overview")
        st.error(
            "Set SNF_QUALITY_DATABASE to the accepted TASK-0014 "
            "snf_quality_trends.duckdb file."
        )
        st.code(
            'export PYTHONPATH="$PWD/src"\n'
            "SNF_QUALITY_DATABASE=../snf-quality-intelligence-data/duckdb/"
            "task-0014-trends/<run-id>/snf_quality_trends.duckdb "
            "uv run streamlit run app.py",
            language="bash",
        )
        return

    try:
        data = load_executive_overview(database_path)
    except (OSError, ValueError, duckdb.Error) as exc:
        st.title("Executive Overview")
        st.error(f"Dashboard data unavailable: {exc}")
        return

    provider = data["provider"]
    ratings = provider["ratings"]
    source_counts = data["source_counts"]
    trend = data["trend_counts"]
    benchmarks = data["benchmark_counts"]
    limitations = data["limitations"]
    run = data["run_metadata"]

    st.title("Executive Overview")
    st.caption(
        f"{_display(provider['name'])} · "
        f"{_display(provider['city'])}, {_display(provider['state'])} · "
        f"CCN {provider['ccn']}"
    )

    identity_columns = st.columns([2, 1, 1])
    identity_columns[0].markdown(f"**{_display(provider['address'])}**")
    identity_columns[0].caption(
        f"{_display(provider['postal_code'])} · Bethel Home — Miravida Living"
    )
    identity_columns[1].metric(
        "Certified beds", _display(provider["certified_bed_count"])
    )
    identity_columns[2].metric("CMS certification number", provider["ccn"])

    st.divider()
    st.subheader("CMS star ratings")
    st.caption("Official CMS ratings are independent measures; no combined rating is calculated.")
    rating_columns = st.columns(4, gap="large")
    rating_labels = (
        "Overall CMS",
        "Health inspection",
        "Quality measures",
        "Staffing",
    )
    rating_keys = ("overall", "health_inspection", "quality_measures", "staffing")
    for column, label, key in zip(
        rating_columns, rating_labels, rating_keys, strict=True
    ):
        column.metric(label, _rating(ratings[key]))

    st.divider()
    st.subheader("Data coverage")
    coverage_columns = st.columns(4, gap="large")
    coverage = (
        ("MDS records", source_counts["mds"]),
        ("Claims records", source_counts["claims"]),
        ("Publication versions", trend["version_count"]),
        ("Canonical observations", trend["observation_count"]),
    )
    for column, (label, value) in zip(coverage_columns, coverage, strict=True):
        column.metric(label, f"{value:,}")

    grain_labels = {
        "mds_quarter": "MDS quarterly",
        "mds_four_quarter_window": "MDS four-quarter",
        "mds_annual_period": "MDS annual",
        "claims_reporting_period": "Claims reporting period",
    }
    grain_rows = [
        {
            "Reporting grain": grain_labels[key],
            "Observations": trend["grain_counts"].get(key, 0),
        }
        for key in grain_labels
    ]
    with st.container(border=True):
        st.subheader("Historical coverage")
        st.bar_chart(
            grain_rows,
            x="Reporting grain",
            y="Observations",
            horizontal=True,
            height=220,
        )
        st.caption(
            "Publication versions preserve source lineage. They are not independent "
            "reporting observations."
        )

    st.divider()
    st.subheader("Wisconsin and U.S. benchmark availability")
    benchmark_columns = st.columns(3, gap="large")
    benchmark_values = (
        ("Context-only mappings", "context_only"),
        ("Suppressed mappings", "suppressed"),
        ("Directly comparable", "comparable"),
    )
    for column, (label, key) in zip(
        benchmark_columns, benchmark_values, strict=True
    ):
        column.metric(label, f"{benchmarks.get(key, 0):,}")

    if benchmarks.get("context_only", 0):
        st.info(
            f"{benchmarks['context_only']} measures retain facility, Wisconsin, and "
            "U.S. source values for context. Their reporting periods/specifications "
            "are not aligned well enough for direct comparison or a calculated delta. "
            "Select a measure on the Quality Measures page to inspect the separate values."
        )
    if benchmarks.get("suppressed", 0):
        st.caption(
            f"{benchmarks['suppressed']} measure mapping is suppressed because its "
            "definition/period cannot be resolved safely."
        )
    if benchmarks.get("comparable", 0) == 0:
        st.caption("No facility-minus-Wisconsin or facility-minus-U.S. differences are approved.")
    st.page_link(
        "pages/2_Quality_Measures.py",
        label="Explore measure history and Wisconsin/U.S. context",
        icon=":material/arrow_forward:",
    )

    st.divider()
    st.subheader("Data integrity and interpretation")
    temporal_columns = st.columns(2, gap="large")
    if limitations["claims_observations_with_overlaps"]:
        temporal_columns[0].warning(
            f"{limitations['claims_observations_with_overlaps']} claims observations "
            f"have overlapping reporting windows "
            f"({limitations['claims_overlap_references']} overlap references). "
            "They are not independent periods; period deltas are not calculated."
        )
    else:
        temporal_columns[0].success("No overlapping claims windows are recorded.")
    if limitations["annual_quarter_unavailable_versions"]:
        temporal_columns[1].warning(
            f"{limitations['annual_quarter_unavailable_versions']} annual MDS versions "
            "carry footnote 28. Quarterly values are unavailable; no quarters are inferred."
        )
    elif limitations["mds_boundary_crossings"]:
        temporal_columns[1].info(
            f"{limitations['mds_boundary_crossings']} MDS source versions cross a "
            "documented specification boundary. Trend lines do not bridge boundaries."
        )
    else:
        temporal_columns[1].caption("No annual-quarter limitation is recorded.")

    integrity_columns = st.columns(3, gap="large")
    non_resolved = trend["observation_count"] - trend["resolution_status_counts"].get(
        "resolved", 0
    )
    integrity_columns[0].metric("Unresolved observations", f"{non_resolved:,}")
    integrity_columns[1].metric(
        "Cross-publication conflicts",
        f"{limitations['cross_publication_conflicts']:,}",
    )
    integrity_columns[2].metric(
        "Ambiguous duplicates", f"{limitations['ambiguous_duplicates']:,}"
    )
    if limitations["cross_publication_conflicts"] or limitations["ambiguous_duplicates"]:
        st.warning(
            "Conflicting or ambiguous records remain in the source history. Review "
            "the affected observations and their lineage before interpretation."
        )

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
    with st.expander("Source dates and provenance"):
        st.dataframe(processing_rows, hide_index=True, width="stretch")
        st.write(f"TASK-0014 trend run: {run['run_id']}")
        st.write(f"Created (UTC): {run['created_at_utc']}")
        st.write(f"Validation status: {run['validation_status']}")
        st.write(f"Source tables unchanged: {run['source_tables_unchanged']}")
        st.write("TASK-0013 source database SHA-256 (before/after)")
        st.code(run["source_database_sha256_before"])
        st.code(run["source_database_sha256_after"])
        st.write("Specification-boundary configuration SHA-256")
        st.code(run["boundary_config_sha256"])
        st.write("Benchmark crosswalk SHA-256")
        st.code(run["crosswalk_sha256"])
        st.write("CMS archive vintages and hashes")
        st.json(run["archive_manifest"])

    st.caption(
        "Public facility-level CMS data for human review. This page does not calculate "
        "a facility risk score, forecast, compliance conclusion, or causal assessment."
    )


def main() -> None:
    pages = [
        st.Page(
            render_executive_overview,
            title="Executive Overview",
            icon=":material/dashboard:",
            default=True,
        ),
        st.Page(
            "pages/1_Facility_Profile.py",
            title="Facility Profile",
            icon=":material/domain:",
        ),
        st.Page(
            "pages/2_Quality_Measures.py",
            title="Quality Measures",
            icon=":material/monitoring:",
        ),
        st.Page(
            "pages/3_Survey_Deficiencies.py",
            title="Survey & Deficiencies",
            icon=":material/fact_check:",
        ),
        st.Page(
            "pages/4_Staffing_Benchmarks.py",
            title="Staffing & Benchmarks",
            icon=":material/groups:",
        ),
    ]
    selected_page = st.navigation(pages, position="top")
    st.set_page_config(
        page_title="SNF Quality Intelligence",
        page_icon=":material/health_and_safety:",
        layout="wide",
    )
    selected_page.run()


if __name__ == "__main__":
    main()
