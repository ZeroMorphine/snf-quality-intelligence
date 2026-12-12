from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from snf_quality_intelligence import dashboard_mvp_verification as verifier

TARGET_CCN = "525554"
TASK0014_RUN_ID = "20261212T184652.440074Z"
TASK0014_SHA256 = "a" * 64
TASK0013_SHA256 = "bc0f617541c13e7f076475dffeffa255eec16ded26b146268ce643c12a2b26c3"
TASK0013_RUN_ID = "20261212T070250.021077Z"
BENCHMARK_CROSSWALK_SHA256 = "30117335aa1c615480fe04c8958e84c88c8cc6e77f1c4583843f05bfec165eb8"


def _eligibility_config() -> dict:
    return {
        "schema_version": "1.0",
        "task_id": "TASK-0020",
        "target_ccn": TARGET_CCN,
        "status": "draft_owner_review",
        "threshold_policy": {
            "numeric_thresholds_set": 0,
            "no_automatic_deterioration_label_until_threshold_approved": True,
        },
        "measures": [
            {
                "measure_code": f"{index:03d}",
                "forecast_eligible": False,
                "threshold": {
                    "value": None,
                    "status": "not_established",
                    "requires_owner_approval": True,
                    "requires_measure_specific_evidence": True,
                },
            }
            for index in range(21)
        ],
    }


def _loader_results() -> tuple[dict, dict, dict, dict, dict]:
    overview = {
        "provider": {"ccn": TARGET_CCN},
        "source_counts": {"mds": 17, "claims": 4},
        "trend_counts": {
            "version_count": 243,
            "observation_count": 151,
            "resolution_status_counts": {"resolved": 151},
        },
        "benchmark_counts": {"context_only": 20, "suppressed": 1, "comparable": 0},
        "run_metadata": {
            "run_id": TASK0014_RUN_ID,
            "target_ccn": TARGET_CCN,
            "validation_status": "passed",
            "source_tables_unchanged": True,
            "source_database_sha256_before": TASK0013_SHA256,
            "source_database_sha256_after": TASK0013_SHA256,
        },
    }
    explorer = {
        "observations": [{} for _ in range(151)],
        "run_metadata": {
            "run_id": TASK0014_RUN_ID,
            "target_ccn": TARGET_CCN,
            "validation_status": "passed",
            "source_tables_unchanged": True,
            "source_database_sha256_before": TASK0013_SHA256,
            "source_database_sha256_after": TASK0013_SHA256,
        },
    }
    benchmarks = {
        "comparisons": (
            [{"status": "context_only"} for _ in range(20)]
            + [{"status": "suppressed"}]
        ),
        "status_counts": {"context_only": 20, "suppressed": 1, "comparable": 0},
        "run_metadata": {
            "run_id": TASK0013_RUN_ID,
            "source_dataset_id": "xcdc-v8bm",
            "target_ccn": TARGET_CCN,
            "benchmark_processing_date": "2026-11-01",
            "p0_table_invariance_verified": True,
            "source_p0_database_sha256": TASK0013_SHA256,
            "crosswalk_sha256": BENCHMARK_CROSSWALK_SHA256,
        },
    }
    survey = {
        "ccn": TARGET_CCN,
        "source_dataset_id": "4pq5-n9py",
        "fields": {f"field_{index}": {} for index in range(20)},
    }
    staffing = {
        "ccn": TARGET_CCN,
        "entries": (
            [{"status": "context_only"} for _ in range(16)]
            + [{"status": "facility_only"} for _ in range(8)]
        ),
        "footnotes": [{} for _ in range(6)],
        "run_metadata": {
            "source_dataset_id": "xcdc-v8bm",
            "target_ccn": TARGET_CCN,
            "p0_table_invariance_verified": True,
            "source_p0_database_sha256": TASK0013_SHA256,
        },
    }
    return overview, explorer, benchmarks, survey, staffing


