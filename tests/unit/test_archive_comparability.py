from __future__ import annotations

import csv
import hashlib
import io
import zipfile
from pathlib import Path

import pytest

from snf_quality_intelligence.archive_comparability import (
    ArchiveComparisonError,
    compare_archive_vintages,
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

INTERVAL_HEADERS = [
    "Measure Code",
    "Measure Description",
    "Data Collection Period From Date",
    "Data Collection Period Through Date",
    "Measure Date Range",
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
            "Resident type": "Long Stay",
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


def csv_bytes(headers: list[str], rows: list[dict[str, str]]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=headers, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def write_archive(
    path: Path,
    *,
    mds_rows: list[dict[str, str]] | None = None,
    claims_rows: list[dict[str, str]] | None = None,
    intervals: list[dict[str, str]] | None = None,
    mds_headers: list[str] | None = None,
    claims_headers: list[str] | None = None,
) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        if mds_rows is not None:
            archive.writestr(
                "NH_QualityMsr_MDS_test.csv",
                csv_bytes(mds_headers or MDS_HEADERS, mds_rows),
            )
        if claims_rows is not None:
            archive.writestr(
                "NH_QualityMsr_Claims_test.csv",
                csv_bytes(claims_headers or CLAIMS_HEADERS, claims_rows),
            )
        if intervals is not None:
            archive.writestr(
                "qmdc-9999_NH_DataCollectionIntervals_test.csv",
                csv_bytes(INTERVAL_HEADERS, intervals),
            )
    return path


def test_compares_scores_and_footnotes_for_same_reporting_key(tmp_path: Path) -> None:
    june = write_archive(
        tmp_path / "june.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[
            mds_row(
                **{
                    "Q1 Measure Score": "12.0",
                    "Footnote for Q1 Measure Score": "28",
                    "Processing Date": "2026-08-01",
                }
            )
        ],
        claims_rows=[
            claims_row(
                **{
                    "Measure Period": "20250101-20251231",
                    "Processing Date": "2026-08-01",
                }
            )
        ],
    )

    report = compare_archive_vintages(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )

    comparison = next(
        item
        for item in report["comparisons"]
        if item["dataset"] == "mds"
    )
    assert comparison["shared_record_count"] == 1
    assert comparison["changed_record_count"] == 1
    change = comparison["changes"][0]
    assert change["fields"]["Q1 Measure Score"] == {
        "before": "10.0",
        "after": "12.0",
    }
    assert change["fields"]["Footnote for Q1 Measure Score"] == {
        "before": "",
        "after": "28",
    }


def test_different_reporting_periods_are_not_matched_as_revisions(
    tmp_path: Path,
) -> None:
    june = write_archive(
        tmp_path / "june.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[
            mds_row(**{"Measure Period": "2025Q2-2026Q1"})
        ],
        claims_rows=[
            claims_row(**{"Measure Period": "20250101-20251231"})
        ],
    )

    report = compare_archive_vintages(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )

    for comparison in report["comparisons"]:
        assert comparison["shared_record_count"] == 0
        assert comparison["changed_record_count"] == 0


def test_duplicate_measure_keys_are_reported_and_excluded(
    tmp_path: Path,
) -> None:
    june = write_archive(
        tmp_path / "june.zip",
        mds_rows=[mds_row(), mds_row(**{"Q1 Measure Score": "99.0"})],
        claims_rows=[claims_row()],
    )
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row(**{"Measure Period": "20250101-20251231"})],
    )

    report = compare_archive_vintages(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )

    june_summary = report["archives"][0]["datasets"]["mds"]
    assert june_summary["duplicate_key_count"] == 1
    comparison = next(
        item
        for item in report["comparisons"]
        if item["dataset"] == "mds"
    )
    assert comparison["shared_record_count"] == 0
    assert comparison["before_duplicate_key_count"] == 1


def test_rejects_invalid_ccn(tmp_path: Path) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )

    with pytest.raises(ValueError, match="six-character"):
        compare_archive_vintages([("2026-06-24", archive)], ccn="25554")


