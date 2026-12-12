from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from snf_quality_intelligence.cms_discovery import P0_DATASETS
from snf_quality_intelligence.cms_ingest import CMSIngestionError, CMSP0Acquirer


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200) -> None:
        self.body = body
        self.status = status

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def json_bytes(value: object) -> bytes:
    return json.dumps(value).encode("utf-8")


def response_sequence(payloads: list[object], urls: list[str]) -> Callable:
    responses = iter(payloads)

    def open_request(request, timeout=0):
        urls.append(request.full_url)
        return FakeResponse(json_bytes(next(responses)))

    return open_request


def complete_payloads(ccn: str = "525554") -> list[object]:
    payloads: list[object] = []
    for source_name, dataset_id, facility_level in P0_DATASETS:
        payloads.append(
            {
                "identifier": dataset_id,
                "title": source_name,
                "released": "2026-10-28",
                "modified": "2026-10-01",
            }
        )
        row = (
            {"cms_certification_number_ccn": ccn, "measure_code": "401"}
            if facility_level
            else {"measure_code": "401", "data_collection_period": "2026"}
        )
        row["processing_date"] = "2026-11-01"
        payloads.append({"count": 1, "results": [row]})
    return payloads


def fixed_clock() -> datetime:
    return datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


def test_acquires_all_p0_sources_with_raw_hashes_and_correct_filtering(
    tmp_path: Path,
) -> None:
    urls: list[str] = []
    acquirer = CMSP0Acquirer(
        opener=response_sequence(complete_payloads(), urls),
        clock=fixed_clock,
    )

    snapshot = acquirer.acquire(tmp_path, page_size=2)

    manifest = json.loads((snapshot / "manifest.json").read_text())
    assert manifest["target_ccn"] == "525554"
    assert manifest["source_count"] == 4
    assert [source["dataset_id"] for source in manifest["sources"]] == [
        dataset_id for _, dataset_id, _ in P0_DATASETS
    ]

    for source, (_, _, facility_level) in zip(
        manifest["sources"], P0_DATASETS, strict=True
    ):
        metadata = snapshot / source["metadata_file"]
        assert hashlib.sha256(metadata.read_bytes()).hexdigest() == source[
            "metadata_sha256"
        ]
        assert source["row_count"] == 1
        assert source["processing_dates"] == ["2026-11-01"]
        assert (source["ccn_filter"] is not None) == facility_level
        page = source["pages"][0]
        raw_page = snapshot / page["file"]
        assert hashlib.sha256(raw_page.read_bytes()).hexdigest() == page["sha256"]
        assert page["byte_size"] == raw_page.stat().st_size

    interval_urls = [
        url for url in urls if "/qmdc-9999/0?" in url
    ]
    assert len(interval_urls) == 1
    assert "conditions%5B0%5D" not in interval_urls[0]
    for dataset_id in ("djen-97ju", "ijh5-nb2v", "4pq5-n9py"):
        matching = next(url for url in urls if f"/{dataset_id}/0?" in url)
        params = parse_qs(urlparse(matching).query)
        assert params["conditions[0][property]"] == ["cms_certification_number_ccn"]
        assert params["conditions[0][value]"] == ["525554"]


def test_rejects_ccn_mismatch_and_publishes_no_partial_snapshot(
    tmp_path: Path,
) -> None:
    payloads = complete_payloads(ccn="000001")
    acquirer = CMSP0Acquirer(
        opener=response_sequence(payloads, []),
        clock=fixed_clock,
    )

    with pytest.raises(CMSIngestionError, match="CCN mismatch"):
        acquirer.acquire(tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_refuses_to_overwrite_existing_snapshot(tmp_path: Path) -> None:
    first = CMSP0Acquirer(
        opener=response_sequence(complete_payloads(), []),
        clock=fixed_clock,
    )
    snapshot = first.acquire(tmp_path)

    second = CMSP0Acquirer(
        opener=response_sequence(complete_payloads(), []),
        clock=fixed_clock,
    )
    with pytest.raises(FileExistsError, match="refusing overwrite"):
        second.acquire(tmp_path)

    assert (snapshot / "manifest.json").is_file()


def test_follows_offsets_until_reported_total_is_retrieved(tmp_path: Path) -> None:
    payloads: list[object] = [
        {"identifier": "djen-97ju", "title": "MDS"},
        {
            "count": 3,
            "results": [
                {"cms_certification_number_ccn": "525554", "measure_code": "401"},
                {"cms_certification_number_ccn": "525554", "measure_code": "404"},
            ],
        },
        {
            "count": 3,
            "results": [
                {"cms_certification_number_ccn": "525554", "measure_code": "406"}
            ],
        },
    ]
    for source_name, dataset_id, facility_level in P0_DATASETS[1:]:
        payloads.append({"identifier": dataset_id, "title": source_name})
        row = (
            {"cms_certification_number_ccn": "525554"}
            if facility_level
            else {"measure_code": "401"}
        )
        payloads.append({"count": 1, "results": [row]})
    urls: list[str] = []
    acquirer = CMSP0Acquirer(
        opener=response_sequence(payloads, urls),
        clock=fixed_clock,
    )

    snapshot = acquirer.acquire(tmp_path, page_size=2)

    manifest = json.loads((snapshot / "manifest.json").read_text())
    mds = manifest["sources"][0]
    assert mds["row_count"] == 3
    assert [page["offset"] for page in mds["pages"]] == [0, 2]
    mds_data_urls = [url for url in urls if "/djen-97ju/0?" in url]
    assert [parse_qs(urlparse(url).query)["offset"] for url in mds_data_urls] == [
        ["0"],
        ["2"],
    ]


def test_rejects_repeated_page_when_cms_omits_total_count(tmp_path: Path) -> None:
    repeated_page = {
        "results": [{"cms_certification_number_ccn": "525554", "measure_code": "401"}]
    }
    payloads: list[object] = [
        {"identifier": "djen-97ju", "title": "MDS"},
        repeated_page,
        repeated_page,
    ]
    acquirer = CMSP0Acquirer(
        opener=response_sequence(payloads, []),
        clock=fixed_clock,
    )

    with pytest.raises(CMSIngestionError, match="repeated a page response"):
        acquirer.acquire(tmp_path, page_size=1)

    assert list(tmp_path.iterdir()) == []


def test_refuses_output_inside_repository() -> None:
    repository_output = Path(__file__).resolve().parents[2] / "raw-cms-test-output"
    acquirer = CMSP0Acquirer(opener=response_sequence([], []), clock=fixed_clock)

    with pytest.raises(ValueError, match="outside the Git repository"):
        acquirer.acquire(repository_output)
