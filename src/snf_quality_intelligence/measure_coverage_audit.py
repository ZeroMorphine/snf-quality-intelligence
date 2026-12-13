from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import duckdb

TARGET_CCN = "525554"
RISK_ADJUSTMENT_UPDATES = {"scheduled_risk_adjustment_update_2027": "2027-01-01"}
REQUIRED_TABLES = {
    "measure_observation_versions",
    "measure_trend_observations",
    "measure_trend_run_metadata",
}
OBSERVATION_COLUMNS = {
    "source_family",
    "ccn",
    "measure_code",
    "resident_type",
    "observation_grain",
    "observation_period_label",
    "period_start",
    "period_end",
    "specification_segment",
    "specification_boundary_status",
    "resolution_status",
    "value_state",
    "canonical_score",
    "canonical_footnote",
    "score_change_from_prior_quarter",
    "overlapping_period_labels_json",
}
VERSION_COLUMNS = {"ccn", "version_id"}
RUN_COLUMNS = {
    "run_id",
    "created_at_utc",
    "validation_status",
    "target_ccn",
    "source_database_sha256_before",
    "source_database_sha256_after",
    "version_count",
    "observation_count",
    "source_tables_unchanged",
}
OBSERVATION_SELECT = (
    "source_family, ccn, measure_code, measure_description, resident_type, "
    "observation_grain, observation_period_label, period_start, period_end, "
    "specification_reference, specification_version, specification_segment, "
    "specification_boundary_status, resolution_status, value_state, "
    "canonical_score, canonical_footnote, score_change_from_prior_quarter, "
    "overlapping_period_labels_json"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path, *, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _table_columns(connection: Any, table: str) -> set[str]:
    rows = connection.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'main' AND table_name = ?
        """,
        [table],
    ).fetchall()
    return {row[0] for row in rows}


def _quarter_ordinal(label: str) -> int:
    match = re.fullmatch(r"(\d{4})Q([1-4])", label)
    if match is None:
        raise ValueError(f"Invalid MDS quarter label in trend database: {label!r}")
    year, quarter = (int(value) for value in match.groups())
    return year * 4 + quarter - 1


def _json_list(value: str | None, *, label: str) -> list[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} contains invalid JSON") from exc
    if not isinstance(parsed, list):
        raise ValueError(f"{label} must contain a JSON array")
    if any(not isinstance(item, str) for item in parsed):
        raise ValueError(f"{label} must contain only strings")
    return parsed


def _policy_maps(
    config_dir: Path,
) -> tuple[
    dict[tuple[str, str, str], dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    crosswalk = _read_json(config_dir / "benchmark_crosswalk.json", label="measure crosswalk")
    policy = _read_json(
        config_dir / "measure_deterioration_policy.json",
        label="measure deterioration policy",
    )
    boundaries = _read_json(
        config_dir / "measure_specification_boundaries.json",
        label="measure specification boundaries",
    )
    for label, document in (
        ("measure crosswalk", crosswalk),
        ("measure deterioration policy", policy),
        ("measure specification boundaries", boundaries),
    ):
        if document.get("target_ccn") != TARGET_CCN:
            raise ValueError(f"{label} must target CCN {TARGET_CCN}")

    crosswalk_entries = crosswalk.get("entries")
    policy_entries = policy.get("measures")
    boundary_entries = boundaries.get("boundaries")
    if not isinstance(crosswalk_entries, list) or not isinstance(policy_entries, list):
        raise ValueError("Measure crosswalk or deterioration policy entries are missing")
    if not isinstance(boundary_entries, list):
        raise ValueError("Measure specification boundaries are missing")

    crosswalk_map: dict[tuple[str, str, str], dict[str, Any]] = {}
    for item in crosswalk_entries:
        if not isinstance(item, Mapping):
            raise ValueError("Measure crosswalk entries must be objects")
        key = (item.get("source_family"), item.get("measure_code"), item.get("resident_type"))
        if (
            not all(isinstance(value, str) and value.strip() for value in key)
            or key in crosswalk_map
        ):
            raise ValueError(f"Measure crosswalk contains an invalid or duplicate key: {key}")
        crosswalk_map[key] = dict(item)

    policy_map: dict[tuple[str, str, str], dict[str, Any]] = {}
    for item in policy_entries:
        if not isinstance(item, Mapping):
            raise ValueError("Measure policy entries must be objects")
        key = (item.get("source_family"), item.get("measure_code"), item.get("resident_type"))
        if (
            not all(isinstance(value, str) and value.strip() for value in key)
            or key in policy_map
        ):
            raise ValueError(f"Measure policy contains an invalid or duplicate key: {key}")
        policy_map[key] = dict(item)

    if set(crosswalk_map) != set(policy_map):
        missing_policy = sorted(set(crosswalk_map) - set(policy_map))
        missing_crosswalk = sorted(set(policy_map) - set(crosswalk_map))
        raise ValueError(
            "Measure crosswalk and policy keys differ; "
            f"missing_policy={missing_policy}; missing_crosswalk={missing_crosswalk}"
        )
    if len(policy_map) != 21:
        raise ValueError(f"Expected 21 configured measure policies, found {len(policy_map)}")

    measures = []
    for key in sorted(policy_map):
        item = policy_map[key]
        crosswalk_item = crosswalk_map[key]
        measures.append(
            {
                "source_family": key[0],
                "measure_code": key[1],
                "resident_type": key[2],
                "measure_label": item.get("measure_label")
                or crosswalk_item.get("measure_description"),
                "value_unit": item.get("value_unit") or crosswalk_item.get("unit"),
                "specification_reference": item.get("specification_reference"),
                "specification_version": item.get("specification_version"),
                "direction_status": item.get("direction_status"),
                "forecast_disposition": item.get("forecast_disposition"),
                "meaningful_change_threshold": item.get("meaningful_change_threshold"),
                "history_requirement": item.get("history_requirement"),
                "chronological_validation": item.get("chronological_validation"),
                "reason_codes": item.get("reason_codes", []),
                "series_notes": item.get("series_notes", []),
                "measure_lifecycle": item.get("measure_lifecycle"),
            }
        )

    timeline = []
    for item in boundary_entries:
        if not isinstance(item, Mapping):
            raise ValueError("Measure boundary entries must be objects")
        timeline.append(
            {
                "event_type": "specification_boundary",
                "measure_code": item.get("measure_code"),
                "effective_date": item.get("effective_date"),
                "before": item.get("before"),
                "after": item.get("after"),
                "description": item.get("reason"),
                "source": "config/measure_specification_boundaries.json",
            }
        )
    for item in policy_entries:
        lifecycle = item.get("measure_lifecycle")
        if isinstance(lifecycle, Mapping):
            timeline.append(
                {
                    "event_type": "measure_lifecycle",
                    "measure_code": item.get("measure_code"),
                    "effective_date": lifecycle.get("effective_date"),
                    "status": lifecycle.get("status"),
                    "description": lifecycle.get("effect"),
                    "source": "config/measure_deterioration_policy.json",
                }
            )
        for reason, effective_date in RISK_ADJUSTMENT_UPDATES.items():
            if reason in item.get("reason_codes", []):
                timeline.append(
                    {
                        "event_type": "scheduled_risk_adjustment_update",
                        "measure_code": item.get("measure_code"),
                        "effective_date": effective_date,
                        "description": (
                            "CMS MDS V19 risk-adjustment recalibration; retain the "
                            "pre- and post-effective-date measure segments separately."
                        ),
                        "source": "config/measure_deterioration_policy.json",
                    }
                )
    timeline.sort(
        key=lambda item: (
            str(item.get("effective_date") or ""),
            str(item.get("measure_code") or ""),
            str(item.get("event_type") or ""),
        )
    )
    return {key: policy_map[key] for key in policy_map}, timeline, measures


def _displayable_quarter(row: Mapping[str, Any]) -> bool:
    return (
        row["resolution_status"] == "resolved"
        and row["value_state"] == "present"
        and row["canonical_score"] is not None
        and row["specification_boundary_status"] != "crosses_boundary"
    )


def _risk_adjustment_segment(
    row: Mapping[str, Any],
    effective_dates: Sequence[str],
) -> int | None:
    """Return the adjustment era, or None when one quarter straddles an update."""
    if not effective_dates:
        return 0
    try:
        period_start = date.fromisoformat(str(row["period_start"])[:10])
        period_end = date.fromisoformat(str(row["period_end"])[:10])
        boundaries = sorted(date.fromisoformat(value) for value in effective_dates)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("MDS quarter has invalid dates for risk-adjustment segmentation") from exc
    if period_start > period_end:
        raise ValueError("MDS quarter period_start is after period_end")

    segment = 0
    for boundary in boundaries:
        if period_start < boundary <= period_end:
            return None
        if period_start >= boundary:
            segment += 1
    return segment


def _quarter_summary(
    rows: Sequence[Mapping[str, Any]],
    risk_adjustment_effective_dates: Sequence[str] = (),
) -> dict[str, Any]:
    by_period: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        key = (
            str(row["specification_segment"]),
            str(row["observation_period_label"]),
        )
        by_period[key].append(row)

    duplicate_period_keys = sum(len(items) > 1 for items in by_period.values())
    displayable: list[tuple[Mapping[str, Any], int]] = []
    risk_adjustment_boundary_count = 0
    for items in by_period.values():
        if len(items) != 1 or not _displayable_quarter(items[0]):
            continue
        risk_segment = _risk_adjustment_segment(
            items[0], risk_adjustment_effective_dates
        )
        if risk_segment is None:
            risk_adjustment_boundary_count += 1
        else:
            displayable.append((items[0], risk_segment))

    grouped: dict[tuple[str, int], list[tuple[int, Mapping[str, Any]]]] = defaultdict(list)
    for row, risk_segment in displayable:
        key = (str(row["specification_segment"]), risk_segment)
        grouped[key].append(
            (_quarter_ordinal(str(row["observation_period_label"])), row)
        )

    connected_segments = 0
    longest_consecutive_points = 0
    missing_quarters = 0
    all_quarters: list[tuple[int, str]] = []
    adjacent_differences = 0
    for points in grouped.values():
        points.sort(key=lambda item: item[0])
        if not points:
            continue
        all_quarters.extend(
            (ordinal, str(row["observation_period_label"]))
            for ordinal, row in points
        )
        run_length = 1
        for index in range(1, len(points)):
            ordinal, row = points[index]
            previous_ordinal = points[index - 1][0]
            if ordinal == previous_ordinal + 1:
                run_length += 1
                if row["score_change_from_prior_quarter"] is not None:
                    adjacent_differences += 1
            else:
                if run_length >= 2:
                    connected_segments += 1
                longest_consecutive_points = max(longest_consecutive_points, run_length)
                run_length = 1
        if run_length >= 2:
            connected_segments += 1
        longest_consecutive_points = max(longest_consecutive_points, run_length)
        missing_quarters += max(0, points[-1][0] - points[0][0] + 1 - len(points))

    footnoted_points = sum(bool(row["canonical_footnote"]) for row, _ in displayable)
    conflict_or_duplicate = sum(
        row["resolution_status"] in {"cross_publication_conflict", "duplicate_key_ambiguous"}
        for row in rows
    )
    blank_or_missing = sum(row["value_state"] == "blank/missing" for row in rows)
    boundary_count = sum(
        row["specification_boundary_status"] == "crosses_boundary" for row in rows
    )
    if not displayable:
        display_state = "no_displayable_points"
    elif connected_segments:
        display_state = "consecutive_quarter_segments_available"
    elif len(displayable) == 1:
        display_state = "single_point_only"
    else:
        display_state = "nonconsecutive_points_only"

    labels = [label for _, label in all_quarters]
    return {
        "canonical_quarter_observations": len(rows),
        "displayable_points": len(displayable),
        "footnoted_points": footnoted_points,
        "unfootnoted_points": len(displayable) - footnoted_points,
        "connected_segments": connected_segments,
        "longest_consecutive_points": longest_consecutive_points,
        "adjacent_score_differences_available": adjacent_differences,
        "specification_segments": len(
            {str(row["specification_segment"]) for row, _ in displayable}
        ),
        "risk_adjustment_segments": (
            len({segment for _, segment in displayable})
            if risk_adjustment_effective_dates
            else 0
        ),
        "risk_adjustment_boundary_observations": risk_adjustment_boundary_count,
        "cross_boundary_observations": boundary_count,
        "conflict_or_duplicate_observations": conflict_or_duplicate,
        "blank_or_missing_observations": blank_or_missing,
        "duplicate_period_keys": duplicate_period_keys,
        "missing_quarters_between_displayable_points": missing_quarters,
        "first_displayable_quarter": min(labels, key=_quarter_ordinal) if labels else None,
        "latest_displayable_quarter": max(labels, key=_quarter_ordinal) if labels else None,
        "display_state": display_state,
        "display_rule": (
            "Render consecutive points only within the same specification and "
            "risk-adjustment segment; annotate footnoted points and preserve gaps."
        ),
    }


def _grain_summary(rows: Sequence[Mapping[str, Any]], grain: str) -> dict[str, Any]:
    selected = [row for row in rows if row["observation_grain"] == grain]
    return {
        "periods": len(selected),
        "resolved_periods": sum(row["resolution_status"] == "resolved" for row in selected),
        "displayable_periods": sum(
            row["resolution_status"] == "resolved"
            and row["value_state"] == "present"
            and row["canonical_score"] is not None
            for row in selected
        ),
        "footnoted_periods": sum(bool(row["canonical_footnote"]) for row in selected),
        "cross_boundary_periods": sum(
            row["specification_boundary_status"] == "crosses_boundary" for row in selected
        ),
    }


def _measure_result(
    measure: Mapping[str, Any],
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    by_resolution = Counter(str(row["resolution_status"]) for row in rows)
    by_value_state = Counter(str(row["value_state"]) for row in rows)
    by_grain = Counter(str(row["observation_grain"]) for row in rows)
    overlaps = [
        label
        for row in rows
        if row["observation_grain"] == "claims_reporting_period"
        for label in _json_list(
            row["overlapping_period_labels_json"],
            label=f"claims overlap list for measure {measure['measure_code']}",
        )
    ]
    quarterly = [row for row in rows if row["observation_grain"] == "mds_quarter"]
    risk_adjustment_effective_dates = [
        effective_date
        for reason, effective_date in RISK_ADJUSTMENT_UPDATES.items()
        if reason in measure.get("reason_codes", [])
    ]
    annual = _grain_summary(rows, "mds_annual_period")
    rolling = _grain_summary(rows, "mds_four_quarter_window")
    claims = _grain_summary(rows, "claims_reporting_period")
    return {
        **dict(measure),
        "observation_summary": {
            "total": len(rows),
            "coverage_state": "observations_present" if rows else "no_observations",
            "by_grain": dict(sorted(by_grain.items())),
            "by_resolution_status": dict(sorted(by_resolution.items())),
            "by_value_state": dict(sorted(by_value_state.items())),
        },
        "quarter_trajectory": _quarter_summary(quarterly, risk_adjustment_effective_dates),
        "annual_history": {
            **annual,
            "display_rule": (
                "Keep annual-only observations as discrete annual points; "
                "do not expand to quarters."
            ),
        },
        "rolling_window_context": {
            **rolling,
            "display_rule": (
                "Show as separate published rolling-window context; "
                "do not connect overlapping windows or calculate deltas."
            ),
        },
        "claims_history": {
            **claims,
            "exact_reporting_periods": claims["periods"],
            "periods_with_overlaps": sum(
                bool(_json_list(
                    row["overlapping_period_labels_json"],
                    label=f"claims overlap list for measure {measure['measure_code']}",
                ))
                for row in rows
                if row["observation_grain"] == "claims_reporting_period"
            ),
            "overlap_references": len(overlaps),
            "quarterization": "prohibited",
            "period_to_period_delta": "prohibited",
            "display_rule": (
                "Display exact published date ranges and overlap annotations; "
                "never quarterize or calculate period deltas."
            ),
        },
    }


def audit_measure_coverage(
    database_path: str | Path,
    *,
    config_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Read the accepted TASK-0014 derivative and report per-measure descriptive coverage."""
    database = Path(database_path).expanduser().resolve()
    repository_root = Path(__file__).resolve().parents[2]
    config_path = (
        Path(config_dir).expanduser().resolve()
        if config_dir is not None
        else repository_root / "config"
    )
    if not database.is_file():
        raise FileNotFoundError(f"TASK-0014 trend database does not exist: {database}")
    if database.is_relative_to(repository_root):
        raise ValueError("Trend database must remain outside the Git repository")

    policy_map, timeline, measures = _policy_maps(config_path)
    before_hash = _sha256(database)
    connection = duckdb.connect(str(database), read_only=True)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                """
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'main' AND table_type = 'BASE TABLE'
                """
            ).fetchall()
        }
        missing_tables = REQUIRED_TABLES - tables
        if missing_tables:
            raise ValueError(
                "Database is missing required trend tables: "
                + ", ".join(sorted(missing_tables))
            )
        for table, required in (
            ("measure_observation_versions", VERSION_COLUMNS),
            ("measure_trend_observations", OBSERVATION_COLUMNS),
            ("measure_trend_run_metadata", RUN_COLUMNS),
        ):
            missing_columns = required - _table_columns(connection, table)
            if missing_columns:
                raise ValueError(
                    f"{table} is missing required columns: {', '.join(sorted(missing_columns))}"
                )

        metadata_rows = connection.execute(
            """
            SELECT run_id, created_at_utc, validation_status, target_ccn,
                   source_database_sha256_before, source_database_sha256_after,
                   version_count, observation_count, source_tables_unchanged
            FROM measure_trend_run_metadata
            ORDER BY created_at_utc DESC
            """
        ).fetchall()
        if len(metadata_rows) != 1:
            raise ValueError(
                "Expected exactly one TASK-0014 trend-run metadata row; "
                f"found {len(metadata_rows)}"
            )
        metadata = dict(
            zip(
                (
                    "run_id",
                    "created_at_utc",
                    "validation_status",
                    "target_ccn",
                    "source_database_sha256_before",
                    "source_database_sha256_after",
                    "version_count",
                    "observation_count",
                    "source_tables_unchanged",
                ),
                metadata_rows[0],
                strict=True,
            )
        )
        if metadata["target_ccn"] != TARGET_CCN:
            raise ValueError(f"Trend database metadata must target CCN {TARGET_CCN}")
        if metadata["validation_status"] != "passed":
            raise ValueError("Trend database run metadata is not marked passed")
        if metadata["source_tables_unchanged"] is not True:
            raise ValueError("Trend database source-table invariance was not verified")
        if (
            not metadata["source_database_sha256_before"]
            or metadata["source_database_sha256_before"]
            != metadata["source_database_sha256_after"]
        ):
            raise ValueError("TASK-0013 source database hash invariance was not verified")

        rows = connection.execute(
            f"""
            SELECT {OBSERVATION_SELECT}
            FROM measure_trend_observations
            WHERE ccn = ?
            ORDER BY source_family, measure_code, resident_type,
                     observation_grain, period_start, observation_period_label
            """,
            [TARGET_CCN],
        ).fetchall()
        columns = [item[0] for item in connection.description]
        observations = [dict(zip(columns, row, strict=True)) for row in rows]
        version_count = connection.execute(
            "SELECT COUNT(*) FROM measure_observation_versions WHERE ccn = ?",
            [TARGET_CCN],
        ).fetchone()[0]
    finally:
        connection.close()
    after_hash = _sha256(database)
    if before_hash != after_hash:
        raise RuntimeError("Trend database SHA-256 changed during read-only coverage audit")

    if metadata["observation_count"] != len(observations):
        raise ValueError(
            "Trend database metadata observation_count does not match the target-facility rows"
        )
    if metadata["version_count"] != version_count:
        raise ValueError(
            "Trend database metadata version_count does not match the target-facility rows"
        )

    observations_by_key: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    resolution_counts: Counter[str] = Counter()
    grain_counts: Counter[str] = Counter()
    value_state_counts: Counter[str] = Counter()
    for row in observations:
        key = (row["source_family"], row["measure_code"], row["resident_type"])
        if key not in policy_map:
            continue
        observations_by_key[key].append(row)
        resolution_counts[str(row["resolution_status"])] += 1
        grain_counts[str(row["observation_grain"])] += 1
        value_state_counts[str(row["value_state"])] += 1

    known_keys = set(policy_map)
    unmapped_keys = sorted(
        {
            (row["source_family"], row["measure_code"], row["resident_type"])
            for row in observations
            if (row["source_family"], row["measure_code"], row["resident_type"])
            not in known_keys
        }
    )
    measure_results = []
    for measure in measures:
        key = (
            measure["source_family"],
            measure["measure_code"],
            measure["resident_type"],
        )
        measure_results.append(_measure_result(measure, observations_by_key.get(key, [])))

    dispositions = Counter(str(item["forecast_disposition"]) for item in measures)
    return {
        "schema_version": "1.0",
        "audit_status": "passed",
        "audit_mode": "read_only",
        "target_ccn": TARGET_CCN,
        "facility_name": "Bethel Home — Miravida Living",
        "created_at_utc": datetime.now(UTC).isoformat(),
        "database": {
            "path": str(database),
            "read_only": True,
            "sha256_before": before_hash,
            "sha256_after": after_hash,
            "unchanged": before_hash == after_hash,
        },
        "source_run": {
            "run_id": metadata["run_id"],
            "created_at_utc": metadata["created_at_utc"],
            "validation_status": metadata["validation_status"],
            "source_tables_unchanged": metadata["source_tables_unchanged"],
            "source_database_sha256_before": metadata["source_database_sha256_before"],
            "source_database_sha256_after": metadata["source_database_sha256_after"],
            "version_count": version_count,
            "observation_count": len(observations),
        },
        "summary": {
            "policy_measure_count": len(measures),
            "measures_with_observations": sum(
                bool(item["observation_summary"]["total"])
                for item in measure_results
            ),
            "measures_with_displayable_quarter_points": sum(
                item["quarter_trajectory"]["displayable_points"] > 0
                for item in measure_results
            ),
            "measures_with_consecutive_quarter_segments": sum(
                item["quarter_trajectory"]["connected_segments"] > 0
                for item in measure_results
            ),
            "displayable_quarter_points": sum(
                item["quarter_trajectory"]["displayable_points"]
                for item in measure_results
            ),
            "connected_quarter_segments": sum(
                item["quarter_trajectory"]["connected_segments"]
                for item in measure_results
            ),
            "observation_count": len(observations),
            "version_count": version_count,
            "resolution_status_counts": dict(sorted(resolution_counts.items())),
            "observation_grain_counts": dict(sorted(grain_counts.items())),
            "value_state_counts": dict(sorted(value_state_counts.items())),
            "forecast_disposition_counts": dict(sorted(dispositions.items())),
            "forecast_eligible_count": dispositions.get("eligible", 0),
            "unmapped_observation_keys": [
                {
                    "source_family": key[0],
                    "measure_code": key[1],
                    "resident_type": key[2],
                }
                for key in unmapped_keys
            ],
        },
        "specification_timeline": timeline,
        "measures": measure_results,
        "guardrails": [
            "This is a descriptive coverage audit, not a forecast or deterioration classification.",
            "No minimum history threshold is inferred or approved by this audit.",
            (
                "Only resolved, present, non-cross-boundary MDS quarter values "
                "are treated as displayable trajectory points."
            ),
            (
                "Footnoted MDS quarter values remain visible only with an annotation; "
                "stored adjacent-quarter differences are counted separately."
            ),
            (
                "Annual MDS, rolling four-quarter windows, and claims reporting "
                "periods remain separate observation grains."
            ),
            (
                "Claims periods are exact date ranges; overlapping periods are not "
                "treated as independent and are never quarterized."
            ),
            (
                "TASK-0020 direction, meaningful-change, independent-history, and "
                "chronological-validation gates are reported but never changed."
            ),
            (
                "The DuckDB file is opened read-only and must retain the same "
                "SHA-256 before and after the audit."
            ),
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only per-measure coverage audit for the accepted "
            "TASK-0014 trend database."
        )
    )
    parser.add_argument("--database", required=True, help="Path to snf_quality_trends.duckdb")
    parser.add_argument(
        "--config-dir",
        default="config",
        help="Repository config directory (default: config)",
    )
    parser.add_argument(
        "--output",
        help="Optional JSON output path; it must be outside the Git repository",
    )
    args = parser.parse_args(argv)
    try:
        report = audit_measure_coverage(args.database, config_dir=args.config_dir)
        serialized = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if args.output:
            output = Path(args.output).expanduser().resolve()
            repository_root = Path(__file__).resolve().parents[2]
            if output.is_relative_to(repository_root):
                raise ValueError("Audit output must be stored outside the Git repository")
            if output == Path(args.database).expanduser().resolve():
                raise ValueError("Audit output cannot overwrite the trend database")
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(serialized, encoding="utf-8")
            print(
                json.dumps(
                    {
                        "audit_status": "passed",
                        "output_path": str(output),
                        "policy_measure_count": report["summary"]["policy_measure_count"],
                        "displayable_quarter_points": (
                            report["summary"]["displayable_quarter_points"]
                        ),
                        "forecast_eligible_count": report["summary"]["forecast_eligible_count"],
                        "database_hash_unchanged": report["database"]["unchanged"],
                    }
                )
            )
        else:
            print(serialized, end="")
    except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
        print(json.dumps({"audit_status": "error", "error": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