def test_rejects_missing_required_measure_fields(tmp_path: Path) -> None:
    headers = [header for header in MDS_HEADERS if header != "Resident type"]
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
        mds_headers=headers,
    )

    with pytest.raises(ArchiveComparisonError, match="Resident type"):
        compare_archive_vintages([("2026-06-24", archive)], ccn=CCN)


def test_claims_score_and_footnote_revisions_are_compared(tmp_path: Path) -> None:
    june = write_archive(
        tmp_path / "june.zip",
        claims_rows=[claims_row()],
    )
    august = write_archive(
        tmp_path / "august.zip",
        claims_rows=[
            claims_row(
                **{
                    "Adjusted Score": "0.15",
                    "Observed Score": "15.0",
                    "Expected Score": "12.0",
                    "Footnote for Score": "28",
                    "Processing Date": "2026-08-01",
                }
            )
        ],
    )

    report = compare_archive_vintages(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )
    comparison = next(
        item for item in report["comparisons"] if item["dataset"] == "claims"
    )

    assert comparison["changed_record_count"] == 1
    fields = comparison["changes"][0]["fields"]
    assert fields["Adjusted Score"] == {"before": "0.10", "after": "0.15"}
    assert fields["Observed Score"] == {"before": "12.0", "after": "15.0"}
    assert fields["Expected Score"] == {"before": "11.0", "after": "12.0"}
    assert fields["Footnote for Score"] == {"before": "", "after": "28"}
    assert "Processing Date" not in fields
    assert comparison["processing_date_change_count"] == 1


def test_processing_date_only_change_is_not_a_measure_revision(
    tmp_path: Path,
) -> None:
    june = write_archive(
        tmp_path / "june.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[mds_row(**{"Processing Date": "2026-08-01"})],
        claims_rows=[claims_row(**{"Processing Date": "2026-08-01"})],
    )

    report = compare_archive_vintages(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )
    mds = next(item for item in report["comparisons"] if item["dataset"] == "mds")

    assert mds["shared_record_count"] == 1
    assert mds["changed_record_count"] == 0
    assert mds["unchanged_record_count"] == 1
    assert mds["processing_date_change_count"] == 1


def test_dataset_omitted_from_change_only_archive_is_not_zero_rows(
    tmp_path: Path,
) -> None:
    june = write_archive(
        tmp_path / "june.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[mds_row(**{"Processing Date": "2026-08-01"})],
    )

    report = compare_archive_vintages(
        [("2026-06-24", june), ("2026-08-26", august)], ccn=CCN
    )
    august_claims = report["archives"][1]["datasets"]["claims"]

    assert august_claims["present"] is False
    assert august_claims["row_count"] == 0
    assert not any(item["dataset"] == "claims" for item in report["comparisons"])


def test_measure_summary_reports_missing_scores_and_footnote_states(
    tmp_path: Path,
) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[
            mds_row(
                **{
                    "Q2 Measure Score": "",
                    "Footnote for Q2 Measure Score": "28",
                }
            )
        ],
    )

    report = compare_archive_vintages([("2026-06-24", archive)], ccn=CCN)
    measure = report["archives"][0]["datasets"]["mds"]["measure_summaries"][0]

    assert measure["score_missing_counts"]["Q1 Measure Score"] == 0
    assert measure["score_missing_counts"]["Q2 Measure Score"] == 1
    assert measure["footnote_value_counts"]["Footnote for Q2 Measure Score"] == {
        "28": 1
    }
    assert measure["measure_period"] == "2024Q3-2025Q2"
    assert measure["scores"]["Q1 Measure Score"] == "10.0"
    assert measure["scores"]["Q2 Measure Score"] == ""
    assert measure["footnotes"]["Footnote for Q2 Measure Score"] == "28"


