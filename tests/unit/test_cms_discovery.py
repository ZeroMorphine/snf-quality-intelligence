from __future__ import annotations

import json
from collections.abc import Callable
from urllib.parse import parse_qs, urlparse

import pytest

from snf_quality_intelligence.cms_discovery import (
    CMSAPIError,
    CMSProviderDataClient,
    extract_records,
)


class FakeResponse:
    def __init__(self, payload: object, status: int = 200) -> None:
        self.payload = payload
        self.status = status

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def fake_opener(payloads: list[object]) -> Callable:
    calls = iter(payloads)

    def open_request(request, timeout=0):
        return FakeResponse(next(calls))

    return open_request


def test_fetch_metadata_uses_dataset_id_and_parses_json() -> None:
    payload = {"identifier": "4pq5-n9py", "title": "Provider Information"}
    client = CMSProviderDataClient(opener=fake_opener([payload]))

    result = client.fetch_metadata("4pq5-n9py")

    assert result["identifier"] == "4pq5-n9py"
    assert result["title"] == "Provider Information"


def test_query_records_encodes_ccn_filter_and_paging() -> None:
    payload = {"count": 1, "results": [{"cms_certification_number_ccn": "525554"}]}
    client = CMSProviderDataClient(opener=fake_opener([payload]))

    page = client.query_records(
        "4pq5-n9py",
        limit=5,
        offset=10,
        conditions=[
            {
                "property": "cms_certification_number_ccn",
                "value": "525554",
                "operator": "=",
            }
        ],
    )

    query = parse_qs(urlparse(client.last_url or "").query)
    assert query["conditions[0][property]"] == ["cms_certification_number_ccn"]
    assert query["conditions[0][value]"] == ["525554"]
    assert query["limit"] == ["5"]
    assert query["offset"] == ["10"]
    assert page.records == [{"cms_certification_number_ccn": "525554"}]
    assert page.total_count == 1


def test_extract_records_supports_list_and_known_object_shapes() -> None:
    assert extract_records([{"a": 1}]) == [{"a": 1}]
    assert extract_records({"results": [{"a": 1}]}) == [{"a": 1}]
    assert extract_records({"data": [{"a": 1}]}) == [{"a": 1}]


def test_pagination_advances_offset_until_short_page() -> None:
    first = {"count": 3, "results": [{"id": 1}, {"id": 2}]}
    second = {"count": 3, "results": [{"id": 3}]}
    client = CMSProviderDataClient(opener=fake_opener([first, second]))

    rows = list(client.iter_records("djen-97ju", page_size=2))

    assert rows == [{"id": 1}, {"id": 2}, {"id": 3}]
    assert "offset=2" in (client.last_url or "")


def test_invalid_dataset_id_is_rejected() -> None:
    client = CMSProviderDataClient(opener=fake_opener([]))

    with pytest.raises(ValueError):
        client.fetch_metadata("../invalid")


def test_http_errors_include_dataset_context() -> None:
    def failing_opener(request, timeout=0):
        raise OSError("connection refused")

    client = CMSProviderDataClient(opener=failing_opener)

    with pytest.raises(CMSAPIError, match="4pq5-n9py"):
        client.fetch_metadata("4pq5-n9py")
