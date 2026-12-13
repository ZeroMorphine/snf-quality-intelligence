from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from snf_quality_intelligence.cms_discovery import extract_records
from snf_quality_intelligence.cms_validation import validate_snapshot

SCHEMA_VERSION = "1.0"
TRANSFORMATION_VERSION = "1.0"
SOURCE_NAMES = {
    "djen-97ju": "mds_quality_measures",
    "ijh5-nb2v": "medicare_claims_quality_measures",
    "qmdc-9999": "data_collection_intervals",
    "4pq5-n9py": "provider_information",
}

COMMON_FIELDS = {
    "cms_certification_number_ccn": "ccn",
    "provider_name": "provider_name",
    "provider_address": "provider_address",
    "citytown": "city",
    "state": "state",
    "zip_code": "postal_code",
    "location": "source_location",
    "measure_code": "measure_code",
    "measure_description": "measure_description",
    "resident_type": "resident_type",
    "measure_period": "published_measure_period",
    "processing_date": "source_processing_date",
    "used_in_quality_measure_five_star_rating": "included_in_five_star_rating",
}

PROVIDER_FIELDS = {
    "cms_certification_number_ccn": "ccn",
    "provider_name": "provider_name",
    "provider_address": "provider_address",
    "citytown": "city",
    "state": "state",
    "zip_code": "postal_code",
    "processing_date": "source_processing_date",
}

SOURCE_FIELDS = {
    "djen-97ju": {
        **COMMON_FIELDS,
        "q1_measure_score": "quarterly_scores.q1",
        "q2_measure_score": "quarterly_scores.q2",
        "q3_measure_score": "quarterly_scores.q3",
        "q4_measure_score": "quarterly_scores.q4",
        "footnote_for_q1_measure_score": "quarterly_footnotes.q1",
        "footnote_for_q2_measure_score": "quarterly_footnotes.q2",
        "footnote_for_q3_measure_score": "quarterly_footnotes.q3",
        "footnote_for_q4_measure_score": "quarterly_footnotes.q4",
        "four_quarter_average_score": "four_quarter_average_score",
        "footnote_for_four_quarter_average_score": "four_quarter_average_footnote",
    },
    "ijh5-nb2v": {
        **COMMON_FIELDS,
        "adjusted_score": "adjusted_score",
        "observed_score": "observed_score",
        "expected_score": "expected_score",
        "footnote_for_score": "score_footnote",
    },
    "qmdc-9999": {
        "measure_code": "measure_code",
        "measure_description": "measure_description",
        "data_collection_period_from_date": "collection_period_start_raw",
        "data_collection_period_through_date": "collection_period_end_raw",
        "measure_date_range": "measure_date_range",
        "processing_date": "source_processing_date",
    },
    "4pq5-n9py": {
        **PROVIDER_FIELDS,
        "number_of_certified_beds": "certified_bed_count",
        "overall_rating": "overall_rating",
        "health_inspection_rating": "health_inspection_rating",
        "qm_rating": "quality_measure_rating",
        "staffing_rating": "staffing_rating",
    },
}