def test_measure_missingness_is_reported_per_reporting_period(tmp_path: Path) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[
            mds_row(
                **{
                    "Measure Period": "2024Q3-2025Q2",
                    "Q1 Measure Score": "",
                    "Footnote for Q1 Measure Score": "28",
                }
            ),
            mds_row(
                **{
                    "Measure Period": "2025Q1-2025Q4",
                    "Q1 Measure Score": "15.0",
                    "Footnote for Q1 Measure Score": "",
                }
            ),
        ],
    )

    report = compare_archive_vintages([("2026-06-24", archive)], ccn=CCN)
    summaries = report["archives"][0]["datasets"]["mds"]["measure_summaries"]

    assert len(summaries) == 2
    by_period = {item["measure_period"]: item for item in summaries}
    assert by_period["2024Q3-2025Q2"]["score_missing_counts"]["Q1 Measure Score"] == 1
    assert by_period["2025Q1-2025Q4"]["score_missing_counts"]["Q1 Measure Score"] == 0


def test_data_collection_intervals_are_matched_to_target_measure_codes(
    tmp_path: Path,
) -> None:
    interval_rows = [
        dict(zip(INTERVAL_HEADERS, [
            "401", "Measure 401", "2024-04-01", "2025-03-31",
            "2024Q2-2025Q1", "2025-06-01",
        ], strict=True)),
        dict(zip(INTERVAL_HEADERS, [
            "521", "Measure 521", "2024-10-01", "2025-09-30",
            "20241001-20250930", "2025-06-01",
        ], strict=True)),
        dict(zip(INTERVAL_HEADERS, [
            "999", "Unrelated measure", "2024-01-01", "2024-12-31",
            "2024", "2025-06-01",
        ], strict=True)),
    ]
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
        intervals=interval_rows,
    )

    report = compare_archive_vintages([("2026-06-24", archive)], ccn=CCN)
    intervals = report["archives"][0]["datasets"]["data_collection_intervals"]

    assert intervals["present"] is True
    assert intervals["source_row_count"] == 3
    assert intervals["matched_measure_codes"] == ["401", "521"]
    assert intervals["unmatched_measure_codes"] == []
    assert len(intervals["matched_rows"]) == 2
    assert intervals["matched_rows"][0]["Data Collection Period From Date"] == "2024-04-01"


def test_absent_data_collection_intervals_are_reported_as_absent(
    tmp_path: Path,
) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )

    report = compare_archive_vintages([("2026-06-24", archive)], ccn=CCN)
    intervals = report["archives"][0]["datasets"]["data_collection_intervals"]

    assert intervals["present"] is False
    assert intervals["matched_rows"] == []



def _read_archive_measure_rows(*args: object, **kwargs: object) -> dict:
    from snf_quality_intelligence.archive_comparability import (
        read_archive_measure_rows,
    )

    return read_archive_measure_rows(*args, **kwargs)


def test_strict_reader_preserves_all_target_occurrences_and_archive_lineage(
    tmp_path: Path,
) -> None:
    august = write_archive(
        tmp_path / "august.zip",
        mds_rows=[mds_row(**{"Processing Date": "2026-08-01"})],
        claims_rows=[claims_row(**{"Processing Date": "2026-08-01"})],
    )
    june_rows = [
        mds_row(),
        mds_row(**{"Q1 Measure Score": "99.0"}),
        mds_row(**{"Measure Code": "404"}),
        mds_row(**{"CMS Certification Number (CCN)": "111111"}),
    ]
    june = write_archive(
        tmp_path / "june.zip",
        mds_rows=june_rows,
        claims_rows=[claims_row()],
    )

    result = _read_archive_measure_rows(
        [("2026-08-26", august), ("2026-06-24", june)],
        ccn=CCN,
    )

    assert result["target_ccn"] == CCN
    assert [item["vintage"] for item in result["archives"]] == [
        "2026-06-24",
        "2026-08-26",
    ]
    june_result = result["archives"][0]
    assert june_result["sha256"] == hashlib.sha256(june.read_bytes()).hexdigest()
    mds = june_result["datasets"]["mds"]
    assert mds["filename"] == "NH_QualityMsr_MDS_test.csv"
    assert mds["row_count"] == 3
    assert [item["source_row_number"] for item in mds["rows"]] == [2, 3, 4]
    assert [item["duplicate_key_status"] for item in mds["rows"]] == [
        "duplicate_key_ambiguous",
        "duplicate_key_ambiguous",
        "unique",
    ]
    assert mds["rows"][0]["natural_key"] == {
        "Measure Code": "401",
        "Resident type": "Long Stay",
        "Measure Period": "2024Q3-2025Q2",
    }
    assert mds["rows"][0]["row"]["Q1 Measure Score"] == "10.0"
    assert mds["rows"][1]["row"]["Q1 Measure Score"] == "99.0"
    assert mds["rows"][2]["row"]["Measure Code"] == "404"
    claims = june_result["datasets"]["claims"]
    assert claims["filename"] == "NH_QualityMsr_Claims_test.csv"
    assert claims["row_count"] == 1
    assert claims["rows"][0]["duplicate_key_status"] == "unique"
    assert claims["rows"][0]["row"]["Adjusted Score"] == "0.10"


