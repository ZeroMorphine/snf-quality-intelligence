import sys
from pathlib import Path
from types import ModuleType

from streamlit.testing.v1 import AppTest

PAGE_PATH = (
    Path(__file__).resolve().parents[2] / "pages" / "1_Facility_Profile.py"
)


def _overview() -> dict:
    return {
        "provider": {
            "name": "Bethel Home — Miravida Living",
            "address": "225 N Eagle St",
            "city": "Oshkosh",
            "state": "WI",
            "postal_code": "54902",
            "certified_bed_count": "100",
            "ccn": "525554",
            "ratings": {
                "overall": "4",
                "health_inspection": "3",
                "quality_measures": "5",
                "staffing": None,
            },
        },
        "source_counts": {"mds": 17, "claims": 4},
        "source_processing_dates": {
            "provider": "2026-11-01",
            "mds": "2026-11-01",
            "claims": "2026-11-01",
        },
    }


def test_shows_actionable_message_without_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("SNF_QUALITY_DATABASE", raising=False)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("SNF_QUALITY_DATABASE" in item.value for item in app.error)


def test_renders_verified_identity_ratings_and_source_dates(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    module = ModuleType("snf_quality_intelligence.dashboard_data")
    module.load_executive_overview = lambda path: _overview()
    monkeypatch.setitem(sys.modules, "snf_quality_intelligence.dashboard_data", module)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert app.title[0].value == "Facility Profile"
    visible_text = " ".join(
        [item.value for item in app.caption]
        + [item.value for item in app.markdown]
        + [item.value for item in app.subheader]
    )
    assert "Bethel Home — Miravida Living" in visible_text
    assert "225 N Eagle St" in visible_text
    assert "Oshkosh" in visible_text
    metric_values = {metric.label: metric.value for metric in app.metric}
    assert metric_values["Certified beds"] == "100"
    assert metric_values["CMS Certification Number"] == "525554"
    assert metric_values["Overall CMS rating"] == "4 / 5 stars"
    assert metric_values["Health inspection rating"] == "3 / 5 stars"
    assert metric_values["Quality measure rating"] == "5 / 5 stars"
    assert metric_values["Staffing rating"] == "Not available"
    assert metric_values["MDS source records"] == "17"
    assert metric_values["Medicare claims source records"] == "4"
    assert app.dataframe
    assert "2026-11-01" in str(app.dataframe[0].value)


def test_shows_clear_error_for_unavailable_data(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/invalid.duckdb")
    module = ModuleType("snf_quality_intelligence.dashboard_data")

    def fail(path: str) -> None:
        raise ValueError("TASK-0014 run metadata failed validation")

    module.load_executive_overview = fail
    monkeypatch.setitem(sys.modules, "snf_quality_intelligence.dashboard_data", module)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("TASK-0014 run metadata failed validation" in item.value for item in app.error)
