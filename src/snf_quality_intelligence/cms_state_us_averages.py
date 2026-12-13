from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, date, datetime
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


def _distribution_data(item: Mapping[str, Any]) -> Mapping[str, Any]:
    data = item.get("data", item)
    return data if isinstance(data, Mapping) else {}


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
        and str(_distribution_data(item).get("mediaType", "")).split(";", 1)[0]
        .strip()
        .lower()
        == "text/csv"
    ]
    if not candidates:
        raise CMSStateAveragesError("CMS metadata does not expose a CSV distribution")
    if len(candidates) != 1:
        raise CMSStateAveragesError(
            "CMS metadata does not resolve exactly one current CSV distribution"
        )

    distribution = _distribution_data(candidates[0])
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
            if isinstance(item, Mapping)
            and _distribution_data(item).get("downloadURL") == resource_url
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
                "title": (
                    selected_distribution.get("title")
                    or _distribution_data(selected_distribution).get("title")
                ),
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



EXPECTED_ROW_COUNT = 54
EXPECTED_COLUMN_COUNT = 51
EXPECTED_HEADERS = [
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
STATE_CODES = frozenset("""
AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD
MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC
SD TN TX UT VT VA WA WV WI WY DC AS GU MP PR VI
""".split())


def _capture_manifest(root: Path, errors: list[str]) -> dict[str, Any] | None:
    try:
        manifest = json.loads((root / "manifest.json").read_bytes())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f"Unable to read capture manifest: {exc}")
        return None
    if not isinstance(manifest, dict):
        errors.append("Capture manifest must be a JSON object")
        return None
    if manifest.get("dataset_id") != DATASET_ID:
        errors.append(f"Capture manifest dataset_id must be {DATASET_ID}")
    return manifest


def _verify_capture_file(
    root: Path, manifest: Mapping[str, Any], filename: str, errors: list[str]
) -> bytes | None:
    files = manifest.get("files")
    if not isinstance(files, Mapping):
        errors.append("Capture manifest files entry must be an object")
        return None
    entry = files.get(filename)
    if not isinstance(entry, Mapping):
        errors.append(f"Capture manifest is missing file entry for {filename}")
        return None
    try:
        raw = (root / filename).read_bytes()
    except OSError as exc:
        errors.append(f"Unable to read {filename}: {exc}")
        return None
    if type(entry.get("byte_size")) is not int or len(raw) != entry.get("byte_size"):
        errors.append(f"Byte size mismatch for {filename}")
    expected_hash = entry.get("sha256")
    if not isinstance(expected_hash, str) or _sha256(raw) != expected_hash:
        errors.append(f"SHA-256 mismatch for {filename}")
    return raw