@pytest.mark.parametrize("ccn", ["25554", "1234567", "12A456"])
def test_strict_reader_rejects_invalid_ccn(tmp_path: Path, ccn: str) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )

    with pytest.raises(ValueError, match="six-character"):
        _read_archive_measure_rows([("2026-06-24", archive)], ccn=ccn)


def test_strict_reader_rejects_duplicate_vintage_labels(tmp_path: Path) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )

    with pytest.raises(ValueError, match="vintage labels must be unique"):
        _read_archive_measure_rows(
            [("2026-06-24", archive), ("2026-06-24", archive)],
            ccn=CCN,
        )


@pytest.mark.parametrize("missing_dataset", ["mds", "claims"])
def test_strict_reader_rejects_missing_measure_csv(
    tmp_path: Path,
    missing_dataset: str,
) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=None if missing_dataset == "mds" else [mds_row()],
        claims_rows=None if missing_dataset == "claims" else [claims_row()],
    )

    with pytest.raises(ArchiveComparisonError, match=f"missing required {missing_dataset.upper()}"):
        _read_archive_measure_rows([("2026-08-26", archive)], ccn=CCN)


@pytest.mark.parametrize("dataset", ["mds", "claims"])
def test_strict_reader_rejects_ambiguous_measure_csvs(
    tmp_path: Path,
    dataset: str,
) -> None:
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
    )
    with zipfile.ZipFile(archive, "a") as zipped:
        if dataset == "mds":
            zipped.writestr(
                "duplicate/qualitymsr_mds_second.csv",
                csv_bytes(MDS_HEADERS, [mds_row()]),
            )
        else:
            zipped.writestr(
                "duplicate/qualitymsr_claims_second.csv",
                csv_bytes(CLAIMS_HEADERS, [claims_row()]),
            )

    with pytest.raises(ArchiveComparisonError, match="multiple .* quality-measure CSVs"):
        _read_archive_measure_rows([("2026-08-26", archive)], ccn=CCN)


@pytest.mark.parametrize(
    ("dataset", "missing_field"),
    [
        ("mds", "Resident type"),
        ("claims", "Adjusted Score"),
    ],
)
def test_strict_reader_rejects_malformed_required_fields(
    tmp_path: Path,
    dataset: str,
    missing_field: str,
) -> None:
    mds_headers = [field for field in MDS_HEADERS if field != missing_field]
    claims_headers = [field for field in CLAIMS_HEADERS if field != missing_field]
    archive = write_archive(
        tmp_path / "sample.zip",
        mds_rows=[mds_row()],
        claims_rows=[claims_row()],
        mds_headers=mds_headers if dataset == "mds" else None,
        claims_headers=claims_headers if dataset == "claims" else None,
    )

    with pytest.raises(ArchiveComparisonError, match=missing_field):
        _read_archive_measure_rows([("2026-08-26", archive)], ccn=CCN)


def test_strict_reader_rejects_missing_archive_file(tmp_path: Path) -> None:
    with pytest.raises(ArchiveComparisonError, match="Archive file does not exist"):
        _read_archive_measure_rows(
            [("2026-08-26", tmp_path / "missing.zip")],
            ccn=CCN,
        )
