from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

TARGET_CCN = "525554"
BOUNDARY_CODES = {"401", "451", "479", "480", "481"}
ANNUAL_MDS_CODES = {"454", "472"}
QUARTER_SCORE_FIELDS = tuple(f"Q{i} Measure Score" for i in range(1, 5))
QUARTER_FOOTNOTE_FIELDS = tuple(
    f"Footnote for Q{i} Measure Score" for i in range(1, 5)
)
MDS_REQUIRED_FIELDS = {
    "CMS Certification Number (CCN)",
    "Measure Code",
    "Measure Description",
    "Resident type",
    *QUARTER_SCORE_FIELDS,
    *QUARTER_FOOTNOTE_FIELDS,
    "Four Quarter Average Score",
    "Footnote for Four Quarter Average Score",
    "Used in Quality Measure Five Star Rating",
    "Measure Period",
    "Processing Date",
}
CLAIMS_REQUIRED_FIELDS = {
    "CMS Certification Number (CCN)",
    "Measure Code",
    "Measure Description",
    "Resident type",
    "Adjusted Score",
    "Observed Score",
    "Expected Score",
    "Footnote for Score",
    "Used in Quality Measure Five Star Rating",
    "Measure Period",
    "Processing Date",
}


def _read_json(path: str | Path, *, label: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {label}: {exc}") from exc


def _iso_date(value: Any, field: str) -> date:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO date") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field} must use YYYY-MM-DD format")
    return parsed


def load_specification_boundaries(path: str | Path) -> dict[str, Any]:
    """Load the five measure boundaries reviewed in TASK-0007."""
    document = _read_json(path, label="measure specification boundaries")
    if not isinstance(document, Mapping):
        raise ValueError("Boundary configuration must be a JSON object")
    if document.get("schema_version") != "1.0":
        raise ValueError("Unsupported measure specification boundary schema")
    if document.get("target_ccn") != TARGET_CCN:
        raise ValueError(f"Boundary configuration must target CCN {TARGET_CCN}")

    entries = document.get("boundaries")
    if not isinstance(entries, list) or len(entries) != len(BOUNDARY_CODES):
        raise ValueError("Boundary config must contain exactly the five reviewed MDS boundaries")

    normalized = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ValueError("Each measure boundary must be an object")
        code = entry.get("measure_code")
        if not isinstance(code, str) or code not in BOUNDARY_CODES or code in seen:
            raise ValueError(
                "Boundary config must contain exactly the five reviewed MDS boundaries"
            )
        seen.add(code)
        effective = entry.get("effective_date")
        _iso_date(effective, f"Boundary {code} effective_date")
        versions = {}
        for side in ("before", "after"):
            value = entry.get(side)
            if not isinstance(value, Mapping):
                raise ValueError(f"Boundary {code} is missing {side} specification")
            reference = value.get("reference")
            version = value.get("version")
            if not all(isinstance(item, str) and item.strip() for item in (reference, version)):
                raise ValueError(f"Boundary {code} has invalid {side} specification")
            versions[side] = {"reference": reference, "version": version}
        reason = entry.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"Boundary {code} requires an evidence-based reason")
        normalized.append(
            {
                "measure_code": code,
                "effective_date": effective,
                **versions,
                "reason": reason,
            }
        )

    if seen != BOUNDARY_CODES:
        raise ValueError("Boundary config must contain exactly the five reviewed MDS boundaries")
    return {
        "schema_version": "1.0",
        "target_ccn": TARGET_CCN,
        "source_document": document.get("source_document"),
        "boundaries": sorted(normalized, key=lambda item: item["measure_code"]),
    }


