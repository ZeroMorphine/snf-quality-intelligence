from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath
from typing import Any

CCN_FIELD = "cms_certification_number_ccn"
SOURCES = {
    "djen-97ju": {
        "name": "mds_quality_measures",
        "facility": True,
        "required": {
            CCN_FIELD, "provider_name", "measure_code", "measure_description",
            "resident_type", "q1_measure_score", "footnote_for_q1_measure_score",
            "q2_measure_score", "footnote_for_q2_measure_score",
            "q3_measure_score", "footnote_for_q3_measure_score",
            "q4_measure_score", "footnote_for_q4_measure_score",
            "four_quarter_average_score", "footnote_for_four_quarter_average_score",
            "used_in_quality_measure_five_star_rating", "measure_period",
            "processing_date",
        },
        "scores": (
            "q1_measure_score", "q2_measure_score", "q3_measure_score",
            "q4_measure_score", "four_quarter_average_score",
        ),
        "period": "mds",
    },
    "ijh5-nb2v": {
        "name": "medicare_claims_quality_measures",
        "facility": True,
        "required": {
            CCN_FIELD, "provider_name", "measure_code", "measure_description",
            "resident_type", "adjusted_score", "observed_score", "expected_score",
            "footnote_for_score", "used_in_quality_measure_five_star_rating",
            "measure_period", "processing_date",
        },
        "scores": ("adjusted_score", "observed_score", "expected_score"),
        "period": "claims",
    },
    "qmdc-9999": {
        "name": "data_collection_intervals",
        "facility": False,
        "required": {
            "measure_code", "measure_description",
            "data_collection_period_from_date",
            "data_collection_period_through_date", "measure_date_range",
            "processing_date",
        },
        "scores": (),
        "period": "intervals",
    },
    "4pq5-n9py": {
        "name": "provider_information",
        "facility": True,
        "required": {
            CCN_FIELD, "provider_name", "provider_address", "citytown", "state",
            "zip_code", "number_of_certified_beds", "overall_rating",
            "health_inspection_rating", "qm_rating", "staffing_rating",
            "processing_date",
        },
        "scores": (),
        "period": "provider",
    },
}
DATE_DASHED = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
DATE_COMPACT = re.compile(r"\d{8}\Z")
MDS_PERIOD = re.compile(r"\d{4}Q[1-4]-\d{4}Q[1-4]\Z")
CLAIMS_PERIOD = re.compile(r"\d{8}-\d{8}\Z")


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _error(errors: list[dict[str, Any]], message: str, **context: Any) -> None:
    errors.append({"message": message, **context})


def _warning(warnings: list[dict[str, Any]], message: str, **context: Any) -> None:
    warnings.append({"message": message, **context})


def _read_json(path: Path, errors: list[dict[str, Any]], **context: Any) -> Any:
    try:
        return json.loads(path.read_bytes())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        _error(errors, f"Cannot read valid JSON: {exc}", file=str(path), **context)
        return None


def _safe_file(snapshot: Path, relative: object) -> Path | None:
    if not isinstance(relative, str) or not relative:
        return None
    posix = PurePosixPath(relative)
    if posix.is_absolute() or ".." in posix.parts or "\\" in relative:
        return None
    candidate = (snapshot / Path(*posix.parts)).resolve()
    if not candidate.is_relative_to(snapshot.resolve()):
        return None
    return candidate


def _valid_date(value: object, compact: bool = False) -> bool:
    if not isinstance(value, str):
        return False
    pattern = DATE_COMPACT if compact else DATE_DASHED
    if not pattern.fullmatch(value):
        return False
    try:
        datetime.strptime(value, "%Y%m%d" if compact else "%Y-%m-%d")
    except ValueError:
        return False
    return True


def _valid_score(value: object) -> bool:
    if value is None or value == "":
        return True
    try:
        Decimal(str(value))
    except (InvalidOperation, ValueError):
        return False
    return Decimal(str(value)).is_finite()


