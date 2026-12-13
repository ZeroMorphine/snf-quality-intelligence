import sys
from pathlib import Path
from types import ModuleType

import pytest
from streamlit.testing.v1 import AppTest

PAGE_PATH = Path(__file__).resolve().parents[2] / "pages" / "5_Measure_Readiness.py"
AUDIT_MODULE = "snf_quality_intelligence.measure_coverage_audit"

MDS_CODES = (
    "401",
    "404",
    "406",
    "407",
    "408",
    "409",
    "410",
    "415",
    "430",
    "434",
    "451",
    "452",
    "454",
    "472",
    "479",
    "480",
    "481",
)
CLAIMS_CODES = ("521", "522", "551", "552")


def _measure(family: str, code: str, *, empty: bool = False) -> dict:
    resident_type = (
        {"521": "Short Stay", "522": "Short Stay", "551": "Long Stay", "552": "Long Stay"}[code]
        if family == "claims"
        else ("Long Stay" if code not in {"430", "434"} else "Short Stay")
    )
    grains = (
        {}
        if empty
        else (
            {"claims_reporting_period": 3}
            if family == "claims"
            else (
                {"mds_annual_period": 2}
                if code in {"454", "472"}
                else {
                    "mds_quarter": 6,
                    "mds_four_quarter_window": 3,
                }
            )
        )
    )
    has_quarters = family == "mds" and code not in {"454", "472"} and not empty
    return {
        "source_family": family,
        "measure_code": code,
        "measure_label": f"Measure {code}",
        "resident_type": resident_type,
        "observation_summary": {
            "total": sum(grains.values()),
            "by_grain": grains,
        },
        "quarter_trajectory": {
            "displayable_points": 6 if has_quarters else 0,
            "connected_segments": 1 if has_quarters else 0,
            "longest_consecutive_points": 6 if has_quarters else 0,
            "specification_segments": 1 if has_quarters else 0,
            "risk_adjustment_segments": (
                1 if has_quarters and code in {"406", "451", "479", "480"} else 0
            ),
            "risk_adjustment_boundary_observations": 0,
            "first_displayable_quarter": "2025Q1" if has_quarters else None,
            "latest_displayable_quarter": "2026Q2" if has_quarters else None,
            "display_state": (
                "consecutive_quarter_segments_available"
                if has_quarters
                else "no_displayable_points"
            ),
        },
        "forecast_disposition": (
            "suppressed" if code in {"409", "410", "472", "481"} else "descriptive_only"
        ),
        "direction_status": "approved",
        "meaningful_change_threshold": {"status": "owner_review_required", "value": None},
        "history_requirement": {
            "status": "owner_review_required",
            "minimum_independent_periods": None,
        },
        "chronological_validation": {"status": "not_started"},
    }


def _report(*, unmapped: bool = False) -> dict:
    measures = [_measure("mds", code) for code in MDS_CODES]
    measures.extend(
        _measure("claims", code, empty=(code == "552")) for code in CLAIMS_CODES
    )
    return {
        "audit_status": "passed",
        "database": {"unchanged": True},
        "source_run": {"run_id": "test-run"},
        "summary": {
            "policy_measure_count": 21,
            "measures_with_displayable_quarter_points": 15,
            "connected_quarter_segments": 15,
            "forecast_eligible_count": 0,
            "unmapped_observation_keys": (
                [{"source_family": "claims", "measure_code": "552", "resident_type": "Long Stay"}]
                if unmapped
                else []
            ),
        },
        "measures": measures,
        "specification_timeline": [
            {
                "event_type": "specification_boundary",
                "measure_code": "401",
                "effective_date": "2026-01-01",
                "before": {"reference": "N028.03", "version": "V16"},
                "after": {"reference": "N028.04", "version": "V18"},
                "description": "Retain V16 and V18 segments separately.",
                "source": "config/measure_specification_boundaries.json",
            },
            {
                "event_type": "scheduled_risk_adjustment_update",
                "measure_code": "406",
                "effective_date": "2027-01-01",
                "description": (
                    "CMS V19 catheter recalibration; keep pre/post quarterly "
                    "runs separate."
                ),
                "source": "config/measure_deterioration_policy.json",
            },
            {
                "event_type": "measure_lifecycle",
                "measure_code": "410",
                "effective_date": "2026-01-01",
                "status": "scheduled_hybrid_respecification",
                "description": "Do not carry legacy series into the hybrid measure.",
                "source": "config/measure_deterioration_policy.json",
            },
        ],
    }


