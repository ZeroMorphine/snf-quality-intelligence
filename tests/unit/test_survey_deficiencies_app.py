import sys
from pathlib import Path
from types import ModuleType

from streamlit.testing.v1 import AppTest

from snf_quality_intelligence.survey_deficiency_data import (
    CYCLE_1_FIELDS,
    CYCLE_2_3_FIELDS,
    SURVEY_DEFICIENCY_FIELDS,
    THREE_YEAR_FIELDS,
)

PAGE_PATH = (
    Path(__file__).resolve().parents[2] / "pages" / "3_Survey_Deficiencies.py"
)


def _summary() -> dict:
    fields = {
        "rating_cycle_1_standard_survey_health_date": {
            "value": "2026-03-18",
            "state": "present",
        },
        "rating_cycle_1_standard_survey_footnote": {
            "value": None,
            "state": "explicit_null",
        },
        "rating_cycle_1_total_number_of_health_deficiencies": {
            "value": "8",
            "state": "present",
        },
        "rating_cycle_1_number_of_standard_health_deficiencies": {
            "value": "5",
            "state": "present",
        },
        "rating_cycle_1_number_of_complaint_health_deficiencies": {
            "value": "3",
            "state": "present",
        },
        "rating_cycle_1_health_deficiency_score": {
            "value": "18.25",
            "state": "present",
        },
        "rating_cycle_1_number_of_health_revisits": {
            "value": "1",
            "state": "present",
        },
        "rating_cycle_1_health_revisit_score": {
            "value": "5",
            "state": "present",
        },
        "rating_cycle_1_total_health_score": {
            "value": "23.25",
            "state": "present",
        },
        "rating_cycle_2_standard_health_survey_date": {
            "value": "2025-05-09",
            "state": "present",
        },
        "rating_cycle_2_standard_survey_footnote": {
            "value": "",
            "state": "blank",
        },
        "rating_cycle_2_3_total_number_of_health_deficiencies": {
            "value": "12",
            "state": "present",
        },
        "rating_cycle_2_number_of_standard_health_deficiencies": {
            "value": "6",
            "state": "present",
        },
        "rating_cycle_2_3_number_of_complaint_health_deficiencies": {
            "value": "4",
            "state": "present",
        },
        "rating_cycle_2_3_health_deficiency_score": {
            "value": "42",
            "state": "present",
        },
        "rating_cycle_2_3_number_of_health_revisits": {
            "value": "2",
            "state": "present",
        },
        "rating_cycle_2_3_health_revisit_score": {
            "value": "10",
            "state": "present",
        },
        "rating_cycle_2_3_total_health_score": {
            "value": "52",
            "state": "present",
        },
        "total_weighted_health_survey_score": {
            "value": "75.25",
            "state": "present",
        },
        "number_of_citations_from_infection_control_inspections": {
            "value": "2",
            "state": "present",
        },
    }
    return {
        "ccn": "525554",
        "provider_name": "Bethel Home — Miravida Living",
        "source_dataset_id": "4pq5-n9py",
        "source_processing_date": "2026-10-01",
        "lineage": {
            "bronze_snapshot_id": "cms-p0-2026-10-01",
            "bronze_page_file": "provider_information/page-0001.json",
            "bronze_record_index": 7,
        },
        "source_record_sha256": "a" * 64,
        "fields": fields,
    }


def _install_loader(monkeypatch, *, data: dict | None = None, error: str | None = None) -> None:
    module = ModuleType("snf_quality_intelligence.survey_deficiency_data")
    module.CYCLE_1_FIELDS = CYCLE_1_FIELDS
    module.CYCLE_2_3_FIELDS = CYCLE_2_3_FIELDS
    module.SURVEY_DEFICIENCY_FIELDS = SURVEY_DEFICIENCY_FIELDS
    module.THREE_YEAR_FIELDS = THREE_YEAR_FIELDS
    if error is not None:
        def fail(path: str, *, ccn: str = "525554") -> dict:
            raise ValueError(error)
        module.load_survey_deficiency_summary = fail
    else:
        module.load_survey_deficiency_summary = lambda path: data or _summary()
    monkeypatch.setitem(
        sys.modules, "snf_quality_intelligence.survey_deficiency_data", module
    )


def test_shows_actionable_message_without_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("SNF_QUALITY_DATABASE", raising=False)
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("SNF_QUALITY_DATABASE" in item.value for item in app.error)


def test_renders_provider_cycle_summary_with_scope_disclosures(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert app.title[0].value == "Survey & Deficiency Summary"
    headings = [item.value for item in app.subheader]
    assert any("Cycle 1" in heading and "12 months" in heading for heading in headings)
    assert any("Cycle 2/3" in heading and "13–36 months" in heading for heading in headings)
    assert any("Three-year summary context" in heading for heading in headings)
    visible_text = " ".join(
        [item.value for item in app.caption]
        + [item.value for item in app.info]
        + [item.value for item in app.warning]
    ).lower()
    assert "citation-level" in visible_text
    assert "cycle 2/3" in visible_text
    assert "processing date" in visible_text
    assert app.dataframe
    assert any(item.label == "Source lineage" for item in app.expander)
    table_text = " ".join(table.value.to_string(index=False) for table in app.dataframe)
    assert "Cycle 2/3 total health deficiencies (combined period)" in table_text
    assert "Infection-control inspection citations (past three years)" in table_text
    assert "23.25" in table_text
    assert "75.25" in table_text


def test_renders_missing_null_blank_and_zero_states_without_coercion(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    data = _summary()
    data["fields"]["rating_cycle_1_standard_survey_health_date"] = {
        "value": None,
        "state": "missing_field",
    }
    data["fields"]["rating_cycle_1_standard_survey_footnote"] = {
        "value": None,
        "state": "explicit_null",
    }
    data["fields"]["rating_cycle_1_total_number_of_health_deficiencies"] = {
        "value": "",
        "state": "blank",
    }
    data["fields"]["rating_cycle_1_number_of_standard_health_deficiencies"] = {
        "value": "0",
        "state": "present",
    }
    _install_loader(monkeypatch, data=data)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    table_text = " ".join(str(table.value) for table in app.dataframe)
    assert "Missing field" in table_text
    assert "Explicit null" in table_text
    assert "Blank" in table_text
    assert "0" in table_text


def test_shows_actionable_error_when_loader_rejects_database(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/invalid.duckdb")
    _install_loader(monkeypatch, error="Provider Information source_attributes is invalid JSON")

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any(
        "source_attributes is invalid JSON" in item.value for item in app.error
    )
