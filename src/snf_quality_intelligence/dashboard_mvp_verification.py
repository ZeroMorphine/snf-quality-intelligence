"""Read-only integration verification for the dashboard MVP."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

import duckdb

from .dashboard_data import load_benchmark_context, load_executive_overview
from .measure_explorer_data import load_measure_explorer
from .measure_trends import TARGET_CCN
from .staffing_benchmark_data import load_staffing_benchmark_context
from .survey_deficiency_data import load_survey_deficiency_summary

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ELIGIBILITY_CONFIG_PATH = (
    REPOSITORY_ROOT / "config" / "measure_deterioration_eligibility.json"
)
EXPECTED_TASK0014_DATABASE_SHA256 = (
    "903dc0697ae9f6cce1ec52312beb9e6b2e8b1f9ede0828b234079b86ed856ead"
)
EXPECTED_TASK0014_RUN_ID = "20261212T184652.440074Z"
EXPECTED_TASK0013_DATABASE_SHA256 = (
    "bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3"
)
EXPECTED_TASK0013_RUN_ID = "20261212T070250.021077Z"
EXPECTED_BENCHMARK_CROSSWALK_SHA256 = (
    "30117335aa1c615480fe04c8958e84c88c8cc6e77f1c4583843f05bfec165eb8"
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _check_trend_run(metadata: dict[str, Any]) -> None:
    _require(
        metadata.get("run_id") == EXPECTED_TASK0014_RUN_ID,
        "TASK-0014 run ID does not match the accepted trend artifact",
    )
    _require(metadata.get("target_ccn") == TARGET_CCN, "TASK-0014 target CCN is invalid")
    _require(
        metadata.get("validation_status") == "passed"
        and metadata.get("source_tables_unchanged") is True,
        "TASK-0014 run validation or source-table invariance failed",
    )
    _require(
        metadata.get("source_database_sha256_before")
        == EXPECTED_TASK0013_DATABASE_SHA256
        and metadata.get("source_database_sha256_after")
        == EXPECTED_TASK0013_DATABASE_SHA256,
        "TASK-0014 source database hash does not match the accepted TASK-0013 artifact",
    )


def _load_eligibility_contract() -> dict[str, Any]:
    try:
        config = json.loads(ELIGIBILITY_CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"TASK-0020 eligibility configuration is unavailable: {exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("TASK-0020 eligibility configuration must be a JSON object")
    return config


def verify_dashboard_mvp(database_path: str | Path) -> dict[str, Any]:
    """Verify all dashboard data paths against the pinned accepted DuckDB artifact."""
    path = Path(database_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Dashboard database does not exist: {path}")

    initial_hash = _sha256(path)
    _require(
        initial_hash == EXPECTED_TASK0014_DATABASE_SHA256,
        "Selected database does not match the accepted TASK-0014 SHA-256",
    )

    try:
        overview = load_executive_overview(path)
        explorer = load_measure_explorer(path)
        benchmark_data = load_benchmark_context(path)
        survey = load_survey_deficiency_summary(path)
        staffing = load_staffing_benchmark_context(path)
        eligibility = _load_eligibility_contract()

        _require(
            overview["provider"]["ccn"] == TARGET_CCN,
            "Executive Overview provider CCN does not match the target facility",
        )
        _check_trend_run(overview["run_metadata"])
        _check_trend_run(explorer["run_metadata"])
        _require(
            len(explorer["observations"])
            == overview["trend_counts"]["observation_count"]
            == 151
            and overview["trend_counts"]["resolution_status_counts"] == {"resolved": 151},
            "Quality Measures canonical observation count does not match the accepted artifact",
        )
        _require(
            overview["trend_counts"]["version_count"] == 243,
            "TASK-0014 publication-version count does not match the accepted artifact",
        )
        _require(
            overview["source_counts"] == {"mds": 17, "claims": 4},
            "Executive Overview source record counts do not match the accepted artifact",
        )
        _require(
            overview["benchmark_counts"]
            == {"context_only": 20, "suppressed": 1, "comparable": 0},
            "TASK-0013 benchmark dispositions do not match the accepted artifact",
        )

        benchmark_run = benchmark_data["run_metadata"]
        benchmark_status_counts = benchmark_data["status_counts"]
        benchmark_comparisons = benchmark_data["comparisons"]
        observed_benchmark_counts = {
            status: sum(row.get("status") == status for row in benchmark_comparisons)
            for status in ("context_only", "suppressed", "comparable")
        }
        _require(
            benchmark_run["run_id"] == EXPECTED_TASK0013_RUN_ID
            and benchmark_run["source_dataset_id"] == "xcdc-v8bm"
            and benchmark_run["target_ccn"] == TARGET_CCN
            and benchmark_run["benchmark_processing_date"] == "2026-11-01"
            and benchmark_run["p0_table_invariance_verified"] is True
            and benchmark_run["source_p0_database_sha256"]
            == EXPECTED_TASK0013_DATABASE_SHA256
            and benchmark_run["crosswalk_sha256"]
            == EXPECTED_BENCHMARK_CROSSWALK_SHA256
            and len(benchmark_comparisons) == 21
            and observed_benchmark_counts
            == {"context_only": 20, "suppressed": 1, "comparable": 0}
            and benchmark_status_counts == observed_benchmark_counts
            and benchmark_status_counts == overview["benchmark_counts"],
            "Quality Measures benchmark context does not match accepted TASK-0013 lineage/counts",
        )

        _require(
            survey["ccn"] == TARGET_CCN
            and survey["source_dataset_id"] == "4pq5-n9py"
            and len(survey["fields"]) == 20,
            "Survey & Deficiencies loader does not match the accepted P0 provider contract",
        )

        staffing_run = staffing["run_metadata"]
        _require(
            staffing["ccn"] == TARGET_CCN
            and staffing_run["target_ccn"] == TARGET_CCN
            and staffing_run["source_dataset_id"] == "xcdc-v8bm"
            and staffing_run["p0_table_invariance_verified"] is True
            and staffing_run["source_p0_database_sha256"]
            == EXPECTED_TASK0013_DATABASE_SHA256,
            "Staffing & Benchmarks loader does not match the accepted P0/P1 lineage",
        )
        staffing_statuses = {
            status: sum(entry["status"] == status for entry in staffing["entries"])
            for status in ("context_only", "facility_only")
        }
        _require(
            staffing_statuses == {"context_only": 16, "facility_only": 8}
            and len(staffing["footnotes"]) == 6,
            "Staffing & Benchmarks mapping or footnote counts do not match the crosswalk",
        )

        measures = eligibility.get("measures")
        _require(
            isinstance(measures, list)
            and len(measures) == 21
            and all(isinstance(measure, dict) for measure in measures),
            "TASK-0020 eligibility configuration must contain 21 measure objects",
        )
        measure_codes = [measure.get("measure_code") for measure in measures]
        _require(
            all(isinstance(code, str) and code for code in measure_codes)
            and len(set(measure_codes)) == 21,
            "TASK-0020 measure codes must be unique, non-empty strings",
        )
        forecast_eligible = sum(
            measure.get("forecast_eligible") is True for measure in measures
        )
        thresholds_established = sum(
            isinstance(measure.get("threshold"), dict)
            and measure["threshold"].get("value") is not None
            for measure in measures
        )
        _require(
            eligibility.get("task_id") == "TASK-0020"
            and eligibility.get("target_ccn") == TARGET_CCN
            and eligibility.get("status") == "draft_owner_review",
            "TASK-0020 eligibility configuration identity is invalid",
        )
        threshold_policy = eligibility.get("threshold_policy")
        _require(
            isinstance(threshold_policy, dict)
            and threshold_policy.get("numeric_thresholds_set") == 0
            and threshold_policy.get(
                "no_automatic_deterioration_label_until_threshold_approved"
            )
            is True
            and forecast_eligible == 0
            and thresholds_established == 0
            and all(
                measure.get("forecast_eligible") is False
                and isinstance(measure.get("threshold"), dict)
                and measure["threshold"].get("value") is None
                and measure["threshold"].get("status") == "not_established"
                and measure["threshold"].get("requires_owner_approval") is True
                and measure["threshold"].get("requires_measure_specific_evidence") is True
                for measure in measures
            ),
            "TASK-0020 forecast or threshold safeguards were promoted or became incomplete",
        )

        return {
            "status": "passed",
            "target_ccn": TARGET_CCN,
            "task0014_run_id": EXPECTED_TASK0014_RUN_ID,
            "database_sha256": initial_hash,
            "source_records": overview["source_counts"],
            "trend_history": {
                "versions": overview["trend_counts"]["version_count"],
                "observations": overview["trend_counts"]["observation_count"],
            },
            "benchmark_mappings": overview["benchmark_counts"],
            "quality_measure_benchmarks": {
                "comparisons": len(benchmark_comparisons),
                **benchmark_status_counts,
            },
            "survey_summary_fields": len(survey["fields"]),
            "staffing_mappings": {
                **staffing_statuses,
                "footnotes": len(staffing["footnotes"]),
            },
            "predictive_safeguards": {
                "measures": len(measures),
                "forecast_eligible": forecast_eligible,
                "numeric_thresholds_established": thresholds_established,
            },
            "database_hash_unchanged": True,
        }
    finally:
        final_hash = _sha256(path)
        if final_hash != initial_hash:
            raise RuntimeError("Database changed during read-only verification")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only integration check for the SNF Quality Intelligence dashboard."
    )
    parser.add_argument(
        "--database",
        default=os.environ.get("SNF_QUALITY_DATABASE", ""),
        help="Accepted TASK-0014 DuckDB file (defaults to SNF_QUALITY_DATABASE).",
    )
    args = parser.parse_args(argv)
    if not args.database:
        print(
            json.dumps(
                {"status": "failed", "error": "Set SNF_QUALITY_DATABASE or pass --database."},
                indent=2,
            ),
            file=sys.stderr,
        )
        return 2

    try:
        report = verify_dashboard_mvp(args.database)
    except (
        OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, duckdb.Error
    ) as exc:
        print(
            json.dumps({"status": "failed", "error": str(exc)}, indent=2),
            file=sys.stderr,
        )
        return 1

    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