def _load_measure_specifications() -> dict[tuple[str, str, str], dict[str, str]]:
    """Read measure lineage from the already-reviewed benchmark crosswalk."""
    path = Path(__file__).resolve().parents[2] / "config" / "benchmark_crosswalk.json"
    document = _read_json(path, label="benchmark crosswalk")
    if (
        not isinstance(document, Mapping)
        or document.get("schema_version") != "1.0"
        or document.get("target_ccn") != TARGET_CCN
    ):
        raise ValueError("Benchmark crosswalk schema or target CCN is invalid")
    entries = document.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Benchmark crosswalk must contain measure specification entries")

    specifications = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ValueError("Benchmark crosswalk entry must be an object")
        family = entry.get("source_family")
        code = entry.get("measure_code")
        resident_type = entry.get("resident_type")
        reference = entry.get("specification_reference")
        version = entry.get("specification_version")
        if family not in {"mds", "claims"} or not all(
            isinstance(value, str) and value.strip()
            for value in (code, resident_type, reference, version)
        ):
            raise ValueError("Benchmark crosswalk has incomplete specification metadata")
        key = (family, code, resident_type)
        if key in specifications:
            raise ValueError(f"Benchmark crosswalk contains duplicate measure metadata: {key}")
        specifications[key] = {
            "specification_reference": reference,
            "specification_version": version,
        }
    return specifications


def _quarter_ordinal(label: str) -> int:
    match = re.fullmatch(r"(\d{4})Q([1-4])", label)
    if match is None:
        raise ValueError(f"Invalid calendar quarter label: {label}")
    year, quarter = (int(part) for part in match.groups())
    if year < 1:
        raise ValueError(f"Invalid calendar quarter label: {label}")
    return year * 4 + quarter - 1


def _quarter_label(ordinal: int) -> str:
    year, quarter_index = divmod(ordinal, 4)
    if year < 1 or year > 9999:
        raise ValueError("MDS Measure Period contains an out-of-range calendar year")
    return f"{year:04d}Q{quarter_index + 1}"


def _quarter_dates(ordinal: int) -> tuple[str, str]:
    label = _quarter_label(ordinal)
    year = int(label[:4])
    quarter = int(label[-1])
    month = (quarter - 1) * 3 + 1
    start = date(year, month, 1)
    if quarter == 4:
        end = date(year, 12, 31)
    else:
        end = date(year, month + 3, 1) - timedelta(days=1)
    return start.isoformat(), end.isoformat()


def _mds_period(value: Any) -> list[tuple[str, str, str]]:
    if not isinstance(value, str):
        raise ValueError("MDS Measure Period must span exactly four contiguous quarters")
    match = re.fullmatch(r"(\d{4}Q[1-4])-(\d{4}Q[1-4])", value)
    if match is None:
        raise ValueError("MDS Measure Period must span exactly four contiguous quarters")
    first = _quarter_ordinal(match.group(1))
    last = _quarter_ordinal(match.group(2))
    if last - first != 3:
        raise ValueError("MDS Measure Period must span exactly four contiguous quarters")
    quarters = []
    for ordinal in range(first, last + 1):
        label = _quarter_label(ordinal)
        start, end = _quarter_dates(ordinal)
        quarters.append((label, start, end))
    return quarters


def _claims_period(value: Any) -> tuple[str, str]:
    if not isinstance(value, str):
        raise ValueError("Claims Measure Period must be a valid YYYYMMDD-YYYYMMDD range")
    match = re.fullmatch(r"(\d{8})-(\d{8})", value)
    if match is None:
        raise ValueError("Claims Measure Period must be a valid YYYYMMDD-YYYYMMDD range")
    try:
        start = date(int(match[1][:4]), int(match[1][4:6]), int(match[1][6:8]))
        end = date(int(match[2][:4]), int(match[2][4:6]), int(match[2][6:8]))
    except ValueError as exc:
        raise ValueError("Claims Measure Period must be a valid YYYYMMDD-YYYYMMDD range") from exc
    if start > end:
        raise ValueError("Claims Measure Period must be a valid YYYYMMDD-YYYYMMDD range")
    return start.isoformat(), end.isoformat()


