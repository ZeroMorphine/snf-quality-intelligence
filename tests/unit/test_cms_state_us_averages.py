from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import URLError

import pytest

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