def validate_state_us_averages_snapshot(snapshot_dir: str | Path) -> dict[str, Any]:
    """Validate a CMS source capture without rewriting its raw source files."""
    root = Path(snapshot_dir).expanduser().resolve()
    errors: list[str] = []
    manifest = _capture_manifest(root, errors) if root.is_dir() else None
    if not root.is_dir():
        errors.append(f"Snapshot directory does not exist: {root}")

    metadata_bytes = (
        _verify_capture_file(root, manifest, "metadata.json", errors)
        if manifest is not None
        else None
    )
    csv_bytes = (
        _verify_capture_file(root, manifest, "state_us_averages.csv", errors)
        if manifest is not None
        else None
    )
    pdf_bytes = (
        _verify_capture_file(
            root, manifest, "nursing_home_data_dictionary.pdf", errors
        )
        if manifest is not None
        else None
    )

    metadata: dict[str, Any] = {}
    if metadata_bytes is not None:
        try:
            decoded = json.loads(metadata_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"CMS metadata is not valid UTF-8 JSON: {exc}")
        else:
            if not isinstance(decoded, dict):
                errors.append("CMS metadata must be a JSON object")
            else:
                metadata = decoded
                if metadata.get("identifier") != DATASET_ID:
                    errors.append(f"CMS metadata identifier must be {DATASET_ID}")

    if pdf_bytes is not None and not pdf_bytes.startswith(b"%PDF-"):
        errors.append("Data dictionary file does not have a PDF signature")

    row_count = None
    column_count = None
    headers: list[str] = []
    geography_keys: list[str] = []
    processing_dates: list[str] = []
    header_hash = None
    if csv_bytes is not None:
        try:
            reader = csv.reader(io.StringIO(csv_bytes.decode("utf-8-sig"), newline=""), strict=True)
            headers = next(reader)
            rows = list(reader)
        except (UnicodeDecodeError, csv.Error, StopIteration) as exc:
            errors.append(f"Unable to parse benchmark CSV: {exc}")
            rows = []
        row_count = len(rows)
        column_count = len(headers)
        header_bytes = json.dumps(
            headers, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        header_hash = _sha256(header_bytes)
        duplicates = sorted({name for name in headers if headers.count(name) > 1})
        if duplicates:
            errors.append(f"CSV contains duplicate header(s): {duplicates}")
        if column_count != EXPECTED_COLUMN_COUNT:
            errors.append(f"CSV column count is {column_count}; expected {EXPECTED_COLUMN_COUNT}")
        if headers != EXPECTED_HEADERS:
            errors.append("CSV header names/order differ from the approved source contract")
        if row_count != EXPECTED_ROW_COUNT:
            errors.append(f"CSV row count is {row_count}; expected {EXPECTED_ROW_COUNT}")

        for row_number, row in enumerate(rows, start=2):
            if len(row) != column_count:
                errors.append(
                    f"CSV row {row_number} column count is {len(row)}; "
                    f"expected {column_count}"
                )
                continue
            geography = row[0].strip()
            if not geography:
                errors.append(f"CSV row {row_number} has a blank geography key")
            elif geography != "NATION" and geography not in STATE_CODES:
                errors.append(
                    f"CSV row {row_number} has an unrecognized geography key "
                    f"{geography!r}"
                )
            else:
                geography_keys.append(geography)
            processing_date = row[-1].strip()
            if not processing_date:
                errors.append(f"CSV row {row_number} has a blank processing date")
            else:
                try:
                    date.fromisoformat(processing_date)
                except ValueError:
                    errors.append(
                        f"CSV row {row_number} has an invalid processing date "
                        f"{processing_date!r}"
                    )
                else:
                    processing_dates.append(processing_date)

        seen: set[str] = set()
        duplicates_geo: set[str] = set()
        for key in geography_keys:
            if key in seen:
                duplicates_geo.add(key)
            seen.add(key)
        if duplicates_geo:
            errors.append(f"CSV contains duplicate geography key(s): {sorted(duplicates_geo)}")
        if geography_keys.count("WI") != 1:
            errors.append("CSV must contain exactly one WI geography row")
        if geography_keys.count("NATION") != 1:
            errors.append("CSV must contain exactly one NATION geography row")
        if len(set(processing_dates)) > 1:
            errors.append(
                "CSV contains inconsistent processing dates: "
                f"{sorted(set(processing_dates))}"
            )

    report = {
        "status": "failed" if errors else "passed",
        "dataset_id": DATASET_ID,
        "dataset_title": metadata.get("title") or "State US Averages",
        "row_count": row_count,
        "column_count": column_count,
        "geography_row_count": len(geography_keys),
        "geography_keys": sorted(set(geography_keys)),
        "processing_dates": sorted(set(processing_dates)),
        "ordered_headers": headers,
        "header_sha256": header_hash,
        "source_release": {
            field: metadata.get(field)
            for field in ("released", "modified", "issued", "plannedUpdate")
            if metadata.get(field) is not None
        },
        "errors": errors,
        "warnings": [],
    }

    if root.is_dir():
        (root / "validation.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        if manifest is not None:
            manifest["validation"] = {
                key: report[key]
                for key in (
                    "status", "row_count", "column_count", "geography_row_count",
                    "geography_keys", "processing_dates", "ordered_headers",
                    "header_sha256", "errors", "warnings",
                )
            }
            (root / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
    return report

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