def _specification(
    measure_code: str,
    period_start: str,
    period_end: str,
    boundaries: Mapping[str, Mapping[str, Any]],
    measure_specification: Mapping[str, str],
) -> dict[str, Any]:
    boundary = boundaries.get(measure_code)
    if boundary is None:
        reference = measure_specification["specification_reference"]
        version = measure_specification["specification_version"]
        return {
            "specification_reference": reference,
            "specification_version": version,
            "specification_segment": f"{reference}|{version}",
            "specification_boundary_status": "no_documented_boundary",
        }

    start = _iso_date(period_start, "period_start")
    end = _iso_date(period_end, "period_end")
    effective = _iso_date(boundary["effective_date"], "effective_date")
    before = boundary["before"]
    after = boundary["after"]
    if start < effective <= end:
        return {
            "specification_reference": f"{before['reference']} → {after['reference']}",
            "specification_version": f"{before['version']} → {after['version']}",
            "specification_segment": "crosses_boundary",
            "specification_boundary_status": "crosses_boundary",
        }
    selected = before if end < effective else after
    segment = f"{selected['reference']}|{selected['version']}"
    return {
        "specification_reference": selected["reference"],
        "specification_version": selected["version"],
        "specification_segment": segment,
        "specification_boundary_status": "before" if end < effective else "after",
    }


def _value_state(value: str) -> str:
    return "blank/missing" if value == "" else "present"


def _version_id(
    archive: Mapping[str, Any],
    dataset: str,
    occurrence: Mapping[str, Any],
    grain: str,
    period: str,
    slot: str | None,
) -> str:
    identity = {
        "archive_sha256": archive["sha256"],
        "source_vintage": archive["vintage"],
        "source_filename": archive["datasets"][dataset]["filename"],
        "source_row_number": occurrence["source_row_number"],
        "observation_grain": grain,
        "observation_period_label": period,
        "quarter_slot": slot,
        "raw_source_fields": occurrence["row"],
    }
    return hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def _make_version(
    archive: Mapping[str, Any],
    dataset: str,
    occurrence: Mapping[str, Any],
    *,
    grain: str,
    period_label: str,
    period_start: str,
    period_end: str,
    quarter_slot: str | None,
    raw_score: str,
    raw_footnote: str,
    specification: Mapping[str, Any] | None = None,
    raw_quarter_scores: Mapping[str, str] | None = None,
    raw_quarter_footnotes: Mapping[str, str] | None = None,
    quarter_value_state: str | None = None,
) -> dict[str, Any]:
    row = occurrence["row"]
    family = dataset
    spec = specification or {
        "specification_reference": None,
        "specification_version": None,
        "specification_segment": "not_applicable",
        "specification_boundary_status": "not_applicable",
    }
    version = {
        "version_id": _version_id(
            archive, dataset, occurrence, grain, period_label, quarter_slot
        ),
        "source_family": family,
        "ccn": row["CMS Certification Number (CCN)"],
        "measure_code": row["Measure Code"],
        "measure_description": row["Measure Description"],
        "resident_type": row["Resident type"],
        "observation_grain": grain,
        "observation_period_label": period_label,
        "period_start": period_start,
        "period_end": period_end,
        "original_measure_period": row["Measure Period"],
        "quarter_slot": quarter_slot,
        "raw_score": raw_score,
        "raw_footnote": raw_footnote,
        "raw_adjusted_score": row.get("Adjusted Score"),
        "raw_observed_score": row.get("Observed Score"),
        "raw_expected_score": row.get("Expected Score"),
        "raw_quarter_scores": dict(raw_quarter_scores or {}),
        "raw_quarter_footnotes": dict(raw_quarter_footnotes or {}),
        "value_state": _value_state(raw_score),
        "quarter_value_state": quarter_value_state,
        "source_vintage": archive["vintage"],
        "source_archive_path": archive["archive"],
        "source_archive_sha256": archive["sha256"],
        "source_filename": archive["datasets"][dataset]["filename"],
        "source_processing_date": row["Processing Date"],
        "source_row_number": occurrence["source_row_number"],
        "source_record_status": occurrence["duplicate_key_status"],
        "source_natural_key": dict(occurrence["natural_key"]),
        "raw_source_fields": dict(row),
        **spec,
    }
    if family == "claims":
        version["raw_score"] = row["Adjusted Score"]
        version["value_state"] = _value_state(row["Adjusted Score"])
        version["raw_footnote"] = row["Footnote for Score"]
    return version


