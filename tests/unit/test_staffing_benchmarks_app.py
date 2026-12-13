import sys
from pathlib import Path
from types import ModuleType

from streamlit.testing.v1 import AppTest

PAGE_PATH = (
    Path(__file__).resolve().parents[2] / "pages" / "4_Staffing_Benchmarks.py"
)


def _context() -> dict:
    return {
        "ccn": "525554",
        "provider_name": "Bethel Home — Miravida Living",
        "provider_dataset_id": "4pq5-n9py",
        "provider_source_processing_date": "2026-10-01",
        "benchmark_processing_date": "2026-11-01",
        "entries": [
            {
                "key": "staffing_rating",
                "label": "CMS staffing star rating",
                "group": "rating",
                "geography_policy": "WI_AND_NATION",
                "status": "context_only",
                "unit": "CMS star rating (1–5)",
                "facility": {"value": "4", "state": "present"},
                "wisconsin": {"value": "3.4", "state": "present"},
                "national": {"value": "3.0", "state": "present"},
                "rationale": "Separate source values only.",
            },
            {
                "key": "nurse_aide_hours",
                "label": "Nurse aide staffing hours",
                "group": "reported_hours",
                "geography_policy": "WI_AND_NATION",
                "status": "context_only",
                "unit": "Hours per resident per day",
                "facility": {"value": "2.35", "state": "present"},
                "wisconsin": {"value": "2.40", "state": "present"},
                "national": {"value": "2.35", "state": "present"},
                "rationale": "Separate source values only.",
            },
            {
                "key": "rn_hours",
                "label": "RN staffing hours",
                "group": "reported_hours",
                "geography_policy": "NATION_ONLY",
                "status": "context_only",
                "unit": "Hours per resident per day",
                "facility": {"value": "0.69164", "state": "present"},
                "wisconsin": {"value": None, "state": "not_applicable"},
                "national": {"value": "0.69", "state": "present"},
                "rationale": "CMS marks this P1 field as U.S.-only.",
            },
            {
                "key": "total_nurse_turnover",
                "label": "Total nursing staff turnover",
                "group": "turnover",
                "geography_policy": "WI_AND_NATION",
                "status": "context_only",
                "unit": "CMS-reported numeric turnover value",
                "facility": {"value": "45.3", "state": "present"},
                "wisconsin": {"value": "46.0", "state": "present"},
                "national": {"value": "45.3", "state": "present"},
                "rationale": "Separate source values only.",
            },
            {
                "key": "nursing_case_mix_index",
                "label": "Nursing case-mix index",
                "group": "case_mix",
                "geography_policy": "NATION_ONLY",
                "status": "context_only",
                "unit": "CMS-reported case-mix index",
                "facility": {"value": "1.41025", "state": "present"},
                "wisconsin": {"value": None, "state": "not_applicable"},
                "national": {"value": "1.41", "state": "present"},
                "rationale": "U.S.-only field.",
            },
            {
                "key": "nursing_case_mix_index_ratio",
                "label": "Nursing case-mix index ratio",
                "group": "facility_only",
                "geography_policy": "FACILITY_ONLY",
                "status": "facility_only",
                "unit": "CMS-reported ratio",
                "facility": {"value": "0.82631", "state": "present"},
                "wisconsin": {"value": None, "state": "not_applicable"},
                "national": {"value": None, "state": "not_applicable"},
                "rationale": "Facility-only CMS field.",
            },
        ],
        "footnotes": [
            {
                "key": "reported_staffing_footnote",
                "label": "Reported staffing footnote",
                "facility": {"value": "", "state": "blank"},
            },
            {
                "key": "physical_therapist_staffing_footnote",
                "label": "Physical therapist staffing footnote",
                "facility": {"value": "12", "state": "present"},
            },
        ],
        "run_metadata": {
            "run_id": "benchmark-run-001",
            "source_dataset_id": "xcdc-v8bm",
            "target_ccn": "525554",
            "benchmark_processing_date": "2026-11-01",
            "p0_table_invariance_verified": True,
            "source_p0_database_sha256": "a" * 64,
            "source_task13_crosswalk_sha256": "b" * 64,
            "staffing_crosswalk_sha256": "c" * 64,
        },
    }


def _install_loader(monkeypatch, *, error: str | None = None) -> None:
    module = ModuleType("snf_quality_intelligence.staffing_benchmark_data")
    if error is None:
        module.load_staffing_benchmark_context = lambda path: _context()
    else:
        def fail(path: str, *, ccn: str = "525554") -> dict:
            raise ValueError(error)
        module.load_staffing_benchmark_context = fail
    monkeypatch.setitem(
        sys.modules, "snf_quality_intelligence.staffing_benchmark_data", module
    )


def test_shows_actionable_message_without_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("SNF_QUALITY_DATABASE", raising=False)
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any("SNF_QUALITY_DATABASE" in item.value for item in app.error)


def test_renders_separate_facility_wisconsin_and_national_context(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert app.title[0].value == "Staffing & Benchmark Context"
    captions = " ".join(
        [item.value for item in app.caption]
        + [item.value for item in app.info]
    )
    assert "2026-10-01" in captions
    assert "2026-11-01" in captions
    assert "not an aligned comparison" in captions.lower()
    tables = [table.value for table in app.dataframe]
    all_text = " ".join(table.to_string(index=False) for table in tables)
    assert "Nurse aide staffing hours" in all_text
    assert "2.40" in all_text
    assert "45.3" in all_text
    assert "0.82631" in all_text
    assert any("Wisconsin" in table.columns for table in tables)


def test_us_only_fields_are_rendered_without_a_wisconsin_column(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    us_only_table = next(
        table.value
        for table in app.dataframe
        if "U.S. national" in table.value.columns
        and "Wisconsin" not in table.value.columns
    )
    assert "Wisconsin" not in us_only_table.columns
    assert "Facility" in us_only_table.columns
    assert "U.S. national" in us_only_table.columns
    us_only_text = us_only_table.to_string(index=False)
    assert "RN staffing hours" in us_only_text
    assert "0.69" in us_only_text


def test_renders_footnotes_and_no_comparative_claims(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_loader(monkeypatch)

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    tables = [table.value for table in app.dataframe]
    footnote_table = next(
        table for table in tables if "Source footnote" in table.columns
    )
    footnote_text = footnote_table.to_string(index=False)
    assert "Reported staffing footnote" in footnote_text
    assert "Physical therapist staffing footnote" in footnote_text
    visible = " ".join(
        [item.value for item in app.caption]
        + [item.value for item in app.info]
    ).lower()
    assert "no deltas" in visible
    assert "no rankings" in visible


def test_shows_actionable_error_when_loader_rejects_database(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/invalid.duckdb")
    _install_loader(monkeypatch, error="benchmark metadata does not verify P0 table invariance")

    app = AppTest.from_file(PAGE_PATH).run()

    assert not app.exception
    assert any(
        "does not verify P0 table invariance" in item.value for item in app.error
    )
