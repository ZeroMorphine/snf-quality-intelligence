import sys
from pathlib import Path
from types import ModuleType

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[2] / "app.py"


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
        "trend_counts": {
            "version_count": 243,
            "observation_count": 151,
            "grain_counts": {
                "mds_quarter": 90,
                "mds_four_quarter_window": 45,
                "mds_annual_period": 4,
                "claims_reporting_period": 12,
            },
            "resolution_status_counts": {"resolved": 151},
        },
        "benchmark_counts": {
            "context_only": 20,
            "suppressed": 1,
            "comparable": 0,
        },
        "limitations": {
            "claims_observations_with_overlaps": 12,
            "claims_overlap_references": 24,
            "annual_quarter_unavailable_versions": 6,
            "mds_boundary_crossings": 10,
            "cross_publication_conflicts": 0,
            "ambiguous_duplicates": 0,
        },
        "source_processing_dates": {
            "provider": "2026-10-01",
            "mds": "2026-10-01",
            "claims": "2026-10-01",
        },
        "run_metadata": {
            "run_id": "20261212T184652.440074Z",
            "created_at_utc": "2026-12-12T18:46:52Z",
            "validation_status": "passed",
            "target_ccn": "525554",
            "source_database_sha256_before": "a" * 64,
            "source_database_sha256_after": "a" * 64,
            "boundary_config_sha256": "b" * 64,
            "crosswalk_sha256": "c" * 64,
            "source_tables_unchanged": True,
            "archive_manifest": [
                {"vintage": "2026-06-24", "archive_sha256": "d" * 64},
                {"vintage": "2026-08-26", "archive_sha256": "e" * 64},
                {"vintage": "2026-10-28", "archive_sha256": "f" * 64},
            ],
        },
    }


def test_shows_actionable_message_without_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("SNF_QUALITY_DATABASE", raising=False)

    app = AppTest.from_file(APP_PATH).run()

    assert not app.exception
    assert any("SNF_QUALITY_DATABASE" in item.value for item in app.error)


def test_renders_executive_overview_from_read_only_data_contract(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    module = ModuleType("snf_quality_intelligence.dashboard_data")
    module.load_executive_overview = lambda path: _overview()
    monkeypatch.setitem(sys.modules, "snf_quality_intelligence.dashboard_data", module)

    app = AppTest.from_file(APP_PATH).run()

    assert not app.exception
    assert app.title[0].value == "Executive Overview"
    metric_labels = {metric.label for metric in app.metric}
    assert {
        "Overall CMS",
        "Health inspection",
        "Quality measures",
        "Staffing",
        "MDS records",
        "Claims records",
        "Publication versions",
        "Canonical observations",
        "Context-only mappings",
        "Suppressed mappings",
        "Directly comparable",
    } <= metric_labels
    metric_values = {metric.label: metric.value for metric in app.metric}
    assert metric_values["Overall CMS"] == "Star: 4"
    assert metric_values["Health inspection"] == "Star: 3"
    assert metric_values["Quality measures"] == "Star: 5"
    assert metric_values["Staffing"] == "Star: Not available"
    visible_warnings = [item.value for item in app.warning]
    assert any("overlapping" in warning.lower() for warning in visible_warnings)
    assert any("footnote 28" in warning.lower() for warning in visible_warnings)
    assert any("independent reporting observations" in item.value.lower() for item in app.caption)
    assert any("not independent" in warning.lower() for warning in visible_warnings)
    assert any("not a guarantee of publication freshness" in item.value.lower() for item in app.caption)
    assert any("Wisconsin and U.S. benchmark availability" in item.value for item in app.subheader)