def _records(payload: object) -> list[dict[str, Any]] | None:
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = next(
            (payload[key] for key in ("results", "data", "rows", "records")
             if isinstance(payload.get(key), list)),
            None,
        )
    else:
        return None
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        return None
    return rows


def _check_record(
    record: dict[str, Any],
    dataset_id: str,
    expected_ccn: str,
    errors: list[dict[str, Any]],
    warnings: list[dict[str, Any]],
    record_index: int,
) -> None:
    spec = SOURCES[dataset_id]
    context = {"source_id": dataset_id, "record": record_index}
    missing = spec["required"] - record.keys()
    if missing:
        _error(errors, f"Missing required record fields: {sorted(missing)}", **context)
    extra = record.keys() - spec["required"]
    if extra:
        _warning(warnings, f"Additional record fields: {sorted(extra)}", **context)

    if spec["facility"] and record.get(CCN_FIELD) != expected_ccn:
        _error(errors, f"Record CCN must equal {expected_ccn!r}", **context)

    processing = record.get("processing_date")
    if processing not in (None, ""):
        compact = dataset_id == "qmdc-9999"
        if not _valid_date(processing, compact=compact):
            _error(errors, f"Invalid processing_date: {processing!r}", **context)

    if spec["period"] == "mds":
        period = record.get("measure_period")
        if not isinstance(period, str) or not MDS_PERIOD.fullmatch(period):
            _error(errors, f"Invalid MDS measure_period: {period!r}", **context)
    elif spec["period"] == "claims":
        period = record.get("measure_period")
        if not isinstance(period, str) or not CLAIMS_PERIOD.fullmatch(period):
            _error(errors, f"Invalid claims measure_period: {period!r}", **context)
        elif not (
            _valid_date(period[:8], compact=True)
            and _valid_date(period[9:], compact=True)
            and period[:8] <= period[9:]
        ):
            _error(errors, f"Invalid claims date range: {period!r}", **context)
    elif spec["period"] == "intervals":
        start = record.get("data_collection_period_from_date")
        end = record.get("data_collection_period_through_date")
        try:
            start_date = datetime.strptime(str(start), "%m/%d/%Y").date()
            end_date = datetime.strptime(str(end), "%m/%d/%Y").date()
            if start_date > end_date:
                raise ValueError("start date is after end date")
        except ValueError:
            _error(errors, f"Invalid collection interval: {start!r} through {end!r}", **context)

    for field in spec["scores"]:
        value = record.get(field)
        if not _valid_score(value):
            _error(errors, f"Non-numeric score in {field}: {value!r}", **context)


