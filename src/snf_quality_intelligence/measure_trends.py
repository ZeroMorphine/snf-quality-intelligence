from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
from collections.abc import Sequence
from datetime import date, datetime
from pathlib import Path
from typing import Any

from snf_quality_intelligence.archive_comparability import (
    ArchiveComparisonError,
    compare_archive_vintages,
)

PRIMARY_SCORE_FIELDS = {
    "mds": "Four Quarter Average Score",
    "claims": "Adjusted Score",
}


def parse_measure_period(dataset: str, value: str) -> tuple[date, date]:
    """Parse the published reporting window without substituting collection dates."""
    if not isinstance(value, str):
        raise ValueError("Measure Period must be a string")

    if dataset == "mds":
        match = re.fullmatch(r"(\d{4})Q([1-4])-(\d{4})Q([1-4])", value)
        if match is None:
            raise ValueError(f"Invalid MDS Measure Period: {value!r}")

        start_year, start_quarter, end_year, end_quarter = map(int, match.groups())
        if (start_year, start_quarter) > (end_year, end_quarter):
            raise ValueError(f"MDS Measure Period ends before it starts: {value!r}")

        start_month = (start_quarter - 1) * 3 + 1
        end_month = end_quarter * 3
        return (
            date(start_year, start_month, 1),
            date(end_year, end_month, calendar.monthrange(end_year, end_month)[1]),
        )

    if dataset == "claims":
        match = re.fullmatch(r"(\d{8})-(\d{8})", value)
        if match is None:
            raise ValueError(f"Invalid claims Measure Period: {value!r}")
        start = datetime.strptime(match.group(1), "%Y%m%d").date()
        end = datetime.strptime(match.group(2), "%Y%m%d").date()
        if start > end:
            raise ValueError(f"Claims Measure Period ends before it starts: {value!r}")
        return start, end

    raise ValueError(f"Unsupported measure family: {dataset!r}")


def _period_value(snapshots: list[dict[str, Any]], field: str) -> tuple[str, str | None]:
    if any(snapshot["record_status"] != "unique" for snapshot in snapshots):
        return "ambiguous", None

    values = [
        (snapshot["scores"] or {}).get(field)
        for snapshot in snapshots
    ]
    if any(value is None or not str(value).strip() for value in values):
        if len(set(values)) > 1:
            return "publication_revised", None
        return "missing", None

    if len(set(values)) != 1:
        return "publication_revised", None
    return "stable", values[0]


def _snapshot_content_status(snapshots: list[dict[str, Any]]) -> str:
    if any(snapshot["record_status"] != "unique" for snapshot in snapshots):
        return "ambiguous"

    fields = (
        "descriptions",
        "scores",
        "footnotes",
        "used_in_quality_measure_five_star_rating",
    )
    signatures = {
        json.dumps({field: snapshot[field] for field in fields}, sort_keys=True)
        for snapshot in snapshots
    }
    return "unchanged" if len(signatures) == 1 else "revised"


def _overlapping_periods(observations: list[dict[str, Any]]) -> list[dict[str, str]]:
    overlaps = []
    for index, earlier in enumerate(observations):
        for later in observations[index + 1 :]:
            overlap_start = max(earlier["period_start"], later["period_start"])
            overlap_end = min(earlier["period_end"], later["period_end"])
            if overlap_start <= overlap_end:
                overlaps.append(
                    {
                        "first_period": earlier["measure_period"],
                        "second_period": later["measure_period"],
                        "overlap_start": overlap_start.isoformat(),
                        "overlap_end": overlap_end.isoformat(),
                    }
                )
    return overlaps


def _history_status(
    observations: list[dict[str, Any]],
    overlaps: list[dict[str, str]],
) -> str:
    if overlaps:
        return "overlapping_reporting_windows"
    if any(item["value_status"] != "stable" for item in observations):
        return "ambiguous_or_missing_values"
    if len(observations) == 1:
        if observations[0]["snapshot_count"] > 1:
            return "publication_revisions_only"
        return "single_reporting_period"
    return "multiple_non_overlapping_periods_observed"


