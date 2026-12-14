import sys
from pathlib import Path
from types import ModuleType

import pytest
from streamlit.testing.v1 import AppTest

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
                "mds", "401", "Long-stay measure example", "Long Stay",
                "mds_quarter", "2025Q1", "2025-01-01", "2025-03-31",
                score="10.5", footnote="12",
            ),
            _row(
                "mds", "401", "Long-stay measure example", "Long Stay",
                "mds_quarter", "2025Q3", "2025-07-01", "2025-09-30",
                score="15.5",
            ),
            _row(
                "mds", "401", "Long-stay measure example", "Long Stay",
                "mds_four_quarter_window", "2024Q1-2024Q4",
                "2024-01-01", "2024-12-31", score="13.0",
            ),
            _row(
                "mds", "454", "Annual measure example", "Long Stay",
                "mds_annual_period", "2024Q1-2024Q4",
                "2024-01-01", "2024-12-31", score="88", footnote="28",
            ),
            _row(
                "claims", "521", "Claims measure example", "Short Stay",
                "claims_reporting_period", "20250101-20251231",
                "2025-01-01", "2025-12-31", score="3.4",
                overlaps=["20250401-20260331"],
            ),
            _row(
                "mds", "409", "Physical restraints measure example", "Long Stay",
                "mds_quarter", "2025Q2", "2025-04-01", "2025-06-30", score="1.0",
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


def _install_loader(
    monkeypatch,
    *,
    measure_description: str = "Long-stay measure example",
    data: dict | None = None,
) -> None:
    data = data or _data()
    for row in data["observations"]:
        if row["measure_code"] == "401":
            row["measure_description"] = measure_description
    module = ModuleType("snf_quality_intelligence.measure_explorer_data")
    module.load_measure_explorer = lambda path: data
    module.prepare_chart_data = prepare_chart_data
    monkeypatch.setitem(sys.modules, "snf_quality_intelligence.measure_explorer_data", module)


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
        "Source family",
        "Measure",
        "Resident type",
        "Reporting grain",
    }
    assert app.selectbox[0].value == "mds"
    assert app.selectbox[3].value == "mds_quarter"
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["Canonical observations"] == "2"
    assert metrics["Resolved numeric points"] == "2"
    assert metrics["Retained but not plotted"] == "0"
    assert app.dataframe
    assert "2025Q1" in str(app.dataframe[0].value)
    assert any("Select a point" in item.value for item in app.caption)
    assert any(
        "Latest source observation: 2025Q3" in item.value
        and "Resolution: resolved" in item.value
        and "Value state: present" in item.value
        for item in app.caption
    )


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


def test_renders_latest_comparable_directional_interpretation(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    data = _data()
    data["observations"] = [
        _row(
            "mds", "401", "Long-stay measure example", "Long Stay",
            "mds_quarter", "2025Q1", "2025-01-01", "2025-03-31", score="10.25",
        ),
        _row(
            "mds", "401", "Long-stay measure example", "Long Stay",
            "mds_quarter", "2025Q2", "2025-04-01", "2025-06-30", score="11.00",
        ),
    ]
    _install_loader(monkeypatch, data=data)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any(item.value == "Descriptive interpretation" for item in app.subheader)
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["Previous source score"] == "2025Q1: 10.25"
    assert metrics["Latest source score"] == "2025Q2: 11.00"
    assert metrics["Observed change"] == "+0.75 percentage points"
    assert any("owner-approved adverse direction" in item.value for item in app.info)
    assert any("Direction basis:" in item.value for item in app.caption)
    assert any("descriptive only" in item.value.lower() for item in app.caption)


def test_suppressed_measure_keeps_chart_but_withholds_interpretation(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()
    app.selectbox[1].set_value("409")
    app.run()

    assert not app.exception
    assert any("suppressed" in item.value.lower() for item in app.info)
    assert app.dataframe




def test_claims_selection_exposes_overlap_warning(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()
    app.selectbox[0].set_value("claims")
    app.run()

    assert not app.exception
    assert any("overlap" in item.value.lower() for item in app.warning)
    assert any("context only" in item.value.lower() for item in app.info)
    assert any(
        "Latest source observation: 20250101-20251231" in item.value
        for item in app.caption
    )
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
