from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import date
from pathlib import Path

import pytest

from snf_quality_intelligence.measure_trends import (
    build_measure_trend_report,
    main,
    parse_measure_period,
)

CCN = "525554"
MDS_HEADERS = [
    "CMS Certification Number (CCN)",
    "Measure Code",
    "Measure Description",
    "Resident type",
    "Q1 Measure Score",
    "Footnote for Q1 Measure Score",
    "Q2 Measure Score",
    "Footnote for Q2 Measure Score",
    "Q3 Measure Score",
    "Footnote for Q3 Measure Score",
    "Q4 Measure Score",
    "Footnote for Q4 Measure Score",
    "Four Quarter Average Score",
    "Footnote for Four Quarter Average Score",
    "Used in Quality Measure Five Star Rating",
    "Measure Period",
    "Processing Date",
]
CLAIMS_HEADERS = [
    "CMS Certification Number (CCN)",
    "Measure Code",
    "Measure Description",
    "Resident type",
    "Adjusted Score",
    "Observed Score",
    "Expected Score",
    "Footnote for Score",
    "Used in Quality Measure Five Star Rating",
    "Measure Period",
    "Processing Date",
]


def mds_row(**overrides: str) -> dict[str, str]:
    row = dict.fromkeys(MDS_HEADERS, "")
    row.update(
        {
            "CMS Certification Number (CCN)": CCN,
            "Measure Code": "401",
            "Measure Description": "Example MDS measure",
            "Resident type": "Long Stay",
            "Q1 Measure Score": "10.0",
            "Q2 Measure Score": "11.0",
            "Q3 Measure Score": "12.0",
            "Q4 Measure Score": "13.0",
            "Four Quarter Average Score": "11.5",
            "Used in Quality Measure Five Star Rating": "Y",
            "Measure Period": "2024Q3-2025Q2",
            "Processing Date": "2026-06-01",
        }
    )
    row.update(overrides)
    return row


def claims_row(**overrides: str) -> dict[str, str]:
    row = dict.fromkeys(CLAIMS_HEADERS, "")
    row.update(
        {
            "CMS Certification Number (CCN)": CCN,
            "Measure Code": "521",
            "Measure Description": "Example claims measure",
            "Resident type": "Short Stay",
            "Adjusted Score": "0.10",
            "Observed Score": "12.0",
            "Expected Score": "11.0",
            "Used in Quality Measure Five Star Rating": "Y",
            "Measure Period": "20241001-20250930",
            "Processing Date": "2026-06-01",
        }
    )
    row.update(overrides)
    return row


def _csv_text(headers: list[str], rows: list[dict[str, str]]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=headers)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def write_archive(
    path: Path,
    *,
    mds_rows: list[dict[str, str]] | None = None,
    claims_rows: list[dict[str, str]] | None = None,
) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        if mds_rows is not None:
            archive.writestr("NH_QualityMsr_MDS_test.csv", _csv_text(MDS_HEADERS, mds_rows))
        if claims_rows is not None:
            archive.writestr(
                "NH_QualityMsr_Claims_test.csv",
                _csv_text(CLAIMS_HEADERS, claims_rows),
            )
    return path


def _series(report: dict, family: str, code: str = "401") -> dict:
    return next(
        item for item in report["measure_series"][family]
        if item["measure_code"] == code
    )


def test_parses_mds_quarters_and_claims_date_ranges() -> None:
    assert parse_measure_period("mds", "2024Q3-2025Q2") == (
        date(2024, 7, 1),
        date(2025, 6, 30),
    )
    assert parse_measure_period("claims", "20250401-20260331") == (
        date(2025, 4, 1),
        date(2026, 3, 31),
    )


@pytest.mark.parametrize(
    ("family", "period"),
    [
        ("mds", "2024Q5-2025Q2"),
        ("mds", "2025Q2-2024Q3"),
        ("claims", "20250230-20260331"),
        ("claims", "20260401-20260331"),
        ("claims", "20250401-2026033"),
        ("unknown", "2024Q3-2025Q2"),
    ],
)
def test_rejects_invalid_or_unsupported_measure_period(
    family: str, period: str
) -> None:
    with pytest.raises(ValueError):
        parse_measure_period(family, period)


def test_same_period_publications_form_one_stable_observation(
    tmp_path: Path,
) -> None:
    june = write_archive(tmp_path / "june.zip", mds_rows=[mds_row()])
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[mds_row(**{"Processing Date": "2026-08-01"})],
    )

    report = build_measure_trend_report(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )
    series = _series(report, "mds")

    assert series["distinct_period_count"] == 1
    assert series["publication_snapshot_count"] == 2
    assert series["history_status"] == "publication_revisions_only"
    observation = series["observations"][0]
    assert observation["primary_value"] == "11.5"
    assert observation["value_status"] == "stable"
    assert observation["snapshot_content_status"] == "unchanged"
    assert json.loads(json.dumps(report, sort_keys=True))["target_ccn"] == CCN
    assert [item["vintage"] for item in observation["publication_snapshots"]] == [
        "2026-06-24",
        "2026-08-26",
    ]