def build_measure_trend_report(
    archives: Sequence[tuple[str, str | Path]],
    *,
    ccn: str,
) -> dict[str, Any]:
    """Build period-aware, measure-specific descriptive history from CMS archives."""
    if not archives:
        raise ValueError("At least one archive vintage is required")

    comparison = compare_archive_vintages(list(archives), ccn=ccn)
    series_by_family: dict[str, dict[tuple[str, str], dict[str, Any]]] = {
        "mds": {},
        "claims": {},
    }
    archive_inventory = []

    for archive in comparison["archives"]:
        dataset_inventory = {}
        for family in ("mds", "claims"):
            source = archive["datasets"][family]
            dataset_inventory[family] = {
                "present": source["present"],
                "row_count": source["row_count"],
                "unique_key_count": source["unique_key_count"],
                "duplicate_key_count": source["duplicate_key_count"],
            }

            if not source["present"]:
                continue

            primary_field = PRIMARY_SCORE_FIELDS[family]
            for summary in source["measure_summaries"]:
                measure_key = (summary["measure_code"], summary["resident_type"])
                measures = series_by_family[family]
                measure = measures.setdefault(
                    measure_key,
                    {
                        "source_family": family,
                        "measure_code": summary["measure_code"],
                        "resident_type": summary["resident_type"],
                        "descriptions": set(),
                        "primary_score_field": primary_field,
                        "periods": {},
                    },
                )
                measure["descriptions"].update(summary["descriptions"])

                period_label = summary["measure_period"]
                period = measure["periods"].get(period_label)
                if period is None:
                    period_start, period_end = parse_measure_period(family, period_label)
                    period = {
                        "measure_period": period_label,
                        "period_start": period_start,
                        "period_end": period_end,
                        "publication_snapshots": [],
                    }
                    measure["periods"][period_label] = period

                period["publication_snapshots"].append(
                    {
                        "vintage": archive["vintage"],
                        "archive_sha256": archive["sha256"],
                        "record_status": summary["record_status"],
                        "row_count": summary["row_count"],
                        "descriptions": summary["descriptions"],
                        "processing_dates": summary["processing_dates"],
                        "scores": summary["scores"],
                        "footnotes": summary["footnotes"],
                        "used_in_quality_measure_five_star_rating": (
                            summary["used_in_quality_measure_five_star_rating"]
                        ),
                    }
                )

        archive_inventory.append(
            {
                "vintage": archive["vintage"],
                "archive_sha256": archive["sha256"],
                "datasets": dataset_inventory,
            }
        )

    measure_series: dict[str, list[dict[str, Any]]] = {"mds": [], "claims": []}
    for family, measures in series_by_family.items():
        for key in sorted(measures):
            measure = measures[key]
            field = measure["primary_score_field"]
            observations = []
            for period in measure["periods"].values():
                snapshots = period["publication_snapshots"]
                snapshots.sort(key=lambda item: item["vintage"])
                value_status, primary_value = _period_value(snapshots, field)
                observations.append(
                    {
                        "measure_period": period["measure_period"],
                        "period_start": period["period_start"],
                        "period_end": period["period_end"],
                        "primary_value": primary_value,
                        "value_status": value_status,
                        "snapshot_content_status": _snapshot_content_status(snapshots),
                        "snapshot_count": len(snapshots),
                        "publication_snapshots": snapshots,
                    }
                )

            observations.sort(
                key=lambda item: (
                    item["period_start"],
                    item["period_end"],
                    item["measure_period"],
                )
            )
            overlaps = _overlapping_periods(observations)
            for observation in observations:
                observation["period_start"] = observation["period_start"].isoformat()
                observation["period_end"] = observation["period_end"].isoformat()
            measure_series[family].append(
                {
                    "source_family": family,
                    "measure_code": measure["measure_code"],
                    "resident_type": measure["resident_type"],
                    "descriptions": sorted(measure["descriptions"]),
                    "primary_score_field": field,
                    "specification_continuity_status": "not_assessed_by_task_0014",
                    "distinct_period_count": len(observations),
                    "publication_snapshot_count": sum(
                        item["snapshot_count"] for item in observations
                    ),
                    "history_status": _history_status(observations, overlaps),
                    "overlapping_periods": overlaps,
                    "observations": observations,
                }
            )

    return {
        "schema_version": "1.0",
        "target_ccn": ccn,
        "comparison_key": comparison["comparison_key"],
        "archive_inventory": archive_inventory,
        "measure_series": measure_series,
        "interpretation_limits": [
            (
                "Archive vintages and processing dates are publication metadata, "
                "not independent measure observations."
            ),
            (
                "Only exact reporting-period keys are grouped; collection intervals "
                "are never substituted for published Measure Period."
            ),
            (
                "Overlapping reporting windows are flagged and must not be treated "
                "as independent observations."
            ),
            (
                "A stable value means only that the selected published score is "
                "nonblank and unchanged across the captured snapshots."
            ),
            (
                "No score direction, deterioration threshold, statistical trend, "
                "forecast, or forecast eligibility is inferred."
            ),
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build measure-specific descriptive histories from CMS archive ZIPs."
    )
    parser.add_argument(
        "--archive",
        action="append",
        required=True,
        metavar="VINTAGE=ZIP",
        help="Archive date and ZIP path; repeat for each archive.",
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

        report = build_measure_trend_report(archive_args, ccn=args.ccn)
    except (ArchiveComparisonError, OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
