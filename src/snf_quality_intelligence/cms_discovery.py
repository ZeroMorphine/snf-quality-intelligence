from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_BASE = "https://data.cms.gov/provider-data/api/1"
MAX_PAGE_SIZE = 1500
CCN_PROPERTY_CANDIDATES = (
    "cms_certification_number_ccn",
    "CMS Certification Number (CCN)",
)

P0_DATASETS = (
    ("mds_quality_measures", "djen-97ju", True),
    ("medicare_claims_quality_measures", "ijh5-nb2v", True),
    ("data_collection_intervals", "qmdc-9999", False),
    ("provider_information", "4pq5-n9py", True),
)


class CMSAPIError(RuntimeError):
    """Raised when the CMS Provider Data Catalog API request fails."""


@dataclass(frozen=True)
class DatasetPage:
    records: list[dict[str, Any]]
    total_count: int | None
    property_names: tuple[str, ...]


def extract_records(payload: object) -> list[dict[str, Any]]:
    """Normalize the documented list and common object response envelopes."""
    if isinstance(payload, list):
        records = payload
    elif isinstance(payload, Mapping):
        records = None
        for key in ("results", "data", "rows", "records"):
            candidate = payload.get(key)
            if isinstance(candidate, list):
                records = candidate
                break
        if records is None:
            raise CMSAPIError(
                "CMS response did not contain a recognized records array"
            )
    else:
        raise CMSAPIError("CMS response must be a JSON array or object")

    if not all(isinstance(row, dict) for row in records):
        raise CMSAPIError("CMS response records must be JSON objects")
    return records


def _total_count(payload: object) -> int | None:
    if not isinstance(payload, Mapping):
        return None
    for key in ("count", "total", "total_count", "totalRows"):
        value = payload.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