def _validate_archive_data(archive_data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    if archive_data.get("target_ccn") != TARGET_CCN:
        raise ValueError(f"Archive data must target CCN {TARGET_CCN}")
    archives = archive_data.get("archives")
    if not isinstance(archives, list) or not archives:
        raise ValueError("Archive data must contain at least one archive")

    seen_vintages = set()
    for archive in archives:
        if not isinstance(archive, Mapping):
            raise ValueError("Each archive entry must be an object")
        vintage = archive.get("vintage")
        if not isinstance(vintage, str) or not vintage.strip() or vintage in seen_vintages:
            raise ValueError("Archive vintage labels must be non-empty and unique")
        seen_vintages.add(vintage)
        if not isinstance(archive.get("archive"), str) or not archive["archive"]:
            raise ValueError(f"Archive {vintage} is missing its ZIP path")
        digest = archive.get("sha256")
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-fA-F]{64}", digest) is None:
            raise ValueError(f"Archive {vintage} has an invalid SHA-256")
        datasets = archive.get("datasets")
        if not isinstance(datasets, Mapping):
            raise ValueError(f"Archive {vintage} is missing MDS/claims datasets")
        for family, required in (
            ("mds", MDS_REQUIRED_FIELDS),
            ("claims", CLAIMS_REQUIRED_FIELDS),
        ):
            source = datasets.get(family)
            if not isinstance(source, Mapping) or source.get("present") is not True:
                raise ValueError(f"Archive {vintage} is missing required {family.upper()} dataset")
            if not isinstance(source.get("filename"), str) or not source["filename"]:
                raise ValueError(f"Archive {vintage} {family.upper()} filename is missing")
            rows = source.get("rows")
            if not isinstance(rows, list) or source.get("row_count") != len(rows):
                raise ValueError(
                    f"Archive {vintage} {family.upper()} row count does not match rows"
                )
            for occurrence in rows:
                if not isinstance(occurrence, Mapping):
                    raise ValueError(
                        f"Archive {vintage} {family.upper()} occurrence must be an object"
                    )
                number = occurrence.get("source_row_number")
                if isinstance(number, bool) or not isinstance(number, int) or number < 2:
                    raise ValueError(
                        f"Archive {vintage} {family.upper()} source row number is invalid"
                    )
                if occurrence.get("duplicate_key_status") not in {
                    "unique",
                    "duplicate_key_ambiguous",
                }:
                    raise ValueError(
                        f"Archive {vintage} {family.upper()} duplicate status is invalid"
                    )
                row = occurrence.get("row")
                natural_key = occurrence.get("natural_key")
                if not isinstance(row, Mapping) or not isinstance(natural_key, Mapping):
                    raise ValueError(
                        f"Archive {vintage} {family.upper()} row or natural key is missing"
                    )
                missing = required - set(row)
                if missing:
                    raise ValueError(
                        f"Archive {vintage} {family.upper()} row is missing required fields: "
                        f"{', '.join(sorted(missing))}"
                    )
                if row["CMS Certification Number (CCN)"] != TARGET_CCN:
                    raise ValueError(f"Archive {vintage} contains a row for an unexpected CCN")
                expected_key = {
                    "Measure Code": row["Measure Code"],
                    "Resident type": row["Resident type"],
                    "Measure Period": row["Measure Period"],
                }
                if dict(natural_key) != expected_key or not all(expected_key.values()):
                    raise ValueError(
                        f"Archive {vintage} {family.upper()} natural key does not match row"
                    )
    return sorted(archives, key=lambda item: item["vintage"])