def validate_snapshot(
    snapshot_dir: str | Path,
    *,
    expected_ccn: str = "525554",
) -> dict[str, object]:
    """Validate an immutable CMS P0 snapshot without modifying its files."""
    snapshot = Path(snapshot_dir).expanduser().resolve()
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    checked_sources: list[str] = []

    if not re.fullmatch(r"\d{6}", expected_ccn):
        _error(errors, "Expected CCN must be a six-character string")
    manifest_path = snapshot / "manifest.json"
    manifest = _read_json(manifest_path, errors)
    if not isinstance(manifest, dict):
        manifest = {}

    if manifest.get("manifest_version") != 1:
        _error(errors, "Unsupported or missing manifest_version")
    if manifest.get("target_ccn") != expected_ccn:
        _error(errors, f"Manifest target_ccn must equal {expected_ccn!r}")
    retrieved = manifest.get("retrieved_at_utc")
    try:
        parsed = datetime.fromisoformat(retrieved.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("timestamp has no timezone")
    except (AttributeError, TypeError, ValueError):
        _error(errors, "retrieved_at_utc must be an offset-aware ISO-8601 timestamp")

    sources = manifest.get("sources")
    if not isinstance(sources, list):
        _error(errors, "Manifest sources must be a list")
        sources = []
    if manifest.get("source_count") != len(SOURCES) or len(sources) != len(SOURCES):
        _error(errors, f"Manifest must contain exactly {len(SOURCES)} sources")

    source_ids = [source.get("dataset_id") for source in sources if isinstance(source, dict)]
    counts = Counter(source_ids)
    for dataset_id in SOURCES:
        if counts[dataset_id] != 1:
            _error(errors, f"Dataset {dataset_id} must appear exactly once")
    for dataset_id in source_ids:
        if dataset_id not in SOURCES:
            _error(errors, f"Unapproved dataset in manifest: {dataset_id!r}")

    for source in sources:
        if not isinstance(source, dict):
            _error(errors, "Source manifest entry must be an object")
            continue
        dataset_id = source.get("dataset_id")
        if dataset_id not in SOURCES:
            continue
        checked_sources.append(dataset_id)
        spec = SOURCES[dataset_id]
        context = {"source_id": dataset_id}
        if source.get("source_name") != spec["name"]:
            _error(errors, "Source name does not match approved registry", **context)
        if source.get("identifier") != dataset_id:
            _error(errors, "Manifest source identifier mismatch", **context)
        if source.get("facility_level") is not spec["facility"]:
            _error(errors, "facility_level does not match approved source contract", **context)
        expected_filter = (
            {"property": CCN_FIELD, "operator": "=", "value": expected_ccn}
            if spec["facility"] else None
        )
        if source.get("ccn_filter") != expected_filter:
            _error(errors, "CCN filter does not match approved source contract", **context)

        metadata_path = _safe_file(snapshot, source.get("metadata_file"))
        if metadata_path is None:
            _error(errors, "Unsafe or missing metadata_file path", **context)
        else:
            raw = None
            try:
                raw = metadata_path.read_bytes()
            except OSError as exc:
                _error(
    errors,
    f"Cannot read metadata file: {exc}",
    file=str(metadata_path),
    **context,
)
            if raw is not None:
                if len(raw) != source.get("metadata_byte_size"):
                    _error(
    errors,
    "Metadata byte_size mismatch",
    file=str(metadata_path),
    **context,
)
                if _sha256(raw) != source.get("metadata_sha256"):
                    _error(errors, "Metadata SHA-256 mismatch", file=str(metadata_path), **context)
                try:
                    metadata = json.loads(raw)
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    metadata = None
                    _error(errors, f"Metadata is not valid JSON: {exc}", **context)
                if not isinstance(metadata, dict):
                    _error(errors, "Metadata must be a JSON object", **context)
                else:
                    if metadata.get("identifier") != dataset_id:
                        _error(errors, "Metadata identifier mismatch", **context)
                    if not isinstance(metadata.get("title"), str) or not metadata["title"].strip():
                        _error(errors, "Metadata title is missing", **context)

        pages = source.get("pages")
        if not isinstance(pages, list) or not pages:
            _error(errors, "Source must contain at least one page", **context)
            continue
        expected_offset = 0
        source_rows: list[dict[str, Any]] = []
        exact_rows: Counter[str] = Counter()
        natural_keys: Counter[tuple[object, ...]] = Counter()
        for page_index, page in enumerate(pages):
            if not isinstance(page, dict):
                _error(errors, "Page manifest entry must be an object", **context)
                continue
            page_context = {**context, "page": page_index}
            if page.get("offset") != expected_offset:
                _error(
    errors,
    f"Unexpected page offset; expected {expected_offset}",
    **page_context,
)
            page_path = _safe_file(snapshot, page.get("file"))
            if page_path is None:
                _error(errors, "Unsafe or missing page file path", **page_context)
                continue
            try:
                page_raw = page_path.read_bytes()
            except OSError as exc:
                _error(errors, f"Cannot read page file: {exc}", file=str(page_path), **page_context)
                continue
            if len(page_raw) != page.get("byte_size"):
                _error(errors, "Page byte_size mismatch", file=str(page_path), **page_context)
            if _sha256(page_raw) != page.get("sha256"):
                _error(errors, "Page SHA-256 mismatch", file=str(page_path), **page_context)
            try:
                payload = json.loads(page_raw)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                _error(errors, f"Page is not valid JSON: {exc}", **page_context)
                continue
            rows = _records(payload)
            if rows is None:
                _error(errors, "Page payload must contain a list of object records", **page_context)
                continue
            if len(rows) != page.get("row_count"):
                _error(errors, "Page row_count mismatch", **page_context)
            for index, row in enumerate(rows):
                _check_record(row, dataset_id, expected_ccn, errors, warnings, index)
                row_hash = _sha256(json.dumps(row, sort_keys=True, separators=(",", ":")).encode())
                exact_rows[row_hash] += 1
                if dataset_id in ("djen-97ju", "ijh5-nb2v"):
                    natural = tuple(
                        json.dumps(row.get(field), sort_keys=True)
                        for field in (
                            CCN_FIELD, "measure_code", "resident_type", "measure_period"
                        )
                    )
                    natural_keys[natural] += 1
                elif dataset_id == "4pq5-n9py":
                    natural_keys[(json.dumps(row.get(CCN_FIELD)),)] += 1
                source_rows.append(row)
            expected_offset += len(rows)

        if source.get("row_count") != len(source_rows):
            _error(errors, "Source row_count does not match page rows", **context)
        reported = source.get("reported_total")
        if reported is not None and reported != len(source_rows):
            _error(errors, "CMS reported_total does not match acquired rows", **context)
        if spec["facility"]:
            matches = sum(row.get(CCN_FIELD) == expected_ccn for row in source_rows)
            if source.get("ccn_match_count") != matches or matches != len(source_rows):
                _error(errors, "Facility CCN match count does not reconcile", **context)
        elif source.get("ccn_match_count") is not None:
            _error(errors, "Reference dataset must not have a CCN match count", **context)

        duplicate_rows = sum(count - 1 for count in exact_rows.values() if count > 1)
        if duplicate_rows:
            _warning(warnings, f"{duplicate_rows} exact duplicate row(s)", **context)
        duplicate_keys = sum(count - 1 for count in natural_keys.values() if count > 1)
        if duplicate_keys:
            _error(errors, f"{duplicate_keys} duplicate natural key(s)", **context)

        observed_fields = {field for row in source_rows for field in row}
        declared_schema = source.get("schema_fields")
        if not isinstance(declared_schema, list) or any(
            not isinstance(field, str) for field in declared_schema
        ):
            _error(errors, "Manifest schema_fields must be a list of field names", **context)
            declared_fields: set[str] = set()
        else:
            declared_fields = set(declared_schema)
        if observed_fields != declared_fields:
            _error(errors, "Manifest schema_fields does not match page records", **context)
        if len({tuple(sorted(row)) for row in source_rows}) > 1:
            _warning(warnings, "Record field sets vary within source", **context)
        if source.get("duplicate_record_count") != duplicate_rows:
            _error(errors, "Manifest duplicate_record_count does not match records", **context)
        manifest_dates = source.get("processing_dates")
        observed_dates = sorted({
            str(row["processing_date"]) for row in source_rows
            if row.get("processing_date") not in (None, "")
        })
        if manifest_dates != observed_dates:
            _error(errors, "Manifest processing_dates do not match page records", **context)

    status = "failed" if errors else "passed_with_warnings" if warnings else "passed"
    return {
        "status": status,
        "snapshot_dir": str(snapshot),
        "target_ccn": expected_ccn,
        "checked_source_ids": checked_sources,
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate an immutable CMS P0 snapshot offline.")
    parser.add_argument("--snapshot", required=True, help="Path to a completed CMS snapshot")
    parser.add_argument("--ccn", default="525554", help="Expected six-character CMS CCN")
    args = parser.parse_args(argv)
    report = validate_snapshot(args.snapshot, expected_ccn=args.ccn)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
