from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import pytest

from snf_quality_intelligence import cms_state_us_averages as source

HEADERS = [
    "State or Nation",
    "Overall Rating",
    "Health Inspection Rating",
    "QM Rating",
    "Staffing Rating",
    "Cycle 1 Total Number of Health Deficiencies",
    "Cycle 1 Total Number of Fire Safety Deficiencies",
    "Cycle 2 Total Number of Health Deficiencies",
    "Cycle 2 Total Number of Fire Safety Deficiencies",
    "Cycle 3 Total Number of Health Deficiencies",
    "Cycle 3 Total Number of Fire Safety Deficiencies",
    "Average Number of Residents per Day",
    "Reported Nurse Aide Staffing Hours per Resident per Day",
    "Reported LPN Staffing Hours per Resident per Day",
    "Reported RN Staffing Hours per Resident per Day",
    "Reported Licensed Staffing Hours per Resident per Day",
    "Reported Total Nurse Staffing Hours per Resident per Day",
    "Total number of nurse staff hours per resident per day on the weekend",
    "Registered Nurse hours per resident per day on the weekend",
    "Reported Physical Therapist Staffing Hours per Resident Per Day",
    "Total nursing staff turnover",
    "Registered Nurse turnover",
    "Number of administrators who have left the nursing home",
    "Nursing Case-Mix Index",
    "Case-Mix RN Staffing Hours per Resident per Day",
    "Case-Mix Total Nurse Staffing Hours per Resident per Day",
    "Case-Mix Weekend Total Nurse Staffing Hours per Resident per Day",
    "Number of Fines",
    "Fine Amount in Dollars",
    "Percentage of long stay residents whose need for help with daily activities has increased",
    "Percentage of long stay residents who lose too much weight",
    "Percentage of long stay residents with a catheter inserted and left in their bladder",
    "Percentage of long stay residents with a urinary tract infection",
    "Percentage of long stay residents who have depressive symptoms",
    "Percentage of long stay residents who were physically restrained",
    "Percentage of long stay residents experiencing one or more falls with major injury",
    "Percentage of long stay residents assessed and appropriately given the pneumococcal vaccine",
    "Percentage of long stay residents who received an antipsychotic medication",
    "Percentage of short stay residents assessed and appropriately given the pneumococcal vaccine",
    "Percentage of short stay residents who newly received an antipsychotic medication",
    "Percentage of long stay residents whose ability to walk independently worsened",
    "Percentage of long stay residents who received an antianxiety or hypnotic medication",
    (
        "Percentage of long stay residents assessed and appropriately given "
        "the seasonal influenza vaccine"
    ),
    (
        "Percentage of short stay residents who were assessed and appropriately "
        "given the seasonal influenza vaccine"
    ),
    "Percentage of long stay residents with pressure ulcers",
    "Percentage of long stay residents with new or worsened bowel or bladder incontinence",
    "Percentage of short stay residents who were rehospitalized after a nursing home admission",
    "Percentage of short stay residents who had an outpatient emergency department visit",
    "Number of hospitalizations per 1000 long-stay resident days",
    "Number of outpatient emergency department visits per 1000 long-stay resident days",
    "Processing Date"
]

GEOGRAPHIES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
    "DC", "AS", "GU", "MP", "PR", "VI",
]


def _validator():
    assert callable(getattr(source, "validate_state_us_averages_snapshot", None)), (
        "validate_state_us_averages_snapshot must validate the immutable "
        "State US Averages capture"
    )
    return source.validate_state_us_averages_snapshot


def _valid_rows() -> list[list[str]]:
    keys = ["WI", "NATION"] + [key for key in GEOGRAPHIES if key != "WI"][:52]
    rows = []
    for key in keys:
        row = [""] * len(HEADERS)
        row[0] = key
        row[-1] = "2026-10-01"
        rows.append(row)
    assert len(rows) == 54
    return rows