def _install_loaders(monkeypatch, database_path: Path, *, mutate: bool = False) -> None:
    overview, explorer, benchmarks, survey, staffing = _loader_results()

    def load_overview(path: Path) -> dict:
        return overview

    def load_explorer(path: Path) -> dict:
        if mutate:
            path.write_bytes(b"mutated")
        return explorer

    monkeypatch.setattr(verifier, "load_executive_overview", load_overview, raising=False)
    monkeypatch.setattr(verifier, "load_measure_explorer", load_explorer, raising=False)
    monkeypatch.setattr(
        verifier, "load_benchmark_context", lambda path: benchmarks, raising=False
    )
    monkeypatch.setattr(
        verifier, "load_survey_deficiency_summary", lambda path: survey, raising=False
    )
    monkeypatch.setattr(
        verifier, "load_staffing_benchmark_context", lambda path: staffing, raising=False
    )


def _prepare(
    tmp_path: Path, monkeypatch, *, mutate: bool = False
) -> tuple[Path, str]:
    database = tmp_path / "accepted.duckdb"
    database.write_bytes(b"accepted")
    digest = hashlib.sha256(database.read_bytes()).hexdigest()
    config_path = tmp_path / "eligibility.json"
    config_path.write_text(json.dumps(_eligibility_config()), encoding="utf-8")
    monkeypatch.setattr(verifier, "ELIGIBILITY_CONFIG_PATH", config_path, raising=False)
    monkeypatch.setattr(verifier, "EXPECTED_TASK0014_DATABASE_SHA256", digest, raising=False)
    _install_loaders(monkeypatch, database, mutate=mutate)
    return database, digest


def test_verifies_all_dashboard_loaders_and_returns_pinned_summary(
    tmp_path: Path, monkeypatch
) -> None:
    database, digest = _prepare(tmp_path, monkeypatch)

    report = verifier.verify_dashboard_mvp(database)

    assert report["status"] == "passed"
    assert report["target_ccn"] == TARGET_CCN
    assert report["task0014_run_id"] == TASK0014_RUN_ID
    assert report["database_sha256"] == digest
    assert report["source_records"] == {"mds": 17, "claims": 4}
    assert report["trend_history"] == {"versions": 243, "observations": 151}
    assert report["benchmark_mappings"] == {
        "context_only": 20,
        "suppressed": 1,
        "comparable": 0,
    }
    assert report["survey_summary_fields"] == 20
    assert report["staffing_mappings"] == {
        "context_only": 16,
        "facility_only": 8,
        "footnotes": 6,
    }
    assert report["predictive_safeguards"] == {
        "measures": 21,
        "forecast_eligible": 0,
        "numeric_thresholds_established": 0,
    }
    assert hashlib.sha256(database.read_bytes()).hexdigest() == digest