REQUIRED_LINEAGE = {
    "bronze_snapshot_id",
    "bronze_manifest_sha256",
    "bronze_metadata_sha256",
    "bronze_page_file",
    "bronze_page_sha256",
    "bronze_page_offset",
    "bronze_record_index",
}


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _set_path(target: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    current = target
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value


def value_state(
    present: bool, value: object, *, documented_state: str | None = None
) -> str:
    """Return a source-presence state, honoring only an explicit documented status."""
    if documented_state in {"suppressed", "unavailable", "not_applicable"}:
        return documented_state
    if not present:
        return "missing_field"
    if value is None:
        return "explicit_null"
    if isinstance(value, str) and not value.strip():
        return "blank"
    return "present"


def _iso_interval_date(value: object, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{2}/\d{2}/\d{4}", value
    ):
        raise ValueError(f"{field} must be an MM/DD/YYYY string")
    try:
        return datetime.strptime(value, "%m/%d/%Y").date().isoformat()
    except ValueError as exc:
        raise ValueError(f"Invalid {field}: {value!r}") from exc


def map_source_record(
    dataset_id: str,
    row: dict[str, Any],
    lineage: dict[str, Any],
) -> dict[str, Any]:
    """Map one validated Bronze record while retaining raw values and lineage."""
    if dataset_id not in SOURCE_FIELDS:
        raise ValueError(f"{dataset_id!r} is not an approved P0 source")
    if not isinstance(row, dict):
        raise TypeError("Source record must be an object")
    missing_lineage = REQUIRED_LINEAGE - lineage.keys()
    if missing_lineage:
        raise ValueError(f"Missing lineage fields: {sorted(missing_lineage)}")

    mapping = SOURCE_FIELDS[dataset_id]
    data: dict[str, Any] = {}
    states: dict[str, str] = {}
    for source_field, silver_field in mapping.items():
        present = source_field in row
        value = row.get(source_field)
        _set_path(data, silver_field, value)
        states[silver_field] = value_state(present, value)

    if dataset_id == "djen-97ju":
        period = row.get("measure_period")
        match = re.fullmatch(r"(\d{4})Q([1-4])-(\d{4})Q([1-4])", period or "")
        if not match:
            raise ValueError(f"Invalid MDS measure_period: {period!r}")
        start_year, start_quarter, end_year, end_quarter = map(int, match.groups())
        if (start_year, start_quarter) > (end_year, end_quarter):
            raise ValueError(f"Reversed MDS measure_period: {period!r}")
        start_month = (start_quarter - 1) * 3 + 1
        end_month = end_quarter * 3
        data["period_start"] = datetime(start_year, start_month, 1).date().isoformat()
        data["period_end"] = datetime(
            end_year, end_month, calendar.monthrange(end_year, end_month)[1]
        ).date().isoformat()
        states["period_start"] = "present"
        states["period_end"] = "present"
        for quarter in range(1, 5):
            score_field = f"q{quarter}_measure_score"
            footnote_field = f"footnote_for_q{quarter}_measure_score"
            state_key = f"quarterly_scores.q{quarter}"
            if (
                value_state(score_field in row, row.get(score_field))
                in ("blank", "explicit_null", "missing_field")
                and str(row.get(footnote_field, "")) == "28"
            ):
                states[state_key] = "unavailable"
    elif dataset_id == "ijh5-nb2v":
        period = row.get("measure_period")
        if not isinstance(period, str) or not re.fullmatch(r"\d{8}-\d{8}", period):
            raise ValueError(f"Invalid claims measure_period: {period!r}")
        start = datetime.strptime(period[:8], "%Y%m%d").date()
        end = datetime.strptime(period[9:], "%Y%m%d").date()
        if start > end:
            raise ValueError(f"Reversed claims measure_period: {period!r}")
        data["period_start"] = start.isoformat()
        data["period_end"] = end.isoformat()
        states["period_start"] = "present"
        states["period_end"] = "present"
    elif dataset_id == "qmdc-9999":
        start = row.get("data_collection_period_from_date")
        end = row.get("data_collection_period_through_date")
        start_iso = _iso_interval_date(start, "data_collection_period_from_date")
        end_iso = _iso_interval_date(end, "data_collection_period_through_date")
        if start_iso > end_iso:
            raise ValueError("Collection period start is after end")
        data["collection_period_start"] = start_iso
        data["collection_period_end"] = end_iso
        states["collection_period_start"] = "present"
        states["collection_period_end"] = "present"
        data["ccn"] = None
        states["ccn"] = "not_applicable"
    else:
        states["ccn"] = value_state(
            "cms_certification_number_ccn" in row,
            row.get("cms_certification_number_ccn"),
        )

    if dataset_id in {"djen-97ju", "ijh5-nb2v"}:
        data["specification_resolution_status"] = "crosswalk_review_required"
        data["specification_crosswalk_reference"] = (
            "docs/CMS_MEASURE_COMPARABILITY.md"
        )
        states["specification_resolution_status"] = "present"
        states["specification_crosswalk_reference"] = "present"

    mapped_fields = set(mapping)
    source_attributes = {
        key: value for key, value in row.items() if key not in mapped_fields
    }
    for key, value in source_attributes.items():
        states[f"source_attributes.{key}"] = value_state(True, value)

    record = {
        "silver_schema_version": SCHEMA_VERSION,
        "source_dataset_id": dataset_id,
        "source_name": SOURCE_NAMES[dataset_id],
        "transformation_version": TRANSFORMATION_VERSION,
        **data,
        "value_states": states,
        "source_attributes": source_attributes,
        **lineage,
        "source_record_sha256": hashlib.sha256(_canonical_bytes(row)).hexdigest(),
    }
    return record



def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _jsonl_bytes(records: list[dict[str, Any]]) -> bytes:
    return b"".join(_canonical_bytes(record) + b"\n" for record in records)


def transform_snapshot(
    snapshot_dir: str | Path,
    output_dir: str | Path,
    *,
    expected_ccn: str = "525554",
) -> Path:
    """Validate and transform a Bronze snapshot without modifying its contents."""
    snapshot = Path(snapshot_dir).expanduser().resolve()
    output_base = Path(output_dir).expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[2]
    if output_base == repository_root or output_base.is_relative_to(repository_root):
        raise ValueError("Silver outputs must be stored outside the Git repository")
    if output_base == snapshot or output_base.is_relative_to(snapshot):
        raise ValueError("Silver output directory must not be inside the Bronze snapshot")

    validation = validate_snapshot(snapshot, expected_ccn=expected_ccn)
    if validation["status"] == "failed":
        raise ValueError("Bronze snapshot validation failed; see validation report")

    manifest_raw = (snapshot / "manifest.json").read_bytes()
    bronze_manifest_sha = _sha256(manifest_raw)
    manifest = json.loads(manifest_raw)
    run_id = _sha256(
        f"{bronze_manifest_sha}:{TRANSFORMATION_VERSION}".encode()
    )[:20]
    output_base.mkdir(parents=True, exist_ok=True)
    final_dir = output_base / run_id
    if final_dir.exists():
        raise FileExistsError(f"Silver run already exists; refusing overwrite: {final_dir}")

    stage = Path(tempfile.mkdtemp(prefix=f".{run_id}.", dir=output_base))
    outputs: list[dict[str, Any]] = []
    transformation_warnings: list[dict[str, Any]] = []
    try:
        for source in manifest["sources"]:
            dataset_id = source["dataset_id"]
            source_records: list[dict[str, Any]] = []
            metadata_sha = source["metadata_sha256"]
            for page in source["pages"]:
                page_path = snapshot / page["file"]
                page_raw = page_path.read_bytes()
                rows = extract_records(json.loads(page_raw))
                for index, row in enumerate(rows):
                    lineage = {
                        "bronze_snapshot_id": snapshot.name,
                        "bronze_manifest_sha256": bronze_manifest_sha,
                        "bronze_metadata_sha256": metadata_sha,
                        "bronze_page_file": page["file"],
                        "bronze_page_sha256": page["sha256"],
                        "bronze_page_offset": page["offset"],
                        "bronze_record_index": index,
                    }
                    try:
                        mapped = map_source_record(dataset_id, row, lineage)
                    except (TypeError, ValueError) as exc:
                        raise ValueError(
                            f"Mapping failed for {dataset_id}, page {page['file']}, "
                            f"record {index}: {exc}"
                        ) from exc
                    source_records.append(mapped)
                    if dataset_id == "djen-97ju":
                        footnote_fields = [
                            "footnote_for_q" + str(q) + "_measure_score"
                            for q in range(1, 5)
                        ] + ["footnote_for_four_quarter_average_score"]
                    elif dataset_id == "ijh5-nb2v":
                        footnote_fields = ["footnote_for_score"]
                    else:
                        footnote_fields = []
                    for field in footnote_fields:
                        footnote = row.get(field)
                        if footnote not in (None, "", "28"):
                            transformation_warnings.append({
                                "source_id": dataset_id,
                                "page_file": page["file"],
                                "page_offset": page["offset"],
                                "record_index": index,
                                "field": field,
                                "code": "unclassified_footnote",
                                "message": "CMS footnote retained without semantic interpretation",
                            })

            source_records.sort(
                key=lambda record: _canonical_bytes(
                    [
                        record.get("ccn"),
                        record.get("measure_code"),
                        record.get("resident_type"),
                        record.get("published_measure_period"),
                        record.get("collection_period_start"),
                        record.get("collection_period_end"),
                    ]
                )
            )
            filename = f"{source['source_name']}.jsonl"
            raw_output = _jsonl_bytes(source_records)
            (stage / filename).write_bytes(raw_output)
            outputs.append(
                {
                    "dataset_id": dataset_id,
                    "file": filename,
                    "row_count": len(source_records),
                    "byte_size": len(raw_output),
                    "sha256": _sha256(raw_output),
                }
            )

        (stage / "validation.json").write_bytes(
            json.dumps(
                validation, ensure_ascii=False, sort_keys=True, indent=2
            ).encode("utf-8") + b"\n"
        )
        run_manifest = {
            "silver_run_id": run_id,
            "silver_schema_version": SCHEMA_VERSION,
            "transformation_version": TRANSFORMATION_VERSION,
            "transformed_at_utc": datetime.now(UTC).isoformat(),
            "bronze_snapshot_id": snapshot.name,
            "bronze_manifest_sha256": bronze_manifest_sha,
            "bronze_validation": validation,
            "transformation_warnings": transformation_warnings,
            "source_count": len(outputs),
            "outputs": outputs,
        }
        (stage / "manifest.json").write_bytes(
            json.dumps(
                run_manifest, ensure_ascii=False, sort_keys=True, indent=2
            ).encode("utf-8") + b"\n"
        )
        os.rename(stage, final_dir)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return final_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate and transform an immutable CMS P0 snapshot to Silver."
    )
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--output-dir", default="../snf-quality-intelligence-data/silver")
    parser.add_argument("--ccn", default="525554")
    args = parser.parse_args(argv)
    try:
        result = transform_snapshot(
            args.snapshot, args.output_dir, expected_ccn=args.ccn
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}))
        return 1
    print(json.dumps({"status": "success", "silver_run_dir": str(result)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
