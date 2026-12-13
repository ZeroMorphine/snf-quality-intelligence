from __future__ import annotations

import csv
import hashlib
import importlib
import importlib.util
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import URLError

import pytest

from snf_quality_intelligence import cms_state_us_averages as source

MODULE = "snf_quality_intelligence.cms_state_us_averages"
DATASET_ID = "xcdc-v8bm"
CSV_URL = "https://data.cms.gov/example/state-us-averages.csv"
DICTIONARY_URL = (
    "https://data.cms.gov/provider-data/sites/default/files/"
    "data_dictionaries/nursing_home/NH_Data_Dictionary.pdf"
)
RETRIEVED_AT = datetime(2026, 12, 12, 12, 30, 15, 123456, tzinfo=UTC)


def _module():
    assert importlib.util.find_spec(MODULE) is not None, (
        f"{MODULE} must provide the authorized State US Averages acquisition API"
    )
    return importlib.import_module(MODULE)


class FakeResponse:
    def __init__(self, content: bytes, status: int = 200) -> None:
        self.content = content
        self.status = status

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *_args) -> None:
        return None

    def read(self) -> bytes:
        return self.content


def _metadata() -> dict:
    return {
        "identifier": DATASET_ID,
        "title": "State US Averages",
        "released": "2026-10-28",
        "modified": "2026-10-01",
        "issued": "2026-09-01",
        "plannedUpdate": "2026-12-02",
        "distribution": [
            {
                "title": "State US Averages CSV",
                "mediaType": "text/csv",
                "downloadURL": CSV_URL,
                "format": "CSV",
            }
        ],
    }


def test_module_exposes_source_specific_acquisition_api() -> None:
    module = _module()

    assert callable(module.resolve_csv_distribution)
    assert callable(module.acquire_state_us_averages)
    assert issubclass(module.CMSStateAveragesError, RuntimeError)


def test_resolves_the_exact_csv_distribution_from_metadata() -> None:
    module = _module()

    assert module.resolve_csv_distribution(_metadata()) == (CSV_URL, "text/csv")


def test_acquires_cms_wrapped_distribution_data(tmp_path: Path) -> None:
    module = _module()
    metadata = _metadata()
    metadata["distribution"] = [
        {
            "identifier": "cc38022c-436d-5025-8823-1ebc49b7eb8c",
            "data": {
                "@type": "dcat:Distribution",
                "mediaType": "text/csv",
                "downloadURL": CSV_URL,
                "describedBy": DICTIONARY_URL,
                "describedByType": "application/pdf",
            },
        }
    ]
    metadata_bytes = json.dumps(metadata, separators=(",", ":")).encode()
    csv_bytes = b"State or Nation,Quality Measure,Processing Date\\nWI,3.1,2026-10-01\\n"
    pdf_bytes = b"%PDF-1.7\\nfixture dictionary bytes\\n"
    responses = [metadata_bytes, csv_bytes, pdf_bytes]
    requested_urls: list[str] = []

    def opener(request, timeout):
        assert timeout > 0
        requested_urls.append(request.full_url)
        return FakeResponse(responses.pop(0))

    output = module.acquire_state_us_averages(
        tmp_path / "external",
        opener=opener,
        clock=lambda: RETRIEVED_AT,
    )

    manifest = json.loads((output / "manifest.json").read_text())
    assert requested_urls == [module.METADATA_URL, CSV_URL, DICTIONARY_URL]
    assert (output / "metadata.json").read_bytes() == metadata_bytes
    assert (output / "state_us_averages.csv").read_bytes() == csv_bytes
    assert manifest["resource_url"] == CSV_URL
    assert manifest["distribution"]["media_type"] == "text/csv"


def test_rejects_metadata_for_another_dataset() -> None:
    module = _module()
    metadata = _metadata()
    metadata["identifier"] = "other-dataset"

    with pytest.raises(module.CMSStateAveragesError, match="identifier"):
        module.resolve_csv_distribution(metadata)


def test_rejects_metadata_without_a_csv_distribution() -> None:
    module = _module()
    metadata = _metadata()
    metadata["distribution"] = [
        {
            "mediaType": "application/zip",
            "downloadURL": "https://data.cms.gov/example/data.zip",
        }
    ]

    with pytest.raises(module.CMSStateAveragesError, match="CSV"):
        module.resolve_csv_distribution(metadata)