def test_conflicting_publication_scores_do_not_choose_latest_value(
    tmp_path: Path,
) -> None:
    june = write_archive(tmp_path / "june.zip", mds_rows=[mds_row()])
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[mds_row(**{"Four Quarter Average Score": "12.5"})],
    )

    report = build_measure_trend_report(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )
    observation = _series(report, "mds")["observations"][0]

    assert observation["value_status"] == "publication_revised"
    assert observation["snapshot_content_status"] == "revised"
    assert observation["primary_value"] is None
    assert observation["publication_snapshots"][0]["scores"][
        "Four Quarter Average Score"
    ] == "11.5"
    assert observation["publication_snapshots"][1]["scores"][
        "Four Quarter Average Score"
    ] == "12.5"


def test_overlapping_reporting_windows_are_flagged_and_not_called_independent(
    tmp_path: Path,
) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[
            mds_row(),
            mds_row(**{
                "Measure Period": "2025Q1-2025Q4",
                "Four Quarter Average Score": "12.0",
            }),
        ],
    )

    report = build_measure_trend_report([("2026-06-24", archive)], ccn=CCN)
    series = _series(report, "mds")

    assert series["distinct_period_count"] == 2
    assert series["history_status"] == "overlapping_reporting_windows"
    assert len(series["overlapping_periods"]) == 1
    assert series["observations"][0]["measure_period"] == "2024Q3-2025Q2"
    assert series["overlapping_periods"][0]["overlap_start"] == "2025-01-01"


def test_duplicate_and_missing_period_values_are_suppressed(
    tmp_path: Path,
) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[
            mds_row(),
            mds_row(**{"Four Quarter Average Score": "99.0"}),
            mds_row(**{
                "Measure Code": "404",
                "Measure Period": "2025Q1-2025Q4",
                "Four Quarter Average Score": "",
            }),
        ],
    )

    report = build_measure_trend_report([("2026-06-24", archive)], ccn=CCN)
    ambiguous = _series(report, "mds", "401")["observations"][0]
    missing = _series(report, "mds", "404")["observations"][0]

    assert ambiguous["value_status"] == "ambiguous"
    assert ambiguous["primary_value"] is None
    assert missing["value_status"] == "missing"
    assert missing["primary_value"] is None


def test_claims_and_mds_remain_separate_with_distinct_primary_fields(
    tmp_path: Path,
) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )

    report = build_measure_trend_report([("2026-06-24", archive)], ccn=CCN)

    mds = _series(report, "mds")
    claims = _series(report, "claims", "521")
    assert mds["primary_score_field"] == "Four Quarter Average Score"
    assert claims["primary_score_field"] == "Adjusted Score"
    assert claims["observations"][0]["primary_value"] == "0.10"
    assert len(report["measure_series"]["mds"]) == 1
    assert len(report["measure_series"]["claims"]) == 1


def test_absent_change_only_dataset_does_not_create_a_period_observation(
    tmp_path: Path,
) -> None:
    june = write_archive(tmp_path / "june.zip", claims_rows=[claims_row()])
    august = write_archive(tmp_path / "august.zip", mds_rows=[mds_row()])

    report = build_measure_trend_report(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )

    claims = _series(report, "claims", "521")
    assert claims["distinct_period_count"] == 1
    assert claims["publication_snapshot_count"] == 1
    assert report["archive_inventory"][1]["datasets"]["claims"]["present"] is False



def test_footnote_revision_is_exposed_even_when_primary_score_is_stable(
    tmp_path: Path,
) -> None:
    june = write_archive(tmp_path / "june.zip", mds_rows=[mds_row()])
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[mds_row(**{"Footnote for Q1 Measure Score": "28"})],
    )

    report = build_measure_trend_report(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )
    observation = _series(report, "mds")["observations"][0]

    assert observation["value_status"] == "stable"
    assert observation["snapshot_content_status"] == "revised"
    assert observation["primary_value"] == "11.5"


def test_cli_prints_json_report(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    archive = write_archive(tmp_path / "sample.zip", mds_rows=[mds_row()])

    exit_code = main(["--archive", f"2026-06-24={archive}", "--ccn", CCN])

    assert exit_code == 0
    output = json.loads(capsys.readouterr().out)
    assert output["target_ccn"] == CCN
    assert output["measure_series"]["mds"][0]["observations"][0]["primary_value"] == "11.5"
