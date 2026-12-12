from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import defaultdict
from collections.abc import Sequence
from itertools import combinations
from pathlib import Path
from typing import Any

CCN_COLUMN = "CMS Certification Number (CCN)"
KEY_COLUMNS = ("Measure Code", "Resident type", "Measure Period")
COMMON_COLUMNS = (*KEY_COLUMNS, "Measure Description", "Processing Date")
DATASET_FIELDS = {
    "mds": (
        "Q1 Measure Score",
        "Footnote for Q1 Measure Score",
        "Q2 Measure Score",
        "Footnote for Q2 Measure Score",
        "Q3 Measure Score",
        "Footnote for Q3 Measure Score",
        "Q4 Measure Score",
        "Footnote for Q4 Measure Score",
        "Four Quarter Average Score",
        "Footnote for Four Quarter Average Score",
        "Used in Quality Measure Five Star Rating",
    ),
    "claims": (
        "Adjusted Score",
        "Observed Score",
        "Expected Score",
        "Footnote for Score",
        "Used in Quality Measure Five Star Rating",
    ),
}


class ArchiveComparisonError(ValueError):
    """Raised when an archive or its measure CSV contract is invalid."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _member_for_dataset(
    archive: zipfile.ZipFile, dataset: str
) -> str | None:
    marker = f"qualitymsr_{dataset}"
    matches = [
        name
        for name in archive.namelist()
        if name.casefold().endswith(".csv") and marker in name.casefold()
    ]
    if len(matches) > 1:
        raise ArchiveComparisonError(
            f"Archive contains multiple {dataset.upper()} quality-measure CSVs: "
            f"{matches}"
        )
    return matches[0] if matches else None


INTERVAL_DATASET_ID = "qmdc-9999"
INTERVAL_FIELDS = (
    "Measure Code",
    "Measure Description",
    "Data Collection Period From Date",
    "Data Collection Period Through Date",
    "Measure Date Range",
    "Processing Date",
)


def _read_intervals(
    archive: zipfile.ZipFile, target_measure_codes: set[str]
) -> dict[str, Any]:
    matches = [
        name
        for name in archive.namelist()
        if name.casefold().endswith(".csv")
        and (
            INTERVAL_DATASET_ID in name.casefold()
            or "datacollectionintervals" in name.casefold()
        )
    ]
    if len(matches) > 1:
        raise ArchiveComparisonError(
            f"Archive contains multiple data collection interval CSVs: {matches}"
        )
    if not matches:
        return {
            "present": False,
            "filename": None,
            "source_row_count": 0,
            "matched_measure_codes": [],
            "unmatched_measure_codes": sorted(target_measure_codes),
            "matched_rows": [],
        }

    filename = matches[0]
    with archive.open(filename) as raw:
        with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
            reader = csv.DictReader(text)
            missing = [
                field for field in INTERVAL_FIELDS
                if field not in (reader.fieldnames or [])
            ]
            if missing:
                raise ArchiveComparisonError(
                    f"{filename} is missing data collection interval fields: "
                    f"{', '.join(missing)}"
                )

            source_row_count = 0
            matched_rows = []
            matched_codes = set()
            for raw_row in reader:
                source_row_count += 1
                row = {
                    field: (raw_row.get(field) or "").strip()
                    for field in INTERVAL_FIELDS
                }
                code = row["Measure Code"]
                if code in target_measure_codes:
                    matched_rows.append(row)
                    matched_codes.add(code)

    return {
        "present": True,
        "filename": filename,
        "source_row_count": source_row_count,
        "matched_measure_codes": sorted(matched_codes),
        "unmatched_measure_codes": sorted(target_measure_codes - matched_codes),
        "matched_rows": matched_rows,
        "filter_note": (
            "Matched by Measure Code to the target CCN's MDS/claims records; "
            "the interval dataset is not facility-level and was not CCN-filtered."
        ),
    }


def _read_dataset(
    archive: zipfile.ZipFile,
    member: str | None,
    dataset: str,
    ccn: str,
) -> tuple[
    dict[tuple[str, str, str], dict[str, str]],
    dict[str, Any],
    list[dict[str, Any]],
]:
    if member is None:
        return {}, {
            "present": False,
            "filename": None,
            "row_count": 0,
            "unique_key_count": 0,
            "duplicate_key_count": 0,
            "duplicate_row_count": 0,
            "duplicate_keys": [],
            "measure_codes": [],
            "measure_summaries": [],
        }, []

    required = (CCN_COLUMN, *COMMON_COLUMNS, *DATASET_FIELDS[dataset])
    grouped: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    occurrences: list[tuple[int, dict[str, str]]] = []
    row_count = 0

    try:
        with archive.open(member) as raw:
            with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
                reader = csv.DictReader(text)
                headers = reader.fieldnames or []
                missing = [field for field in required if field not in headers]
                if missing:
                    raise ArchiveComparisonError(
                        f"{member} is missing required {dataset.upper()} fields: "
                        f"{', '.join(missing)}"
                    )

                for source_row_number, raw_row in enumerate(reader, start=2):
                    if (raw_row.get(CCN_COLUMN) or "").strip() != ccn:
                        continue
                    row = {
                        key: (raw_row.get(key) or "").strip()
                        for key in required
                    }
                    key = tuple(row[column] for column in KEY_COLUMNS)
                    if any(not value for value in key):
                        raise ArchiveComparisonError(
                            f"{member} contains a target-facility row with a "
                            "blank measure code, resident type, or measure period"
                        )
                    grouped[key].append(row)
                    occurrences.append((source_row_number, row))
                    row_count += 1
    except ArchiveComparisonError:
        raise
    except (OSError, UnicodeDecodeError, csv.Error, KeyError) as exc:
        raise ArchiveComparisonError(
            f"Could not read {dataset.upper()} CSV {member}: {exc}"
        ) from exc

    duplicates = {
        key: rows for key, rows in grouped.items() if len(rows) > 1
    }
    occurrence_rows = []
    for source_row_number, row in occurrences:
        key = tuple(row[column] for column in KEY_COLUMNS)
        occurrence_rows.append(
            {
                "source_row_number": source_row_number,
                "natural_key": dict(zip(KEY_COLUMNS, key, strict=True)),
                "duplicate_key_status": (
                    "duplicate_key_ambiguous" if key in duplicates else "unique"
                ),
                "row": row,
            }
        )
    unique_rows = {
        key: rows[0] for key, rows in grouped.items() if len(rows) == 1
    }

    score_fields = tuple(
        field
        for field in DATASET_FIELDS[dataset]
        if not field.startswith("Footnote")
        and field != "Used in Quality Measure Five Star Rating"
    )
    footnote_fields = tuple(
        field for field in DATASET_FIELDS[dataset] if field.startswith("Footnote")
    )
    measure_groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    for key, rows in grouped.items():
        code, resident_type, period = key
        summary_key = (code, resident_type, period)
        entry = measure_groups.setdefault(
            summary_key,
            {
                "measure_code": code,
                "resident_type": resident_type,
                "descriptions": set(),
                "measure_period": period,
                "processing_dates": set(),
                "row_count": 0,
                "score_missing_counts": dict.fromkeys(score_fields, 0),
                "footnote_value_counts": {
                    field: defaultdict(int) for field in footnote_fields
                },
            },
        )
        for row in rows:
            if row["Measure Description"]:
                entry["descriptions"].add(row["Measure Description"])
            if row["Processing Date"]:
                entry["processing_dates"].add(row["Processing Date"])
            entry["row_count"] += 1
            for field in score_fields:
                if not row[field]:
                    entry["score_missing_counts"][field] += 1
            for field in footnote_fields:
                entry["footnote_value_counts"][field][row[field] or "(blank)"] += 1

    summaries = []
    for key in sorted(measure_groups):
        entry = measure_groups[key]
        rows = grouped[key]
        record = rows[0] if len(rows) == 1 else None
        summaries.append(
            {
                "measure_code": entry["measure_code"],
                "resident_type": entry["resident_type"],
                "descriptions": sorted(entry["descriptions"]),
                "measure_period": entry["measure_period"],
                "processing_dates": sorted(entry["processing_dates"]),
                "row_count": entry["row_count"],
                "record_status": "unique" if record is not None else "duplicate_key_ambiguous",
                "scores": (
                    {field: record[field] for field in score_fields}
                    if record is not None
                    else None
                ),
                "footnotes": (
                    {field: record[field] for field in footnote_fields}
                    if record is not None
                    else None
                ),
                "used_in_quality_measure_five_star_rating": (
                    record["Used in Quality Measure Five Star Rating"]
                    if record is not None
                    else None
                ),
                "score_missing_counts": entry["score_missing_counts"],
                "footnote_value_counts": {
                    field: dict(sorted(counts.items()))
                    for field, counts in entry["footnote_value_counts"].items()
                },
            }
        )

    duplicate_keys = [
        {
            "measure_code": key[0],
            "resident_type": key[1],
            "measure_period": key[2],
            "row_count": len(rows),
        }
        for key, rows in sorted(duplicates.items())
    ]
    summary = {
        "present": True,
        "filename": member,
        "row_count": row_count,
        "unique_key_count": len(unique_rows),
        "duplicate_key_count": len(duplicates),
        "duplicate_row_count": sum(len(rows) - 1 for rows in duplicates.values()),
        "duplicate_keys": duplicate_keys,
        "measure_codes": sorted({key[0] for key in grouped}),
        "measure_summaries": summaries,
    }
    return unique_rows, summary, occurrence_rows


def read_archive_measure_rows(
    archives: Sequence[tuple[str, str | Path]],
    *,
    ccn: str,
) -> dict[str, Any]:
    """Read all target-facility MDS and claims occurrences from complete archives.

    Source row numbers are CSV record numbers including the header as row 1.
    Duplicate natural keys remain present and are explicitly marked ambiguous.
    """
    if not isinstance(ccn, str) or len(ccn) != 6 or not ccn.isdigit():
        raise ValueError("CCN must be a six-character numeric string")
    if not archives:
        raise ValueError("At least one archive vintage is required")

    labels = [label for label, _ in archives]
    if any(not isinstance(label, str) or not label.strip() for label in labels):
        raise ValueError("Archive vintage labels must be non-empty strings")
    if len(labels) != len(set(labels)):
        raise ValueError("Archive vintage labels must be unique")

    report: dict[str, Any] = {"target_ccn": ccn, "archives": []}
    for vintage, archive_path in sorted(archives, key=lambda item: item[0]):
        path = Path(archive_path)
        if not path.is_file():
            raise ArchiveComparisonError(f"Archive file does not exist: {path}")

        archive_sha256 = _sha256(path)
        try:
            with zipfile.ZipFile(path) as archive:
                datasets: dict[str, dict[str, Any]] = {}
                for dataset in ("mds", "claims"):
                    member = _member_for_dataset(archive, dataset)
                    if member is None:
                        raise ArchiveComparisonError(
                            f"Archive {vintage} is missing required "
                            f"{dataset.upper()} quality-measure CSV"
                        )
                    _, summary, rows = _read_dataset(
                        archive, member, dataset, ccn
                    )
                    datasets[dataset] = {
                        "present": True,
                        "filename": member,
                        "row_count": summary["row_count"],
                        "rows": rows,
                    }
        except zipfile.BadZipFile as exc:
            raise ArchiveComparisonError(
                f"Invalid or corrupt ZIP archive: {path}"
            ) from exc

        if _sha256(path) != archive_sha256:
            raise ArchiveComparisonError(
                f"Archive changed while it was being read: {path}"
            )
        report["archives"].append(
            {
                "vintage": vintage,
                "archive": str(path),
                "sha256": archive_sha256,
                "datasets": datasets,
            }
        )

    return report


def _compare_pair(
    before_vintage: str,
    before: dict[str, Any],
    after_vintage: str,
    after: dict[str, Any],
    dataset: str,
) -> dict[str, Any] | None:
    before_data = before["datasets"][dataset]
    after_data = after["datasets"][dataset]
    if not before_data["present"] or not after_data["present"]:
        return None

    before_records = before["_records"][dataset]
    after_records = after["_records"][dataset]
    shared_keys = sorted(before_records.keys() & after_records.keys())
    score_and_metadata_fields = (
        *DATASET_FIELDS[dataset],
        "Measure Description",
    )
    changes = []
    processing_date_changes = []

    for key in shared_keys:
        old = before_records[key]
        new = after_records[key]
        changed_fields = {
            field: {"before": old[field], "after": new[field]}
            for field in score_and_metadata_fields
            if old[field] != new[field]
        }
        if changed_fields:
            changes.append(
                {
                    "measure_code": key[0],
                    "resident_type": key[1],
                    "measure_period": key[2],
                    "fields": changed_fields,
                }
            )
        if old["Processing Date"] != new["Processing Date"]:
            processing_date_changes.append(
                {
                    "measure_code": key[0],
                    "resident_type": key[1],
                    "measure_period": key[2],
                    "before": old["Processing Date"],
                    "after": new["Processing Date"],
                }
            )

    return {
        "dataset": dataset,
        "before_vintage": before_vintage,
        "after_vintage": after_vintage,
        "shared_record_count": len(shared_keys),
        "before_only_record_count": len(before_records.keys() - after_records.keys()),
        "after_only_record_count": len(after_records.keys() - before_records.keys()),
        "changed_record_count": len(changes),
        "unchanged_record_count": len(shared_keys) - len(changes),
        "before_duplicate_key_count": before_data["duplicate_key_count"],
        "after_duplicate_key_count": after_data["duplicate_key_count"],
        "changes": changes,
        "processing_date_change_count": len(processing_date_changes),
        "processing_date_changes": processing_date_changes,
    }


def compare_archive_vintages(
    archives: list[tuple[str, str | Path]],
    *,
    ccn: str,
) -> dict[str, Any]:
    """Compare target-facility measure rows across dated CMS archive ZIPs.

    Matching uses the exact (Measure Code, Resident type, Measure Period) key.
    Score/footnote changes are reported separately from file Processing Date
    changes. Duplicate keys are summarized and excluded from pairwise matches.
    """
    if not isinstance(ccn, str) or len(ccn) != 6 or not ccn.isdigit():
        raise ValueError("CCN must be a six-character numeric string")
    if not archives:
        raise ValueError("At least one archive vintage is required")

    archives = sorted(archives, key=lambda item: item[0])
    labels = [label for label, _ in archives]
    if len(labels) != len(set(labels)):
        raise ValueError("Archive vintage labels must be unique")

    report: dict[str, Any] = {
        "target_ccn": ccn,
        "comparison_key": list(KEY_COLUMNS),
        "score_fields": {
            dataset: list(fields) for dataset, fields in DATASET_FIELDS.items()
        },
        "archives": [],
        "comparisons": [],
    }

    for vintage, archive_path in archives:
        path = Path(archive_path)
        if not path.is_file():
            raise ArchiveComparisonError(f"Archive file does not exist: {path}")
        try:
            with zipfile.ZipFile(path) as archive:
                records: dict[str, dict[tuple[str, str, str], dict[str, str]]] = {}
                datasets: dict[str, dict[str, Any]] = {}
                for dataset in ("mds", "claims"):
                    member = _member_for_dataset(archive, dataset)
                    unique, summary, _ = _read_dataset(
                        archive, member, dataset, ccn
                    )
                    records[dataset] = unique
                    datasets[dataset] = summary

                target_measure_codes = {
                    code
                    for dataset in ("mds", "claims")
                    for code in datasets[dataset]["measure_codes"]
                }
                datasets["data_collection_intervals"] = _read_intervals(
                    archive, target_measure_codes
                )
        except zipfile.BadZipFile as exc:
            raise ArchiveComparisonError(f"Invalid ZIP archive: {path}") from exc

        report_archive = {
            "vintage": vintage,
            "archive": str(path),
            "sha256": _sha256(path),
            "datasets": datasets,
            "_records": records,
        }
        report["archives"].append(report_archive)

    for before, after in combinations(report["archives"], 2):
        for dataset in ("mds", "claims"):
            comparison = _compare_pair(
                before["vintage"], before, after["vintage"], after, dataset
            )
            if comparison is not None:
                report["comparisons"].append(comparison)

    for archive in report["archives"]:
        archive.pop("_records")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare target-facility records across dated CMS archive ZIPs."
    )
    parser.add_argument(
        "--archive",
        action="append",
        required=True,
        metavar="VINTAGE=ZIP",
        help="Archive date and ZIP path; repeat once for each archive.",
    )
    parser.add_argument("--ccn", default="525554", help="Six-character CMS CCN.")
    args = parser.parse_args(argv)

    try:
        archive_args = []
        for value in args.archive:
            if "=" not in value:
                raise ValueError("Use --archive YYYY-MM-DD=/path/to/archive.zip")
            vintage, path = value.split("=", 1)
            if not vintage or not path:
                raise ValueError("Use --archive YYYY-MM-DD=/path/to/archive.zip")
            archive_args.append((vintage, path))
        report = compare_archive_vintages(archive_args, ccn=args.ccn)
    except (ArchiveComparisonError, OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
