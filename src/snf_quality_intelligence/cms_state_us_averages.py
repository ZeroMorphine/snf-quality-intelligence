from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DATASET_ID = "xcdc-v8bm"
CATALOG_URL = "https://data.cms.gov/provider-data/dataset/xcdc-v8bm"
API_BASE = "https://data.cms.gov/provider-data/api/1"
METADATA_URL = (
    f"{API_BASE}/metastore/schemas/dataset/items/{DATASET_ID}?show-reference-ids"
)
DICTIONARY_URL = (
    "https://data.cms.gov/provider-data/sites/default/files/"
    "data_dictionaries/nursing_home/NH_Data_Dictionary.pdf"
)
DEFAULT_OUTPUT_DIR = "../snf-quality-intelligence-data/state-us-averages"
REQUEST_TIMEOUT_SECONDS = 60.0


class CMSStateAveragesError(RuntimeError):
    """Raised when the authorized State US Averages source cannot be captured."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _request_bytes(
    url: str,
    *,
    label: str,
    opener: Callable[..., Any],
) -> bytes:
    request = Request(
        url,
        headers={
            "Accept": "*/*",
            "User-Agent": "Mozilla/5.0 (compatible; SNFQualityIntelligence/0.1)",
            "Referer": "https://data.cms.gov/provider-data/",
        },
    )
    try:
        with opener(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            status = getattr(response, "status", 200)
            if status != 200:
                raise CMSStateAveragesError(
                    f"CMS {label} request returned HTTP {status}"
                )
            content = response.read()
    except CMSStateAveragesError:
        raise
    except (HTTPError, URLError, OSError, TimeoutError) as exc:
        raise CMSStateAveragesError(f"CMS {label} request failed: {exc}") from exc
    if not isinstance(content, bytes) or not content:
        raise CMSStateAveragesError(f"CMS {label} response was empty")
    return content


def resolve_csv_distribution(
    metadata: Mapping[str, Any],
) -> tuple[str, str]:
    """Resolve the one current CSV resource declared by CMS dataset metadata."""
    if metadata.get("identifier") != DATASET_ID:
        raise CMSStateAveragesError(
            f"CMS metadata identifier must be {DATASET_ID!r}"
        )

    distributions = metadata.get("distribution")
    if not isinstance(distributions, list):
        raise CMSStateAveragesError("CMS metadata has no distribution list")

    candidates = [
        item
        for item in distributions
        if isinstance(item, Mapping)
        and str(item.get("mediaType", "")).split(";", 1)[0].strip().lower()
        == "text/csv"
    ]
    if not candidates:
        raise CMSStateAveragesError("CMS metadata does not expose a CSV distribution")
    if len(candidates) != 1:
        raise CMSStateAveragesError(
            "CMS metadata does not resolve exactly one current CSV distribution"
        )

    distribution = candidates[0]
    download_url = distribution.get("downloadURL")
    media_type = str(distribution.get("mediaType", "")).strip()
    if not isinstance(download_url, str) or not download_url.strip():
        raise CMSStateAveragesError("CMS CSV distribution is missing downloadURL")
    if not download_url.startswith("https://data.cms.gov/"):
        raise CMSStateAveragesError("CMS CSV downloadURL is not an official HTTPS URL")
    return download_url, media_type


def _manifest_file_entry(content: bytes, media_type: str, url: str) -> dict[str, Any]:
    return {
        "url": url,
        "media_type": media_type,
        "byte_size": len(content),
        "sha256": _sha256(content),
    }


def acquire_state_us_averages(
    output_dir: str | Path,
    *,
    opener: Callable[..., Any] = urlopen,
    clock: Callable[[], datetime] = _utc_now,
) -> Path:
    """Acquire one immutable CMS State US Averages capture outside the repository."""
    retrieved_at = clock()
    if not isinstance(retrieved_at, datetime) or retrieved_at.tzinfo is None:
        raise ValueError("clock must return a timezone-aware datetime")
    retrieved_at = retrieved_at.astimezone(UTC)
    run_id = retrieved_at.strftime("%Y%m%dT%H%M%S.%fZ")

    output_root = Path(output_dir).expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[2]
    if output_root == repository_root or output_root.is_relative_to(repository_root):
        raise ValueError("CMS source captures must be stored outside the Git repository")

    output_root.mkdir(parents=True, exist_ok=True)
    final_dir = output_root / run_id
    if final_dir.exists():
        raise FileExistsError(
            f"CMS source capture already exists; refusing overwrite: {final_dir}"
        )

    staging = Path(tempfile.mkdtemp(prefix=f".{run_id}.staging-", dir=output_root))
    try:
        metadata_bytes = _request_bytes(
            METADATA_URL,
            label="metadata",
            opener=opener,
        )
        try:
            metadata = json.loads(metadata_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CMSStateAveragesError(
                "CMS metadata response was not valid UTF-8 JSON"
            ) from exc
        if not isinstance(metadata, dict):
            raise CMSStateAveragesError("CMS metadata response was not a JSON object")

        resource_url, resource_media_type = resolve_csv_distribution(metadata)
        selected_distribution = next(
            item
            for item in metadata["distribution"]
            if isinstance(item, Mapping) and item.get("downloadURL") == resource_url
        )
        csv_bytes = _request_bytes(
            resource_url,
            label="CSV",
            opener=opener,
        )
        dictionary_bytes = _request_bytes(
            DICTIONARY_URL,
            label="data dictionary",
            opener=opener,
        )
        if not dictionary_bytes.startswith(b"%PDF-"):
            raise CMSStateAveragesError("CMS data dictionary response is not a PDF")

        files = {
            "metadata.json": metadata_bytes,
            "state_us_averages.csv": csv_bytes,
            "nursing_home_data_dictionary.pdf": dictionary_bytes,
        }
        for filename, content in files.items():
            (staging / filename).write_bytes(content)

        manifest = {
            "manifest_version": 1,
            "run_id": run_id,
            "dataset_id": DATASET_ID,
            "dataset_title": metadata.get("title"),
            "catalog_url": CATALOG_URL,
            "metadata_url": METADATA_URL,
            "resource_url": resource_url,
            "dictionary_url": DICTIONARY_URL,
            "dictionary_version_note": (
                "PDF cover identifies October 2026; Table 3 page 13 footer "
                "identifies June 2026. Retain and review the exact PDF bytes."
            ),
            "retrieved_at_utc": retrieved_at.isoformat(),
            "source_metadata": {
                field: metadata.get(field)
                for field in (
                    "released",
                    "modified",
                    "issued",
                    "plannedUpdate",
                    "planned_update",
                )
                if metadata.get(field) is not None
            },
            "distribution": {
                "media_type": resource_media_type,
                "title": selected_distribution.get("title"),
            },
            "files": {
                "metadata.json": _manifest_file_entry(
                    metadata_bytes, "application/json", METADATA_URL
                ),
                "state_us_averages.csv": _manifest_file_entry(
                    csv_bytes, resource_media_type, resource_url
                ),
                "nursing_home_data_dictionary.pdf": _manifest_file_entry(
                    dictionary_bytes, "application/pdf", DICTIONARY_URL
                ),
            },
        }
        (staging / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        os.rename(staging, final_dir)
        return final_dir
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Acquire an immutable CMS State US Averages source capture."
    )
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args(argv)
    try:
        capture = acquire_state_us_averages(args.output_dir)
    except (CMSStateAveragesError, FileExistsError, OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps({"status": "success", "snapshot_dir": str(capture)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