def _build_snapshot(
    root: Path,
    *,
    headers: list[str] | None = None,
    rows: list[list[str]] | None = None,
    metadata_id: str = "xcdc-v8bm",
) -> Path:
    root.mkdir(parents=True)
    raw_csv = io.StringIO(newline="")
    writer = csv.writer(raw_csv, lineterminator="\n")
    writer.writerow(headers or HEADERS)
    writer.writerows(rows if rows is not None else _valid_rows())
    csv_bytes = raw_csv.getvalue().encode("utf-8")
    metadata_bytes = json.dumps(
        {"identifier": metadata_id, "title": "State US Averages"},
        separators=(",", ":"),
    ).encode("utf-8")
    pdf_bytes = b"%PDF-1.7\nsynthetic fixture\n"

    files = {
        "state_us_averages.csv": csv_bytes,
        "metadata.json": metadata_bytes,
        "nursing_home_data_dictionary.pdf": pdf_bytes,
    }
    manifest_files = {}
    for filename, content in files.items():
        (root / filename).write_bytes(content)
        media_type = {
            "state_us_averages.csv": "text/csv",
            "metadata.json": "application/json",
            "nursing_home_data_dictionary.pdf": "application/pdf",
        }[filename]
        manifest_files[filename] = {
            "byte_size": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
            "media_type": media_type,
        }

    manifest = {
        "dataset_id": "xcdc-v8bm",
        "dataset_title": "State US Averages",
        "files": manifest_files,
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root


def test_valid_snapshot_reports_expected_shape_geographies_and_date(tmp_path: Path) -> None:
    validate = _validator()
    root = _build_snapshot(tmp_path / "snapshot")
    original_hash = hashlib.sha256((root / "state_us_averages.csv").read_bytes()).hexdigest()

    report = validate(root)

    assert report["status"] == "passed", report["errors"]
    assert report["row_count"] == 54
    assert report["column_count"] == 51
    assert report["geography_row_count"] == 54
    assert report["geography_keys"].count("WI") == 1
    assert report["geography_keys"].count("NATION") == 1
    assert report["processing_dates"] == ["2026-10-01"]
    assert report["ordered_headers"] == HEADERS
    actual_hash = hashlib.sha256(
        (root / "state_us_averages.csv").read_bytes()
    ).hexdigest()
    assert actual_hash == original_hash
    assert (root / "validation.json").is_file()


def test_rejects_header_name_drift(tmp_path: Path) -> None:
    validate = _validator()
    changed = HEADERS.copy()
    changed[1] = "Unexpected Rating Header"
    report = validate(_build_snapshot(tmp_path / "snapshot", headers=changed))

    assert report["status"] == "failed"
    assert any("header" in error.lower() for error in report["errors"])


def test_rejects_duplicate_headers(tmp_path: Path) -> None:
    validate = _validator()
    duplicate = HEADERS.copy()
    duplicate[2] = duplicate[1]
    report = validate(_build_snapshot(tmp_path / "snapshot", headers=duplicate))

    assert report["status"] == "failed"
    assert any("duplicate header" in error.lower() for error in report["errors"])


def test_rejects_rows_with_wrong_number_of_columns(tmp_path: Path) -> None:
    validate = _validator()
    rows = _valid_rows()
    rows[-1] = rows[-1][:-1]
    report = validate(_build_snapshot(tmp_path / "snapshot", rows=rows))

    assert report["status"] == "failed"
    assert any("column count" in error.lower() for error in report["errors"])


def test_rejects_missing_wisconsin_row(tmp_path: Path) -> None:
    validate = _validator()
    rows = _valid_rows()
    rows[0][0] = "WY"
    report = validate(_build_snapshot(tmp_path / "snapshot", rows=rows))

    assert report["status"] == "failed"
    assert any("WI" in error for error in report["errors"])


def test_rejects_missing_national_row(tmp_path: Path) -> None:
    validate = _validator()
    rows = _valid_rows()
    rows[1][0] = "XX"
    report = validate(_build_snapshot(tmp_path / "snapshot", rows=rows))

    assert report["status"] == "failed"
    assert any("NATION" in error for error in report["errors"])


def test_rejects_duplicate_geography_keys(tmp_path: Path) -> None:
    validate = _validator()
    rows = _valid_rows()
    rows[2][0] = "WI"
    report = validate(_build_snapshot(tmp_path / "snapshot", rows=rows))

    assert report["status"] == "failed"
    assert any("duplicate geography" in error.lower() for error in report["errors"])


def test_rejects_inconsistent_processing_dates(tmp_path: Path) -> None:
    validate = _validator()
    rows = _valid_rows()
    rows[1][-1] = "2026-09-01"
    report = validate(_build_snapshot(tmp_path / "snapshot", rows=rows))

    assert report["status"] == "failed"
    assert any("processing date" in error.lower() for error in report["errors"])


def test_rejects_invalid_processing_date(tmp_path: Path) -> None:
    validate = _validator()
    rows = _valid_rows()
    rows[0][-1] = "not-a-date"
    report = validate(_build_snapshot(tmp_path / "snapshot", rows=rows))

    assert report["status"] == "failed"
    assert any("processing date" in error.lower() for error in report["errors"])


def test_rejects_source_metadata_identity_mismatch(tmp_path: Path) -> None:
    validate = _validator()
    report = validate(
        _build_snapshot(tmp_path / "snapshot", metadata_id="not-xcdc-v8bm")
    )

    assert report["status"] == "failed"
    assert any("identifier" in error.lower() for error in report["errors"])


def test_rejects_changed_csv_hash(tmp_path: Path) -> None:
    validate = _validator()
    root = _build_snapshot(tmp_path / "snapshot")
    with (root / "state_us_averages.csv").open("ab") as stream:
        stream.write(b" ")

    report = validate(root)

    assert report["status"] == "failed"
    assert any("sha-256" in error.lower() for error in report["errors"])


def test_rejects_wrong_row_count(tmp_path: Path) -> None:
    validate = _validator()
    report = validate(
        _build_snapshot(tmp_path / "snapshot", rows=_valid_rows()[:-1])
    )

    assert report["status"] == "failed"
    assert any("row count" in error.lower() for error in report["errors"])


def test_rejects_invalid_dictionary_file(tmp_path: Path) -> None:
    validate = _validator()
    root = _build_snapshot(tmp_path / "snapshot")
    (root / "nursing_home_data_dictionary.pdf").write_bytes(b"not a pdf")
    manifest = json.loads((root / "manifest.json").read_text())
    pdf_path = root / "nursing_home_data_dictionary.pdf"
    manifest["files"][pdf_path.name]["byte_size"] = pdf_path.stat().st_size
    manifest["files"][pdf_path.name]["sha256"] = hashlib.sha256(
        pdf_path.read_bytes()
    ).hexdigest()
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    report = validate(root)

    assert report["status"] == "failed"
    assert any("pdf" in error.lower() for error in report["errors"])
