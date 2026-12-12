import sys
from pathlib import Path
from types import ModuleType

import pytest
from streamlit.testing.v1 import AppTest

import snf_quality_intelligence.dashboard_data as dashboard_data
from snf_quality_intelligence.measure_explorer_data import prepare_chart_data

PAGE_PATH = (
    Path(__file__).resolve().parents[2] / "pages" / "2_Quality_Measures.py"
)


def _row(
    family: str,
    code: str,
    description: str,
    resident_type: str,
    grain: str,
    period: str,
    start: str,
    end: str,
    *,
    score: str | None,
    footnote: str = "",
    resolution: str = "resolved",
    value_state: str = "present",
    overlaps: list[str] | None = None,
) -> dict:
    return {
        "source_family": family,
        "ccn": "525554",
        "measure_code": code,
        "measure_description": description,
        "resident_type": resident_type,
        "observation_grain": grain,
        "observation_period_label": period,
        "period_start": start,
        "period_end": end,
        "specification_reference": "CMS specification",
        "specification_version": "2.0",
        "specification_segment": "CMS specification|2.0",
        "specification_boundary_status": "after",
        "resolution_status": resolution,
        "value_state": value_state,
        "occurrence_count": 3,
        "version_ids": ["version-a"],
        "source_vintages": ["2026-06-24"],
        "archive_hashes": ["a" * 64],
        "source_files": ["source.csv"],
        "source_row_numbers": [{"vintage": "2026-06-24", "row_number": 2}],
        "within_publication_duplicate": False,
        "has_cross_publication_conflict": resolution == "cross_publication_conflict",
        "quarter_value_state": "present",
        "canonical_score": score,
        "canonical_footnote": footnote,
        "canonical_adjusted_score": score if family == "claims" else None,
        "canonical_observed_score": "4.1" if family == "claims" else None,
        "canonical_expected_score": "4.5" if family == "claims" else None,
        "overlapping_period_labels": overlaps or [],
    }


def _data() -> dict:
    return {
        "observations": [
            _row(
                "mds", "401", "Long-stay measure example", "Long-Stay",
                "mds_quarter", "2025Q1", "2025-01-01", "2025-03-31",
                score="10.5", footnote="12",
            ),
            _row(
                "mds", "401", "Long-stay measure example", "Long-Stay",
                "mds_quarter", "2025Q3", "2025-07-01", "2025-09-30",
                score="15.5",
            ),
            _row(
                "mds", "401", "Long-stay measure example", "Long-Stay",
                "mds_four_quarter_window", "2024Q1-2024Q4",
                "2024-01-01", "2024-12-31", score="13.0",
            ),
            _row(
                "mds", "454", "Annual measure example", "Long-Stay",
                "mds_annual_period", "2024Q1-2024Q4",
                "2024-01-01", "2024-12-31", score="88", footnote="28",
            ),
            _row(
                "claims", "521", "Claims measure example", "All",
                "claims_reporting_period", "20250101-20251231",
                "2025-01-01", "2025-12-31", score="3.4",
                overlaps=["20250401-20260331"],
            ),
        ],
        "run_metadata": {
            "run_id": "20261212T184652.440074Z",
            "validation_status": "passed",
            "source_tables_unchanged": True,
            "source_database_sha256_before": "a" * 64,
            "source_database_sha256_after": "a" * 64,
        },
    }


def _benchmark_context(
    *,
    status: str = "context_only",
    comparisons: list[dict] | None = None,
) -> dict:
    if comparisons is None and status != "none":
        comparisons = [
            {
                "source_family": "mds",
                "p1_column": "Percentage of long stay residents with measure 401",
                "measure_code": "401",
                "resident_type": "Long Stay",
                "published_measure_period": "2025Q3-2026Q2",
                "unit": "percentage",
                "difference_unit": "percentage_points",
                "specification_reference": "N035.06",
                "specification_version": "V18",
                "temporal_basis": "CMS benchmark period/specification not disclosed.",
                "status": status,
                "rationale": "The CMS benchmark processing date is not a matched measure period.",
                "benchmark_processing_date": "2026-11-01",
                "p0_processing_date": "2026-10-01",
                "facility_value": "10.5" if status in {"context_only", "comparable"} else None,
                "wi_benchmark_value": "8.4" if status in {"context_only", "comparable"} else None,
                "nation_benchmark_value": (
                    "9.1" if status in {"context_only", "comparable"} else None
                ),
                "delta_wi": "2.1" if status == "comparable" else None,
                "delta_nation": "1.4" if status == "comparable" else None,
                "suppression_reason": (
                    "Measure period crosses a specification transition."
                    if status == "suppressed" else None
                ),
            }
        ]
    return {
        "comparisons": comparisons or [],
        "status_counts": {
            "context_only": 1 if status == "context_only" else 0,
            "suppressed": 1 if status == "suppressed" else 0,
            "comparable": 1 if status == "comparable" else 0,
        },
        "run_metadata": {
            "run_id": "benchmark-run-001",
            "source_dataset_id": "xcdc-v8bm",
            "target_ccn": "525554",
            "benchmark_processing_date": "2026-11-01",
            "source_p0_database_sha256": "a" * 64,
            "crosswalk_sha256": "b" * 64,
            "p0_table_invariance_verified": True,
        },
    }