def test_rejects_ambiguous_csv_distributions() -> None:
    module = _module()
    metadata = _metadata()
    metadata["distribution"].append(
        {
            "mediaType": "text/csv",
            "downloadURL": "https://data.cms.gov/example/other.csv",
        }
    )

    with pytest.raises(module.CMSStateAveragesError, match="exactly one"):
        module.resolve_csv_distribution(metadata)


def test_acquires_exact_source_bytes_and_records_provenance(tmp_path: Path) -> None:
    module = _module()
    metadata_bytes = json.dumps(_metadata(), separators=(",", ":")).encode()
    csv_bytes = b"State or Nation,Quality Measure,Processing Date\nWI,3.1,2026-10-01\n"
    pdf_bytes = b"%PDF-1.7\nfixture dictionary bytes\n"
    responses = [metadata_bytes, csv_bytes, pdf_bytes]
    requested_urls: list[str] = []

    def opener(request, timeout):
        assert timeout > 0
        requested_urls.append(request.full_url)
        return FakeResponse(responses.pop(0))

    output = module.acquire_state_us_averages(
        tmp_path / "external",
        opener=opener,
        clock=lambda: RETRIEVED_AT,
    )

    assert requested_urls == [
        "https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/"
        "xcdc-v8bm?show-reference-ids",
        CSV_URL,
        DICTIONARY_URL,
    ]
    assert (output / "metadata.json").read_bytes() == metadata_bytes
    assert (output / "state_us_averages.csv").read_bytes() == csv_bytes
    assert (output / "nursing_home_data_dictionary.pdf").read_bytes() == pdf_bytes

    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["dataset_id"] == DATASET_ID
    assert manifest["dataset_title"] == "State US Averages"
    assert manifest["retrieved_at_utc"] == RETRIEVED_AT.isoformat()
    assert manifest["resource_url"] == CSV_URL
    assert manifest["dictionary_url"] == DICTIONARY_URL
    assert manifest["distribution"]["title"] == "State US Averages CSV"
    assert "Table 3 page 13 footer identifies June 2026" in manifest[
        "dictionary_version_note"
    ]
    assert manifest["files"]["metadata.json"]["byte_size"] == len(metadata_bytes)
    assert manifest["files"]["metadata.json"]["sha256"] == hashlib.sha256(
        metadata_bytes
    ).hexdigest()
    assert manifest["files"]["state_us_averages.csv"]["sha256"] == hashlib.sha256(
        csv_bytes
    ).hexdigest()
    assert manifest["files"]["nursing_home_data_dictionary.pdf"]["sha256"] == hashlib.sha256(
        pdf_bytes
    ).hexdigest()


def test_refuses_to_overwrite_a_timestamped_capture(tmp_path: Path) -> None:
    module = _module()
    output_root = tmp_path / "external"
    run_id = RETRIEVED_AT.strftime("%Y%m%dT%H%M%S.%fZ")
    existing = output_root / run_id
    existing.mkdir(parents=True)
    marker = existing / "preserve.txt"
    marker.write_text("do not overwrite")

    with pytest.raises(FileExistsError):
        module.acquire_state_us_averages(
            output_root,
            opener=lambda *_args, **_kwargs: pytest.fail("network must not be called"),
            clock=lambda: RETRIEVED_AT,
        )

    assert marker.read_text() == "do not overwrite"


def test_http_failure_does_not_publish_a_partial_capture(tmp_path: Path) -> None:
    module = _module()
    output_root = tmp_path / "external"

    def opener(*_args, **_kwargs):
        raise URLError("offline")

    with pytest.raises(module.CMSStateAveragesError, match="metadata"):
        module.acquire_state_us_averages(
            output_root,
            opener=opener,
            clock=lambda: RETRIEVED_AT,
        )

    assert list(output_root.iterdir()) == []


def test_invalid_metadata_encoding_does_not_publish_a_partial_capture(
    tmp_path: Path,
) -> None:
    module = _module()
    output_root = tmp_path / "external"

    with pytest.raises(module.CMSStateAveragesError, match="UTF-8 JSON"):
        module.acquire_state_us_averages(
            output_root,
            opener=lambda *_args, **_kwargs: FakeResponse(bytes([255, 254])),
            clock=lambda: RETRIEVED_AT,
        )

    assert list(output_root.iterdir()) == []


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