def test_rejects_a_database_that_does_not_match_the_accepted_hash(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    monkeypatch.setattr(verifier, "EXPECTED_TASK0014_DATABASE_SHA256", "f" * 64)

    with pytest.raises(ValueError, match="does not match the accepted TASK-0014"):
        verifier.verify_dashboard_mvp(database)


@pytest.mark.parametrize("mismatch", ["provider", "run"])
def test_rejects_inconsistent_facility_or_trend_run_identity(
    tmp_path: Path, monkeypatch, mismatch: str
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    overview, _, _, _, _ = _loader_results()
    if mismatch == "provider":
        overview["provider"]["ccn"] = "000000"
    else:
        overview["run_metadata"]["run_id"] = "unexpected-run"
    monkeypatch.setattr(verifier, "load_executive_overview", lambda path: overview)

    with pytest.raises(ValueError, match="CCN|run ID"):
        verifier.verify_dashboard_mvp(database)


@pytest.mark.parametrize(
    "mutation",
    [
        "enabled",
        "missing_forecast_flag",
        "threshold",
        "threshold_status",
        "missing_threshold",
        "missing_owner_approval",
        "policy",
        "invalid_measure_list",
        "invalid_measure_item",
        "invalid_threshold_shape",
    ],
)
def test_rejects_forecast_or_threshold_promotion(
    tmp_path: Path, monkeypatch, mutation: str
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    config_path = verifier.ELIGIBILITY_CONFIG_PATH
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if mutation == "enabled":
        config["measures"][0]["forecast_eligible"] = True
    elif mutation == "missing_forecast_flag":
        config["measures"][0].pop("forecast_eligible")
    elif mutation == "threshold":
        config["measures"][0]["threshold"]["value"] = 1.0
    elif mutation == "threshold_status":
        config["measures"][0]["threshold"]["status"] = "established"
    elif mutation == "missing_threshold":
        config["measures"][0].pop("threshold")
    elif mutation == "missing_owner_approval":
        config["measures"][0]["threshold"]["requires_owner_approval"] = False
    elif mutation == "policy":
        config["threshold_policy"][
            "no_automatic_deterioration_label_until_threshold_approved"
        ] = False
    elif mutation == "invalid_measure_list":
        config["measures"] = "not-a-list"
    elif mutation == "invalid_measure_item":
        config["measures"][0] = None
    else:
        config["measures"][0]["threshold"] = "not-an-object"
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(ValueError, match="forecast|threshold|measure"):
        verifier.verify_dashboard_mvp(database)


def test_rejects_unresolved_canonical_trend_observations(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    overview, _, _, _, _ = _loader_results()
    overview["trend_counts"]["resolution_status_counts"] = {
        "resolved": 150,
        "unresolved": 1,
    }
    monkeypatch.setattr(verifier, "load_executive_overview", lambda path: overview)

    with pytest.raises(ValueError, match="canonical observation count"):
        verifier.verify_dashboard_mvp(database)


def test_rejects_benchmark_context_with_unaccepted_source_lineage(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    benchmarks = _loader_results()[2]
    benchmarks["run_metadata"]["source_p0_database_sha256"] = "unexpected-hash"
    monkeypatch.setattr(
        verifier, "load_benchmark_context", lambda path: benchmarks, raising=False
    )

    with pytest.raises(ValueError, match="benchmark"):
        verifier.verify_dashboard_mvp(database)


def test_rejects_benchmark_context_with_inconsistent_status_counts(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    benchmarks = _loader_results()[2]
    benchmarks["status_counts"]["context_only"] = 19
    monkeypatch.setattr(
        verifier, "load_benchmark_context", lambda path: benchmarks, raising=False
    )

    with pytest.raises(ValueError, match="benchmark"):
        verifier.verify_dashboard_mvp(database)


def test_rejects_benchmark_context_with_unaccepted_processing_date(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    benchmarks = _loader_results()[2]
    benchmarks["run_metadata"]["benchmark_processing_date"] = "2025-01-01"
    monkeypatch.setattr(
        verifier, "load_benchmark_context", lambda path: benchmarks, raising=False
    )

    with pytest.raises(ValueError, match="benchmark"):
        verifier.verify_dashboard_mvp(database)


def test_rejects_benchmark_context_with_incorrect_crosswalk_hash(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    benchmarks = _loader_results()[2]
    benchmarks["run_metadata"]["crosswalk_sha256"] = "0" * 64
    monkeypatch.setattr(
        verifier, "load_benchmark_context", lambda path: benchmarks, raising=False
    )

    with pytest.raises(ValueError, match="benchmark"):
        verifier.verify_dashboard_mvp(database)


def test_rejects_benchmark_context_with_row_disposition_count_mismatch(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch)
    benchmarks = _loader_results()[2]
    benchmarks["comparisons"][0]["status"] = "suppressed"
    monkeypatch.setattr(
        verifier, "load_benchmark_context", lambda path: benchmarks, raising=False
    )

    with pytest.raises(ValueError, match="benchmark"):
        verifier.verify_dashboard_mvp(database)


def test_fails_when_database_changes_during_loader_reads(
    tmp_path: Path, monkeypatch
) -> None:
    database, _ = _prepare(tmp_path, monkeypatch, mutate=True)

    with pytest.raises(RuntimeError, match="changed during read-only verification"):
        verifier.verify_dashboard_mvp(database)


def test_cli_entrypoint_emits_json_error_without_database_path() -> None:
    repository_root = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment.pop("SNF_QUALITY_DATABASE", None)
    environment["PYTHONPATH"] = str(repository_root / "src")

    result = subprocess.run(
        [sys.executable, "-m", "snf_quality_intelligence.dashboard_mvp_verification"],
        cwd=repository_root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert json.loads(result.stderr) == {
        "status": "failed",
        "error": "Set SNF_QUALITY_DATABASE or pass --database.",
    }