def _install_audit(
    monkeypatch,
    report: dict | None = None,
    *,
    error: Exception | None = None,
) -> list:
    calls = []
    module = ModuleType(AUDIT_MODULE)

    def audit(database_path: str) -> dict:
        calls.append(database_path)
        if error is not None:
            raise error
        return report if report is not None else _report()

    module.audit_measure_coverage = audit
    monkeypatch.setitem(sys.modules, AUDIT_MODULE, module)
    return calls


def _render_page() -> AppTest:
    if not PAGE_PATH.is_file():
        pytest.fail("Measure Readiness page has not been implemented")
    return AppTest.from_file(PAGE_PATH).run()


def test_requires_explicit_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("SNF_QUALITY_DATABASE", raising=False)
    calls = _install_audit(monkeypatch)

    app = _render_page()

    assert not app.exception
    assert any("SNF_QUALITY_DATABASE" in item.value for item in app.error)
    assert calls == []


def test_renders_all_policy_rows_and_summary_metrics(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    calls = _install_audit(monkeypatch)

    app = _render_page()

    assert not app.exception
    assert calls == ["/tmp/accepted-trends.duckdb"]
    assert app.title[0].value == "Measure Readiness"
    metrics = {item.label: item.value for item in app.metric}
    assert metrics == {
        "Measures in scope": "21",
        "Measures with quarterly results": "15",
        "Continuous quarterly segments": "15",
        "Measures approved for forecasting": "0",
    }
    leadership = app.dataframe[0].value
    assert len(leadership) == 21
    assert {
        "Measure code",
        "Measure",
        "Resident group",
        "History available",
        "Quarterly display",
        "Forecast use",
    } <= set(leadership.columns)
    matrix = app.dataframe[1].value
    assert len(matrix) == 21
    assert "552" in set(matrix["Measure code"])
    empty_row = matrix.loc[matrix["Measure code"] == "552"].iloc[0]
    assert empty_row["Published results (all periods)"] == 0
    assert empty_row["Claims reporting periods"] == 0


def test_keeps_native_observation_grains_and_policy_gates_separate(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_audit(monkeypatch)

    app = _render_page()

    assert not app.exception
    matrix = app.dataframe[1].value
    assert {
        "MDS quarterly results",
        "Rolling 4-quarter results",
        "Annual MDS results",
        "Claims reporting periods",
        "Quarterly display status",
        "Forecast use",
        "Direction approval",
        "Meaningful-change threshold",
        "Minimum history rule",
        "Time-ordered forecast testing",
        "Risk-adjustment segments",
        "Quarters crossing recalibration date",
    } <= set(matrix.columns)
    row = matrix.loc[matrix["Measure code"] == "401"].iloc[0]
    assert row["MDS quarterly results"] == 6
    assert row["Rolling 4-quarter results"] == 3
    assert row["Annual MDS results"] == 0
    assert row["Claims reporting periods"] == 0
    assert row["Forecast use"] == "Descriptive only"
    assert row["Direction approval"] == "Owner approved"
    assert row["Meaningful-change threshold"] == "Owner review needed"
    assert row["Minimum history rule"] == "Owner review needed"
    assert row["Time-ordered forecast testing"] == "Not started"
    catheter = matrix.loc[matrix["Measure code"] == "406"].iloc[0]
    assert catheter["Definition-consistent segments"] == 1
    assert catheter["Risk-adjustment segments"] == 1
    assert catheter["Quarters crossing recalibration date"] == 0
    assert any(
        "no measures are approved for forecasting" in item.value.lower()
        and "source-score directions are owner-approved" in item.value.lower()
        for item in app.info
    )


def test_renders_specification_lifecycle_and_risk_adjustment_events(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_audit(monkeypatch)

    app = _render_page()

    assert not app.exception
    timeline = app.dataframe[2].value
    assert len(timeline) == 3
    assert set(timeline["Effective date"]) == {"2026-01-01", "2027-01-01"}
    assert set(timeline["Event"]) == {
        "specification boundary",
        "measure lifecycle",
        "scheduled risk adjustment update",
    }
    assert any(
        "N028.03 (V16) → N028.04 (V18)" == value
        for value in timeline["Definition change"]
    )
    risk_update = timeline.loc[timeline["Measure code"] == "406"].iloc[0]
    assert risk_update["Effective date"] == "2027-01-01"
    assert risk_update["Event"] == "scheduled risk adjustment update"
    assert risk_update["Definition change"] == "—"
    assert "Scheduled — hybrid definition change" in set(timeline["Status"])


def test_leadership_summary_explains_history_and_forecast_gates(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    report = _report()
    split_measure = next(
        item for item in report["measures"] if item["measure_code"] == "401"
    )
    split_measure["quarter_trajectory"].update(
        {
            "connected_segments": 2,
            "longest_consecutive_points": 4,
            "specification_segments": 2,
        }
    )
    _install_audit(monkeypatch, report)

    app = _render_page()

    assert not app.exception
    leadership = app.dataframe[0].value
    row = leadership.loc[leadership["Measure code"] == "401"].iloc[0]
    assert row["History available"] == (
        "6 quarterly MDS results; 3 rolling four-quarter windows"
    )
    assert row["Quarterly display"] == (
        "6 quarterly results; 2 continuous runs (2025Q1–2026Q2)"
    )
    assert row["Forecast use"] == "Descriptive only"

    annual_row = leadership.loc[leadership["Measure code"] == "454"].iloc[0]
    assert annual_row["History available"] == "2 annual MDS results"
    assert annual_row["Quarterly display"] == (
        "Annual MDS results only; no quarterly series"
    )

    claims_row = leadership.loc[leadership["Measure code"] == "551"].iloc[0]
    assert claims_row["History available"] == "3 claims reporting periods"
    assert claims_row["Quarterly display"] == (
        "Claims date-range results only; no quarterly series"
    )

    no_history_row = leadership.loc[leadership["Measure code"] == "552"].iloc[0]
    assert no_history_row["History available"] == "No matched published results"
    assert no_history_row["Quarterly display"] == "No quarterly results available"

    suppressed_row = leadership.loc[leadership["Measure code"] == "409"].iloc[0]
    assert suppressed_row["Forecast use"] == "Suppressed"

    assert any("not a performance rating" in item.value.lower() for item in app.info)
    guide = "\\n".join(item.value for item in app.markdown).lower()
    assert "rolling four-quarter windows overlap" in guide
    assert "not independent reporting periods" in guide
    assert "annual results stay annual" in guide
    assert "claims date ranges may overlap" in guide


def test_leadership_summary_handles_isolated_quarterly_points(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    report = _report()
    isolated = next(
        item for item in report["measures"] if item["measure_code"] == "401"
    )
    isolated["observation_summary"]["by_grain"]["mds_quarter"] = 1
    isolated["observation_summary"]["total"] = 4
    isolated["quarter_trajectory"].update(
        {
            "displayable_points": 1,
            "connected_segments": 0,
            "longest_consecutive_points": 1,
            "first_displayable_quarter": "2026Q2",
            "latest_displayable_quarter": "2026Q2",
            "display_state": "single_point_only",
        }
    )
    _install_audit(monkeypatch, report)

    app = _render_page()

    assert not app.exception
    leadership = app.dataframe[0].value
    row = leadership.loc[leadership["Measure code"] == "401"].iloc[0]
    assert row["Quarterly display"] == (
        "1 quarterly result; no continuous run (2026Q2)"
    )


def test_warns_for_unmapped_observation_keys(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    _install_audit(monkeypatch, _report(unmapped=True))

    app = _render_page()

    assert not app.exception
    assert any("claims / 552 / Long Stay" in item.value for item in app.warning)


def test_shows_audit_error_without_traceback(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/invalid.duckdb")
    _install_audit(monkeypatch, error=ValueError("TASK-0014 metadata validation failed"))

    app = _render_page()

    assert not app.exception
    assert any("TASK-0014 metadata validation failed" in item.value for item in app.error)



def test_shows_empty_timeline_explicitly(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    report = _report()
    report["specification_timeline"] = []
    _install_audit(monkeypatch, report)

    app = _render_page()

    assert not app.exception
    assert any("No specification, lifecycle" in item.value for item in app.info)



def test_fails_closed_when_database_hash_changes(monkeypatch) -> None:
    monkeypatch.setenv("SNF_QUALITY_DATABASE", "/tmp/accepted-trends.duckdb")
    report = _report()
    report["database"]["unchanged"] = False
    _install_audit(monkeypatch, report)

    app = _render_page()

    assert not app.exception
    assert any("SHA-256 changed during the audit" in item.value for item in app.error)
    assert app.metric == []
    assert app.dataframe == []
