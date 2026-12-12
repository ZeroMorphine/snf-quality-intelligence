from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from snf_quality_intelligence.cms_discovery import (
    P0_DATASETS,
    CMSAPIError,
    extract_records,
)

API_BASE = "https://data.cms.gov/provider-data/api/1"
CCN_PROPERTY = "cms_certification_number_ccn"


class CMSIngestionError(RuntimeError):
    """Raised when a complete, verifiable P0 snapshot cannot be acquired."""


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def _reported_total(payload: object) -> int | None:
    if not isinstance(payload, Mapping):
        return None
    for key in ("count", "total", "total_count", "totalRows"):
        value = payload.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    return None


def _utc_now() -> datetime:
    return datetime.now(UTC)


class CMSP0Acquirer:
    """Acquire the four approved P0 datasets into one immutable run directory."""

    def __init__(
        self,
        *,
        base_url: str = API_BASE,
        timeout: float = 30.0,
        opener: Callable[..., Any] = urlopen,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.opener = opener
        self.clock = clock

    def _get(self, url: str, dataset_id: str) -> bytes:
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
                    raise CMSIngestionError(
                        f"CMS request for {dataset_id} returned HTTP {status}"
                    )
                content = response.read()
        except CMSIngestionError:
            raise
        except (HTTPError, URLError, OSError, TimeoutError) as exc:
            raise CMSIngestionError(
                f"CMS request failed for dataset {dataset_id}: {exc}"
            ) from exc
        try:
            json.loads(content.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CMSIngestionError(
                f"CMS response for {dataset_id} was not valid UTF-8 JSON"
            ) from exc
        return content

    def _metadata(self, dataset_id: str) -> tuple[bytes, dict[str, Any]]:
        url = (
            f"{self.base_url}/metastore/schemas/dataset/items/"
            f"{dataset_id}?show-reference-ids"
        )
        raw = self._get(url, dataset_id)
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise CMSIngestionError(
                f"Metadata response for {dataset_id} was not a JSON object"
            )
        identifier = payload.get("identifier")
        if identifier is not None and identifier != dataset_id:
            raise CMSIngestionError(
                f"Metadata identifier mismatch for {dataset_id}: {identifier}"
            )
        return raw, payload

    def _query_url(
        self, dataset_id: str, limit: int, offset: int, ccn_filter: bool
    ) -> str:
        params: list[tuple[str, str]] = [
            ("limit", str(limit)),
            ("offset", str(offset)),
        ]
        if ccn_filter:
            params.extend(
                [
                    ("conditions[0][property]", CCN_PROPERTY),
                    ("conditions[0][value]", self._ccn),
                    ("conditions[0][operator]", "="),
                ]
            )
        return (
            f"{self.base_url}/datastore/query/{dataset_id}/0?"
            f"{urlencode(params)}"
        )

    def _acquire_source(
        self,
        stage: Path,
        *,
        source_name: str,
        dataset_id: str,
        facility_level: bool,
        page_size: int,
    ) -> dict[str, Any]:
        source_dir = stage / source_name
        pages_dir = source_dir / "pages"
        pages_dir.mkdir(parents=True)
        metadata_raw, metadata = self._metadata(dataset_id)
        (source_dir / "metadata.json").write_bytes(metadata_raw)

        page_entries: list[dict[str, Any]] = []
        page_hashes: set[str] = set()
        row_count = 0
        processing_dates: set[str] = set()
        reported_total: int | None = None
        offset = 0
        record_hashes: set[str] = set()
        duplicate_record_count = 0
        schema_fields: set[str] = set()
        schema_variants: set[tuple[str, ...]] = set()
        ccn_match_count = 0

        while True:
            url = self._query_url(dataset_id, page_size, offset, facility_level)
            raw = self._get(url, dataset_id)
            page_hash = _sha256(raw)
            if page_hash in page_hashes:
                raise CMSIngestionError(
                    f"CMS repeated a page response for {dataset_id} at offset {offset}"
                )
            page_hashes.add(page_hash)
            payload = json.loads(raw)
            try:
                records = extract_records(payload)
            except CMSAPIError as exc:
                raise CMSIngestionError(
                    f"Invalid data response for {dataset_id} at offset {offset}: {exc}"
                ) from exc
            page_total = _reported_total(payload)
            if page_total is not None:
                if reported_total is not None and page_total != reported_total:
                    raise CMSIngestionError(
                        f"CMS total changed during {dataset_id} acquisition: "
                        f"{reported_total} to {page_total}"
                    )
                reported_total = page_total
            if len(records) > page_size:
                raise CMSIngestionError(
                    f"CMS returned more than the requested page size for {dataset_id}"
                )
            if not records and reported_total is not None and offset < reported_total:
                raise CMSIngestionError(
                    f"CMS pagination ended early for {dataset_id}: "
                    f"{offset} of {reported_total} rows retrieved"
                )

            page_path = pages_dir / f"{len(page_entries):06d}.json"
            page_path.write_bytes(raw)
            page_entries.append(
                {
                    "file": str(page_path.relative_to(stage)),
                    "request_url": url,
                    "media_type": "application/json",
                    "offset": offset,
                    "row_count": len(records),
                    "byte_size": len(raw),
                    "sha256": _sha256(raw),
                }
            )
            for record in records:
                schema_fields.update(record)
                schema_variants.add(tuple(sorted(record)))
                processing_date = record.get("processing_date")
                if processing_date not in (None, ""):
                    processing_dates.add(str(processing_date))
                if facility_level:
                    value = str(record.get(CCN_PROPERTY, "")).strip()
                    if value != self._ccn:
                        raise CMSIngestionError(
                            f"CCN mismatch in {dataset_id}: expected "
                            f"{self._ccn}, received {value!r}"
                        )
                    ccn_match_count += 1
                record_hash = _sha256(_json_bytes(record))
                if record_hash in record_hashes:
                    duplicate_record_count += 1
                record_hashes.add(record_hash)
            row_count += len(records)

            if len(records) < page_size:
                break
            offset += len(records)
            if reported_total is not None and offset >= reported_total:
                break

        if reported_total is not None and row_count != reported_total:
            raise CMSIngestionError(
                f"Retrieved row count mismatch for {dataset_id}: "
                f"{row_count} retrieved, {reported_total} reported"
            )

        validation_warnings = [
            warning
            for condition, warning in (
                (
                    duplicate_record_count > 0,
                    f"{duplicate_record_count} exact duplicate row(s) observed",
                ),
                (
                    len(schema_variants) > 1,
                    "Record field sets differ within this snapshot",
                ),
            )
            if condition
        ]
        return {
            "source_name": source_name,
            "dataset_id": dataset_id,
            "title": metadata.get("title"),
            "identifier": metadata.get("identifier"),
            "released": metadata.get("released"),
            "modified": metadata.get("modified"),
            "planned_update": metadata.get("plannedUpdate") or metadata.get("planned_update"),
            "catalog_url": f"https://data.cms.gov/provider-data/dataset/{dataset_id}",
            "metadata_api_url": (
                f"{self.base_url}/metastore/schemas/dataset/items/"
                f"{dataset_id}?show-reference-ids"
            ),
            "metadata_file": f"{source_name}/metadata.json",
            "metadata_media_type": "application/json",
            "metadata_byte_size": len(metadata_raw),
            "metadata_sha256": _sha256(metadata_raw),
            "facility_level": facility_level,
            "ccn_filter": (
                {"property": CCN_PROPERTY, "operator": "=", "value": self._ccn}
                if facility_level
                else None
            ),
            "ccn_match_count": ccn_match_count if facility_level else None,
            "row_count": row_count,
            "reported_total": reported_total,
            "schema_fields": sorted(schema_fields),
            "schema_variant_count": len(schema_variants),
            "processing_dates": sorted(processing_dates),
            "duplicate_record_count": duplicate_record_count,
            "validation": {
                "status": "passed_with_warnings" if validation_warnings else "passed",
                "warnings": validation_warnings,
            },
            "pages": page_entries,
        }

    def acquire(
        self,
        output_dir: str | Path,
        *,
        ccn: str = "525554",
        page_size: int = 1000,
    ) -> Path:
        if not re.fullmatch(r"\d{6}", ccn):
            raise ValueError("CCN must be a six-character string")
        if not 1 <= page_size <= 1500:
            raise ValueError("page_size must be between 1 and 1500")
        self._ccn = ccn

        base = Path(output_dir).expanduser().resolve()
        repository_root = Path(__file__).resolve().parents[2]
        if base == repository_root or base.is_relative_to(repository_root):
            raise ValueError("Raw CMS snapshots must be stored outside the Git repository")
        base.mkdir(parents=True, exist_ok=True)
        retrieved_at = self.clock().astimezone(UTC)
        run_id = retrieved_at.strftime("%Y%m%dT%H%M%S.%fZ")
        final_dir = base / run_id
        if final_dir.exists():
            raise FileExistsError(f"Snapshot already exists; refusing overwrite: {final_dir}")

        stage = Path(tempfile.mkdtemp(prefix=f".{run_id}.", dir=base))
        try:
            sources = [
                self._acquire_source(
                    stage,
                    source_name=source_name,
                    dataset_id=dataset_id,
                    facility_level=facility_level,
                    page_size=page_size,
                )
                for source_name, dataset_id, facility_level in P0_DATASETS
            ]
            manifest = {
                "manifest_version": 1,
                "project": "snf-quality-intelligence",
                "target_ccn": ccn,
                "retrieved_at_utc": retrieved_at.isoformat(),
                "api_base_url": self.base_url,
                "page_size": page_size,
                "source_count": len(sources),
                "sources": sources,
            }
            (stage / "manifest.json").write_bytes(_json_bytes(manifest))
            os.rename(stage, final_dir)
        except Exception:
            shutil.rmtree(stage, ignore_errors=True)
            raise
        return final_dir


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Acquire immutable CMS P0 source snapshots for one facility."
    )
    parser.add_argument("--ccn", default="525554", help="Six-character CMS CCN")
    parser.add_argument(
        "--output-dir",
        default="../snf-quality-intelligence-data/cms-p0",
        help="Directory outside the Git repository for immutable snapshots",
    )
    parser.add_argument("--page-size", type=int, default=1000)
    args = parser.parse_args(argv)
    try:
        path = CMSP0Acquirer().acquire(
            args.output_dir, ccn=args.ccn, page_size=args.page_size
        )
    except (CMSIngestionError, ValueError, OSError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps({"status": "success", "snapshot_dir": str(path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