def build_measure_observation_versions(
    archive_data: Mapping[str, Any],
    boundaries: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """Expand source records into immutable, source-linked measure occurrences."""
    archives = _validate_archive_data(archive_data)
    if boundaries.get("schema_version") != "1.0" or boundaries.get("target_ccn") != TARGET_CCN:
        raise ValueError("Invalid measure specification boundary configuration")
    boundary_by_code = {
        entry["measure_code"]: entry for entry in boundaries.get("boundaries", [])
    }
    if set(boundary_by_code) != BOUNDARY_CODES:
        raise ValueError("Boundary config must contain exactly the five reviewed MDS boundaries")

    measure_specifications = _load_measure_specifications()
    versions: list[dict[str, Any]] = []
    for archive in archives:
        for occurrence in archive["datasets"]["mds"]["rows"]:
            row = occurrence["row"]
            code = row["Measure Code"]
            specification = measure_specifications.get(("mds", code, row["Resident type"]))
            if specification is None:
                raise ValueError(f"MDS measure {code} has no approved crosswalk specification")
            quarters = _mds_period(row["Measure Period"])
            quarter_scores = {
                f"Q{i}": row[field] for i, field in enumerate(QUARTER_SCORE_FIELDS, start=1)
            }
            quarter_footnotes = {
                f"Q{i}": row[field] for i, field in enumerate(QUARTER_FOOTNOTE_FIELDS, start=1)
            }
            annual = any(value == "28" for value in quarter_footnotes.values())
            if annual:
                if any(value != "" for value in quarter_scores.values()):
                    raise ValueError("MDS record has footnote 28 but contains a quarterly score")
                if code not in ANNUAL_MDS_CODES:
                    raise ValueError(
                        f"MDS measure {code} has footnote 28 without documented annual status"
                    )
                start = quarters[0][1]
                end = quarters[-1][2]
                spec = _specification(code, start, end, boundary_by_code, specification)
                versions.append(
                    _make_version(
                        archive,
                        "mds",
                        occurrence,
                        grain="mds_annual_period",
                        period_label=row["Measure Period"],
                        period_start=start,
                        period_end=end,
                        quarter_slot=None,
                        raw_score=row["Four Quarter Average Score"],
                        raw_footnote=row["Footnote for Four Quarter Average Score"],
                        specification=spec,
                        raw_quarter_scores=quarter_scores,
                        raw_quarter_footnotes=quarter_footnotes,
                        quarter_value_state="annual-quarter-unavailable",
                    )
                )
                continue

            for index, (label, start, end) in enumerate(quarters, start=1):
                slot = f"Q{index}"
                field = QUARTER_SCORE_FIELDS[index - 1]
                footnote_field = QUARTER_FOOTNOTE_FIELDS[index - 1]
                spec = _specification(code, start, end, boundary_by_code, specification)
                versions.append(
                    _make_version(
                        archive,
                        "mds",
                        occurrence,
                        grain="mds_quarter",
                        period_label=label,
                        period_start=start,
                        period_end=end,
                        quarter_slot=slot,
                        raw_score=row[field],
                        raw_footnote=row[footnote_field],
                        specification=spec,
                        raw_quarter_scores={slot: row[field]},
                        raw_quarter_footnotes={slot: row[footnote_field]},
                    )
                )

            start = quarters[0][1]
            end = quarters[-1][2]
            spec = _specification(code, start, end, boundary_by_code, specification)
            versions.append(
                _make_version(
                    archive,
                    "mds",
                    occurrence,
                    grain="mds_four_quarter_window",
                    period_label=row["Measure Period"],
                    period_start=start,
                    period_end=end,
                    quarter_slot=None,
                    raw_score=row["Four Quarter Average Score"],
                    raw_footnote=row["Footnote for Four Quarter Average Score"],
                    specification=spec,
                    raw_quarter_scores=quarter_scores,
                    raw_quarter_footnotes=quarter_footnotes,
                )
            )

        for occurrence in archive["datasets"]["claims"]["rows"]:
            row = occurrence["row"]
            code = row["Measure Code"]
            specification = measure_specifications.get(("claims", code, row["Resident type"]))
            if specification is None:
                raise ValueError(f"Claims measure {code} has no approved crosswalk specification")
            start, end = _claims_period(row["Measure Period"])
            versions.append(
                _make_version(
                    archive,
                    "claims",
                    occurrence,
                    grain="claims_reporting_period",
                    period_label=row["Measure Period"],
                    period_start=start,
                    period_end=end,
                    quarter_slot=None,
                    raw_score=row["Adjusted Score"],
                    raw_footnote=row["Footnote for Score"],
                    specification={
                        **specification,
                        "specification_segment": "not_applicable",
                        "specification_boundary_status": (
                            "claims_version_retained_not_temporally_segmented"
                        ),
                    },
                )
            )

    return sorted(
        versions,
        key=lambda item: (
            item["source_family"],
            item["measure_code"],
            item["resident_type"],
            item["observation_grain"],
            item["observation_period_label"],
            item["source_vintage"],
            item["source_row_number"],
            item["quarter_slot"] or "",
        ),
    )


def _comparison_signature(version: Mapping[str, Any]) -> tuple[Any, ...]:
    if version["source_family"] == "claims":
        return (
            version["raw_adjusted_score"],
            version["raw_observed_score"],
            version["raw_expected_score"],
            version["raw_footnote"],
        )
    if version["observation_grain"] == "mds_annual_period":
        return (
            version["raw_score"],
            version["raw_footnote"],
            tuple(sorted(version["raw_quarter_footnotes"].items())),
        )
    return (version["raw_score"], version["raw_footnote"])


def _canonical_base(
    group: Sequence[Mapping[str, Any]],
    status: str,
) -> dict[str, Any]:
    first = group[0]
    signatures_by_vintage: dict[str, set[tuple[Any, ...]]] = defaultdict(set)
    for item in group:
        signatures_by_vintage[item["source_vintage"]].add(_comparison_signature(item))
    cross_publication_conflict = (
        len(signatures_by_vintage) > 1
        and len({frozenset(value) for value in signatures_by_vintage.values()}) > 1
    )
    duplicate_sources = [
        item for item in group
        if item["source_record_status"] == "duplicate_key_ambiguous"
    ]
    same_publication_repeats = [
        vintage for vintage, count in Counter(item["source_vintage"] for item in group).items()
        if count > 1
    ]
    if status == "resolved":
        value_state = first["value_state"]
    elif status == "duplicate_key_ambiguous":
        value_state = "duplicate-key-ambiguous"
    else:
        value_state = "cross-publication-conflict"

    result = {
        "source_family": first["source_family"],
        "ccn": first["ccn"],
        "measure_code": first["measure_code"],
        "measure_description": first["measure_description"],
        "resident_type": first["resident_type"],
        "observation_grain": first["observation_grain"],
        "observation_period_label": first["observation_period_label"],
        "period_start": first["period_start"],
        "period_end": first["period_end"],
        "specification_reference": first["specification_reference"],
        "specification_version": first["specification_version"],
        "specification_segment": first["specification_segment"],
        "specification_boundary_status": first["specification_boundary_status"],
        "resolution_status": status,
        "value_state": value_state,
        "occurrence_count": len(group),
        "version_ids": [item["version_id"] for item in group],
        "source_vintages": sorted({item["source_vintage"] for item in group}),
        "archive_hashes": sorted({item["source_archive_sha256"] for item in group}),
        "source_files": sorted({item["source_filename"] for item in group}),
        "source_row_numbers": [
            {
                "vintage": item["source_vintage"],
                "filename": item["source_filename"],
                "row_number": item["source_row_number"],
            }
            for item in group
        ],
        "description_variants": sorted({item["measure_description"] for item in group}),
        "within_publication_duplicate": bool(duplicate_sources or same_publication_repeats),
        "has_cross_publication_conflict": cross_publication_conflict,
        "quarter_value_state": first["quarter_value_state"],
        "canonical_score": None,
        "canonical_footnote": None,
        "canonical_adjusted_score": None,
        "canonical_observed_score": None,
        "canonical_expected_score": None,
    }
    if first["source_family"] == "mds" and first["observation_grain"] == "mds_quarter":
        result["score_change_from_prior_quarter"] = None

    if status != "resolved":
        return result

    if first["source_family"] == "claims":
        result["canonical_adjusted_score"] = first["raw_adjusted_score"] or None
        result["canonical_observed_score"] = first["raw_observed_score"] or None
        result["canonical_expected_score"] = first["raw_expected_score"] or None
        result["canonical_footnote"] = first["raw_footnote"]
    else:
        result["canonical_score"] = first["raw_score"] or None
        result["canonical_footnote"] = first["raw_footnote"]
    return result


def _decimal(value: Any) -> Decimal | None:
    if not isinstance(value, str) or value == "":
        return None
    try:
        parsed = Decimal(value)
    except InvalidOperation:
        return None
    return parsed if parsed.is_finite() else None


def _add_quarter_differences(observations: list[dict[str, Any]]) -> None:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for item in observations:
        if item["source_family"] == "mds" and item["observation_grain"] == "mds_quarter":
            groups[
                (
                    item["measure_code"],
                    item["resident_type"],
                    item["specification_segment"],
                )
            ].append(item)

    for series in groups.values():
        by_ordinal = {
            _quarter_ordinal(item["observation_period_label"]): item for item in series
        }
        for ordinal, current in by_ordinal.items():
            previous = by_ordinal.get(ordinal - 1)
            if previous is None:
                continue
            if (
                current["resolution_status"] != "resolved"
                or previous["resolution_status"] != "resolved"
                or current["value_state"] != "present"
                or previous["value_state"] != "present"
                or current["canonical_footnote"] != ""
                or previous["canonical_footnote"] != ""
            ):
                continue
            current_value = _decimal(current["canonical_score"])
            previous_value = _decimal(previous["canonical_score"])
            if current_value is not None and previous_value is not None:
                current["score_change_from_prior_quarter"] = str(
                    current_value - previous_value
                )


def _add_claims_overlaps(observations: list[dict[str, Any]]) -> None:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for item in observations:
        if item["observation_grain"] == "claims_reporting_period":
            groups[(item["measure_code"], item["resident_type"])].append(item)

    for periods in groups.values():
        for current in periods:
            overlaps = [
                other["observation_period_label"]
                for other in periods
                if other is not current
                and date.fromisoformat(current["period_start"])
                <= date.fromisoformat(other["period_end"])
                and date.fromisoformat(current["period_end"])
                >= date.fromisoformat(other["period_start"])
            ]
            current["overlapping_period_labels"] = sorted(overlaps)


def resolve_measure_trend_observations(
    versions: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Resolve identical publication versions; expose duplicates and conflicts."""
    grouped: dict[tuple[str, str, str, str, str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for version in versions:
        key = (
            version["source_family"],
            version["ccn"],
            version["measure_code"],
            version["resident_type"],
            version["observation_grain"],
            version["observation_period_label"],
        )
        grouped[key].append(version)

    observations = []
    for key in sorted(grouped):
        group = sorted(
            grouped[key],
            key=lambda item: (
                item["source_vintage"],
                item["source_filename"],
                item["source_row_number"],
                item["version_id"],
            ),
        )
        signatures = {_comparison_signature(item) for item in group}
        same_publication_repeat = any(
            count > 1 for count in Counter(item["source_vintage"] for item in group).values()
        )
        duplicate = (
            same_publication_repeat
            or any(item["source_record_status"] == "duplicate_key_ambiguous" for item in group)
        )
        if duplicate:
            status = "duplicate_key_ambiguous"
        elif len(signatures) > 1:
            status = "cross_publication_conflict"
        else:
            status = "resolved"
        observations.append(_canonical_base(group, status))

    _add_claims_overlaps(observations)
    _add_quarter_differences(observations)
    return sorted(
        observations,
        key=lambda item: (
            item["source_family"],
            item["measure_code"],
            item["resident_type"],
            item["observation_grain"],
            item["period_start"],
            item["observation_period_label"],
        ),
    )