def _install_loader(
    monkeypatch,
    *,
    measure_description: str = "Long-stay measure example",
    benchmark_status: str = "context_only",
    benchmark_comparisons: list[dict] | None = None,
) -> None:
    data = _data()
    for row in data["observations"]:
        if row["measure_code"] == "401":
            row["measure_description"] = measure_description
    explorer_module = ModuleType("snf_quality_intelligence.measure_explorer_data")
    explorer_module.load_measure_explorer = lambda path: data
    explorer_module.prepare_chart_data = prepare_chart_data
    monkeypatch.setitem(
        sys.modules, "snf_quality_intelligence.measure_explorer_data", explorer_module
    )

    monkeypatch.setattr(
        dashboard_data,
        "load_benchmark_context",
        lambda path: _benchmark_context(
            status=benchmark_status, comparisons=benchmark_comparisons
        ),
    )


def test_shows_actionable_message_without_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("SNF_QUALITY_DATABASE", raising=False)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("SNF_QUALITY_DATABASE" in item.value for item in app.error)


def test_renders_available_filters_chart_summary_and_always_visible_table(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert app.title[0].value == "Quality Measures"
    assert {item.label for item in app.selectbox} == {
        "Source",
        "Quality measure",
        "Resident population",
        "Reporting grain",
    }
    assert app.selectbox[0].value == "mds"
    assert app.selectbox[3].value == "mds_quarter"
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["Source observations"] == "2"
    assert metrics["Resolved numeric points"] == "2"
    assert metrics["Retained but not plotted"] == "0"
    assert app.dataframe
    assert "2025Q1" in str(app.dataframe[0].value)
    assert any("Select a chart point" in item.value for item in app.caption)
    table_text = [str(table.value) for table in app.dataframe]
    assert any(
        "Reporting period" in table and "Specification" in table
        and "Source files" not in table
        for table in table_text
    )
    visible_text = " ".join(
        [item.value for item in app.caption]
        + [item.value for item in app.subheader]
        + [item.value for item in app.info]
        + [f"{item.label} {item.value}" for item in app.metric]
    )
    assert "Wisconsin" in visible_text
    assert "U.S." in visible_text
    assert "10.5%" in visible_text
    assert "8.4%" in visible_text
    assert "9.1%" in visible_text
    assert "2025Q3-2026Q2" in visible_text
    assert "2026-11-01" in visible_text
    assert "not a direct comparison" in visible_text.lower()
    assert "no delta" in visible_text.lower()
    assert any("Evidence review" in item.value for item in app.subheader)


@pytest.mark.parametrize(
    "description",
    [
        "Long-stay measure example",
        "Short-stay measure example",
        "Measure example (short-stay)",
    ],
)
def test_displays_concise_measure_name_without_stay_qualifier(
    monkeypatch,
    description: str,
) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch, measure_description=description)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any(item.value.lower() == "measure example" for item in app.subheader)


def test_claims_selection_exposes_overlap_warning(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()
    app.selectbox[0].set_value("claims")
    app.run()

    assert not app.exception
    assert any("overlap" in item.value.lower() for item in app.warning)
    assert app.selectbox[0].value == "claims"


def test_shows_actionable_error_when_loader_rejects_database(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/invalid.duckdb")
    module = ModuleType("snf_quality_intelligence.measure_explorer_data")

    def fail(path: str) -> None:
        raise ValueError("TASK-0014 run metadata failed validation")

    module.load_measure_explorer = fail
    module.prepare_chart_data = prepare_chart_data
    monkeypatch.setitem(sys.modules, "snf_quality_intelligence.measure_explorer_data", module)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("TASK-0014 run metadata failed validation" in item.value for item in app.error)


def test_shows_empty_state_when_facility_has_no_canonical_observations(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/empty-trends.duckdb")
    module = ModuleType("snf_quality_intelligence.measure_explorer_data")
    module.load_measure_explorer = lambda path: {
        "observations": [],
        "run_metadata": {"run_id": "run-empty", "validation_status": "passed"},
    }
    module.prepare_chart_data = prepare_chart_data
    monkeypatch.setitem(sys.modules, "snf_quality_intelligence.measure_explorer_data", module)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("No canonical observations" in item.value for item in app.info)



def test_suppressed_benchmark_context_never_displays_numeric_values(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch, benchmark_status="suppressed")

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    visible_text = " ".join(
        [item.value for item in app.caption]
        + [item.value for item in app.markdown]
        + [item.value for item in app.info]
        + [item.value for item in app.warning]
    ).lower()
    assert "suppressed" in visible_text
    assert "measure period crosses a specification transition" in visible_text
    assert "8.4" not in visible_text
    assert "9.1" not in visible_text


def test_measure_without_approved_benchmark_mapping_shows_no_mapping_state(
    monkeypatch,
) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    mismatched_population = _benchmark_context()["comparisons"][0]
    mismatched_population["resident_type"] = "Short Stay"
    _install_loader(
        monkeypatch,
        benchmark_status="none",
        benchmark_comparisons=[mismatched_population],
    )

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("No approved Wisconsin or U.S. context mapping" in item.value for item in app.info)


def test_claims_page_shows_separate_source_context_and_overlap_evidence(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()
    app.selectbox[0].set_value("claims")
    app.run()

    assert not app.exception
    assert any("overlap" in item.value.lower() for item in app.warning)
    evidence_copy = " ".join(
        [item.value for item in app.subheader]
        + [item.value for item in app.caption]
        + [item.value for item in app.info]
    ).lower()
    assert "reporting period" in evidence_copy
    assert "evidence review" in evidence_copy



def test_comparable_benchmark_mapping_displays_approved_stored_deltas(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch, benchmark_status="comparable")

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    visible_text = " ".join(
        [item.value for item in app.caption]
        + [item.value for item in app.markdown]
        + [item.value for item in app.info]
    )
    assert "Facility minus Wisconsin: 2.1 percentage points" in visible_text
    assert "Facility minus U.S.: 1.4 percentage points" in visible_text
