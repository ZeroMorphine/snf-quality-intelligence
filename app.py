"""Local Streamlit Executive Overview for the target SNF."""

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
    page_header("Executive overview")

    database_path = os.environ.get("SNF_QUALITY_DATABASE", "").strip()
    if not database_path:
        st.title("Executive overview")
        st.error(
            "Set SNF_QUALITY_DATABASE to the path of the accepted "
            "TASK-0014 snf_quality_trends.duckdb file."
        )
        st.info(
            "Facility results are unavailable. For a separate synthetic demonstration, "
            "open Briefing Evaluation in the sidebar with a local scorecard configured."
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
        st.title("Executive overview")
        st.error(f"Dashboard data unavailable: {exc}")
        return

    provider = data["provider"]
    ratings = provider["ratings"]
    source_counts = data["source_counts"]
    trend = data["trend_counts"]
    benchmarks = data["benchmark_counts"]
    limitations = data["limitations"]
    run = data["run_metadata"]

    st.title(_display(provider["name"]))
    st.caption(
        f"{_display(provider['address'])} · {_display(provider['city'])}, "
        f"{_display(provider['state'])} {_display(provider['postal_code'])} · "
        f"CCN {provider['ccn']} · {_display(provider['certified_bed_count'])} certified beds"
    )

    st.subheader("CMS star ratings")
    st.caption("Read each rating separately. No combined facility risk score is calculated.")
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

    st.divider()
    st.subheader("Source and history coverage")
    coverage_columns = st.columns(4)
    for column, label, value in zip(
        coverage_columns,
        (
            "MDS source records",
            "Medicare claims source records",
            "Publication versions",
            "Canonical observations",
        ),
        (
            source_counts["mds"],
            source_counts["claims"],
            trend["version_count"],
            trend["observation_count"],
        ),
        strict=True,
    ):
        column.metric(label, f"{value:,}")

    grain_labels = {
        "mds_quarter": "MDS quarter",
        "mds_four_quarter_window": "MDS four-quarter window",
        "mds_annual_period": "MDS annual period",
        "claims_reporting_period": "Medicare claims reporting period",
    }
    grain_rows = [
        {
            "Observation grain": grain_labels[key],
            "Canonical observations": trend["grain_counts"].get(key, 0),
        }
        for key in grain_labels
    ]
    st.bar_chart(
        grain_rows,
        x="Observation grain",
        y="Canonical observations",
        horizontal=True,
        height=230,
    )
    with st.expander("Exact observation counts by reporting period type"):
        st.dataframe(grain_rows, hide_index=True, width="stretch")
    st.caption(
        "Publication versions preserve source lineage; they are not counted as "
        "independent reporting observations."
    )

    st.divider()
    st.subheader("Benchmark context")
    benchmark_columns = st.columns(3)
    for column, label, key in zip(
        benchmark_columns,
        ("Context-only mappings", "Suppressed mappings", "Comparable mappings"),
        ("context_only", "suppressed", "comparable"),
        strict=True,
    ):
        column.metric(label, f"{benchmarks.get(key, 0):,}")
    if benchmarks.get("comparable", 0) == 0:
        st.info(
            "No measure mappings are currently approved as comparable. "
            "No facility-versus-Wisconsin or facility-versus-U.S. benchmark "
            "deltas or rankings are displayed."
        )

    st.divider()
    st.subheader("Data limitations and integrity")
    if limitations["claims_observations_with_overlaps"]:
        st.warning(
            f"{limitations['claims_observations_with_overlaps']} claims reporting-period "
            f"observations have overlapping windows "
            f"({limitations['claims_overlap_references']} overlap references). "
            "These periods are not independent; no claims period delta is calculated."
        )
    if limitations["annual_quarter_unavailable_versions"]:
        st.warning(
            f"{limitations['annual_quarter_unavailable_versions']} annual MDS versions "
            "carry footnote 28. Their quarterly values are unavailable; no synthetic "
            "quarter observations are created."
        )
    if limitations["mds_boundary_crossings"]:
        st.info(
            f"{limitations['mds_boundary_crossings']} MDS source versions cross a "
            "documented specification boundary. Quarterly arithmetic does not bridge "
            "those boundaries."
        )

    non_resolved = trend["observation_count"] - trend["resolution_status_counts"].get(
        "resolved", 0
    )
    integrity_columns = st.columns(3)
    integrity_columns[0].metric("Unresolved observations", f"{non_resolved:,}")
    integrity_columns[1].metric(
        "Cross-publication conflicts", f"{limitations['cross_publication_conflicts']:,}"
    )
    integrity_columns[2].metric(
        "Ambiguous duplicates", f"{limitations['ambiguous_duplicates']:,}"
    )
    if limitations["cross_publication_conflicts"] or limitations["ambiguous_duplicates"]:
        st.error(
            "Conflicting or ambiguous observations exist. Review the source-linked "
            "measure history before interpreting affected records."
        )

    st.subheader("Source processing dates")
    processing_rows = [
        {
            "Source": "Provider Information",
            "Processing date": _display(data["source_processing_dates"]["provider"]),
        },
        {
            "Source": "MDS Quality Measures",
            "Processing date": _display(data["source_processing_dates"]["mds"]),
        },
        {
            "Source": "Medicare Claims Quality Measures",
            "Processing date": _display(data["source_processing_dates"]["claims"]),
        },
    ]
    st.dataframe(processing_rows, hide_index=True, width="stretch")

    with st.expander("Data provenance and validation"):
        st.write(f"Trend run: {run['run_id']}")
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
        "Facility-level public CMS data for human review. Ratings are shown separately; "
        "no aggregate facility risk score, causal or compliance conclusion, deterioration "
        "label, or forecast is calculated."
    )


if __name__ == "__main__":
    main()