class CMSProviderDataClient:
    """Small standard-library client for the CMS Provider Data Catalog API."""

    def __init__(
        self,
        base_url: str = API_BASE,
        timeout: float = 20.0,
        opener: Callable[..., Any] = urlopen,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.opener = opener
        self.last_url: str | None = None

    @staticmethod
    def _validate_dataset_id(dataset_id: str) -> None:
        if not re.fullmatch(r"[a-z0-9]{4}-[a-z0-9]{4}", dataset_id):
            raise ValueError(f"Invalid CMS dataset ID: {dataset_id!r}")

    def _get_json(self, url: str, dataset_id: str) -> object:
        self.last_url = url
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "Mozilla/5.0 (compatible; SNFQualityIntelligence/0.1)",
                "Referer": "https://data.cms.gov/provider-data/",
            },
        )
        try:
            with self.opener(request, timeout=self.timeout) as response:
                status = getattr(response, "status", 200)
                if status != 200:
                    raise CMSAPIError(
                        f"CMS request for {dataset_id} returned HTTP {status}"
                    )
                return json.loads(response.read().decode("utf-8"))
        except CMSAPIError:
            raise
        except (
            HTTPError,
            URLError,
            OSError,
            TimeoutError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as exc:
            raise CMSAPIError(
                f"CMS request failed for dataset {dataset_id}: {exc}"
            ) from exc

    def fetch_metadata(self, dataset_id: str) -> dict[str, Any]:
        self._validate_dataset_id(dataset_id)
        url = (
            f"{self.base_url}/metastore/schemas/dataset/items/"
            f"{dataset_id}?show-reference-ids"
        )
        payload = self._get_json(url, dataset_id)
        if not isinstance(payload, dict):
            raise CMSAPIError(
                f"Metadata response for {dataset_id} was not a JSON object"
            )
        identifier = payload.get("identifier")
        if identifier is not None and identifier != dataset_id:
            raise CMSAPIError(
                f"Metadata identifier mismatch: requested {dataset_id}, "
                f"received {identifier}"
            )
        return payload

    def query_records(
        self,
        dataset_id: str,
        *,
        limit: int = 5,
        offset: int = 0,
        conditions: Sequence[Mapping[str, str]] = (),
    ) -> DatasetPage:
        self._validate_dataset_id(dataset_id)
        if not 1 <= limit <= MAX_PAGE_SIZE:
            raise ValueError(f"limit must be between 1 and {MAX_PAGE_SIZE}")
        if offset < 0:
            raise ValueError("offset must be non-negative")

        params: list[tuple[str, str]] = [
            ("limit", str(limit)),
            ("offset", str(offset)),
        ]
        for index, condition in enumerate(conditions):
            required = {"property", "value", "operator"}
            if set(condition) != required:
                raise ValueError(
                    "Each condition requires property, value, and operator"
                )
            params.extend(
                (f"conditions[{index}][{key}]", condition[key])
                for key in ("property", "value", "operator")
            )
        query = urlencode(params)
        url = f"{self.base_url}/datastore/query/{dataset_id}/0?{query}"
        payload = self._get_json(url, dataset_id)
        records = extract_records(payload)
        return DatasetPage(
            records=records,
            total_count=_total_count(payload),
            property_names=tuple(records[0].keys()) if records else (),
        )

    def iter_records(
        self,
        dataset_id: str,
        *,
        page_size: int = MAX_PAGE_SIZE,
        conditions: Sequence[Mapping[str, str]] = (),
    ) -> Iterator[dict[str, Any]]:
        if not 1 <= page_size <= MAX_PAGE_SIZE:
            raise ValueError(
                f"page_size must be between 1 and {MAX_PAGE_SIZE}"
            )
        offset = 0
        while True:
            page = self.query_records(
                dataset_id,
                limit=page_size,
                offset=offset,
                conditions=conditions,
            )
            yield from page.records
            if len(page.records) < page_size:
                break
            offset += len(page.records)
            if page.total_count is not None and offset >= page.total_count:
                break


def _find_ccn_property(property_names: Sequence[str]) -> str | None:
    for candidate in CCN_PROPERTY_CANDIDATES:
        if candidate in property_names:
            return candidate
    for name in property_names:
        normalized = name.lower().replace(" ", "_")
        if "certification_number" in normalized and "ccn" in normalized:
            return name
    return None


def discover_p0_sources(
    client: CMSProviderDataClient,
    ccn: str = "525554",
    sample_size: int = 5,
) -> dict[str, Any]:
    """Inspect P0 metadata and perform bounded CCN samples where applicable."""
    if not re.fullmatch(r"\d{6}", ccn):
        raise ValueError("CCN must be a six-character string")
    if not 1 <= sample_size <= 25:
        raise ValueError("sample_size must be between 1 and 25")

    report: dict[str, Any] = {
        "target_ccn": ccn,
        "api_base_url": client.base_url,
        "sample_size": sample_size,
        "sources": [],
    }
    for source_name, dataset_id, facility_level in P0_DATASETS:
        metadata = client.fetch_metadata(dataset_id)
        sample = client.query_records(dataset_id, limit=1)
        property_names = sample.property_names
        ccn_property = _find_ccn_property(property_names)
        distributions = metadata.get("distribution")
        distribution_count = (
            len(distributions) if isinstance(distributions, list) else None
        )
        entry: dict[str, Any] = {
            "source": source_name,
            "dataset_id": dataset_id,
            "metadata_title": metadata.get("title"),
            "metadata_identifier": metadata.get("identifier"),
            "metadata_release_date": metadata.get("released"),
            "metadata_modified_date": metadata.get("modified"),
            "metadata_distribution_count": distribution_count,
            "sample_property_names": list(property_names),
            "ccn_property": ccn_property,
        }

        if not facility_level:
            entry.update(
                {
                    "ccn_filter_status": "not_applicable_non_facility_dataset",
                    "returned_sample_count": len(sample.records),
                    "target_ccn_match_count": None,
                    "note": (
                        "Dataset describes measure collection intervals, "
                        "not individual facilities."
                    ),
                }
            )
        elif ccn_property is None:
            entry.update(
                {
                    "ccn_filter_status": "unverified_ccn_property_missing",
                    "returned_sample_count": 0,
                    "target_ccn_match_count": None,
                    "note": (
                        "No CCN property was exposed by the one-row schema probe; "
                        "no unfiltered bulk query was made."
                    ),
                }
            )
        else:
            filtered = client.query_records(
                dataset_id,
                limit=sample_size,
                conditions=[
                    {"property": ccn_property, "value": ccn, "operator": "="}
                ],
            )
            entry.update(
                {
                    "ccn_filter_status": "filtered",
                    "returned_sample_count": len(filtered.records),
                    "reported_filtered_total": filtered.total_count,
                    "target_ccn_match_count": sum(
                        1
                        for row in filtered.records
                        if str(row.get(ccn_property, "")).strip() == ccn
                    ),
                    "sample_records": filtered.records,
                }
            )
        report["sources"].append(entry)
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect CMS P0 nursing-home source metadata and bounded CCN samples."
        )
    )
    parser.add_argument("--ccn", default="525554", help="Six-character CMS CCN")
    parser.add_argument("--sample-size", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        report = discover_p0_sources(
            CMSProviderDataClient(), ccn=args.ccn, sample_size=args.sample_size
        )
    except (CMSAPIError, ValueError) as exc:
        print(
            json.dumps({"status": "error", "error": str(exc)}),
            file=sys.stderr,
        )
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
