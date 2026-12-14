from __future__ import annotations

import json

import pytest

DERIVATIVE_SHA = "b" * 64
UPSTREAM_SHA = "a" * 64
RUN_TIMESTAMP = "2026-12-12T18:46:52.440074+00:00"


def _policy_measure(
    *,
    code: str,
    label: str,
    disposition: str,
) -> dict[str, object]:
    return {
        "source_family": "mds",
        "measure_code": code,
        "measure_label": label,
        "resident_type": "Long Stay",
        "value_unit": "percentage",
        "specification_reference": f"N{code}.01",
        "specification_version": "V18",
        "direction": "higher_is_worse",
        "direction_basis": "An increase in this source score is adverse.",
        "direction_status": "approved",
        "forecast_disposition": disposition,
        "reason_codes": ["synthetic-policy-fixture"],
    }


def _observation(
    *,
    code: str,
    label: str,
    period: str,
    score: str,
    source_file: str,
    version_id: str,
) -> dict[str, object]:
    return {
        "source_family": "mds",
        "ccn": "525554",
        "measure_code": code,
        "measure_description": label,
        "resident_type": "Long Stay",
        "observation_grain": "mds_quarter",
        "observation_period_label": period,
        "period_start": f"{period[:4]}-01-01",
        "period_end": f"{period[:4]}-03-31",
        "specification_reference": f"N{code}.01",
        "specification_version": "V18",
        "specification_segment": f"N{code}.01|V18",
        "specification_boundary_status": "after",
        "resolution_status": "resolved",
        "value_state": "present",
        "occurrence_count": 1,
        "version_ids": [version_id],
        "source_vintages": ["2026-08-26"],
        "archive_hashes": [UPSTREAM_SHA],
        "source_files": [source_file],
        "source_row_numbers": [2],
        "within_publication_duplicate": False,
        "has_cross_publication_conflict": False,
        "quarter_value_state": "present",
        "canonical_score": score,
        "canonical_footnote": None,
        "canonical_adjusted_score": None,
        "canonical_observed_score": None,
        "canonical_expected_score": None,
        "overlapping_period_labels": [],
    }


def _audit_measure(
    policy: dict[str, object],
    observation: dict[str, object],
) -> dict[str, object]:
    return {
        "source_family": policy["source_family"],
        "measure_code": policy["measure_code"],
        "resident_type": policy["resident_type"],
        "measure_label": policy["measure_label"],
        "value_unit": policy["value_unit"],
        "specification_reference": policy["specification_reference"],
        "specification_version": policy["specification_version"],
        "direction_status": policy["direction_status"],
        "forecast_disposition": policy["forecast_disposition"],
        "observation_summary": {
            "total": 1,
            "coverage_state": "observations_present",
            "by_grain": {"mds_quarter": 1},
            "by_resolution_status": {"resolved": 1},
            "by_value_state": {"present": 1},
        },
    }


def _verified_inputs():
    included_policy = _policy_measure(
        code="401",
        label="Measure 401",
        disposition="descriptive_only",
    )
    suppressed_policy = _policy_measure(
        code="481",
        label="Suppressed Measure 481",
        disposition="suppressed",
    )
    included_observation = _observation(
        code="401",
        label="Measure 401",
        period="2026Q1",
        score="12.30",
        source_file="mds-2026.csv",
        version_id="version-included",
    )
    suppressed_observation = _observation(
        code="481",
        label="Suppressed Measure 481",
        period="2026Q1",
        score="99.99",
        source_file="suppressed-private-name.csv",
        version_id="suppressed-version-id",
    )
    policies = [included_policy, suppressed_policy]
    observations = [included_observation, suppressed_observation]
    audit_report = {
        "schema_version": "1.0",
        "audit_status": "passed",
        "audit_mode": "read_only",
        "target_ccn": "525554",
        "facility_name": "Bethel Home — Miravida Living",
        "created_at_utc": "2099-01-01T00:00:00+00:00",
        "database": {
            "path": "/private/local/path/accepted.duckdb",
            "read_only": True,
            "sha256_before": DERIVATIVE_SHA,
            "sha256_after": DERIVATIVE_SHA,
            "unchanged": True,
        },
        "source_run": {
            "run_id": "task-0014-run",
            "created_at_utc": RUN_TIMESTAMP,
            "validation_status": "passed",
            "source_tables_unchanged": True,
            "source_database_sha256_before": UPSTREAM_SHA,
            "source_database_sha256_after": UPSTREAM_SHA,
            "version_count": 3,
            "observation_count": 2,
        },
        "summary": {
            "unmapped_observation_keys": [],
            "observation_count": 2,
        },
        "measures": [
            _audit_measure(policy, observation)
            for policy, observation in zip(policies, observations, strict=True)
        ],
    }
    explorer_data = {
        "run_metadata": {
            "run_id": "task-0014-run",
            "created_at_utc": RUN_TIMESTAMP,
            "validation_status": "passed",
            "target_ccn": "525554",
            "source_database_sha256_before": UPSTREAM_SHA,
            "source_database_sha256_after": UPSTREAM_SHA,
            "source_tables_unchanged": True,
        },
        "observations": observations,
    }
    policy_document = {
        "schema_version": "1.0",
        "target_ccn": "525554",
        "policy_date": "2026-12-13",
        "policy_status": "owner_direction_approved_remaining_gates_open",
        "measures": policies,
    }
    return audit_report, explorer_data, policy_document


def test_builds_payload_envelope_from_verified_inputs() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()

    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)

    assert payload["schema_version"] == "1.0"
    assert payload["payload_type"] == "facility_measure_synthesis"
    assert payload["facility"] == {
        "ccn": "525554",
        "name": "Bethel Home — Miravida Living",
    }
    assert payload["source_snapshot"]["task_0014_run_id"] == "task-0014-run"
    assert payload["source_snapshot"]["accepted_derivative_sha256"] == DERIVATIVE_SHA
    assert payload["included_measure_count"] == 1
    assert payload["included_observation_count"] == 1
    assert len(payload["measures"]) == 1
    assert payload is not audit_report
    json.dumps(payload, sort_keys=True, allow_nan=False)



def test_suppressed_measure_data_is_absent_from_payload_and_json() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    payload = build_synthesis_payload(*_verified_inputs())
    serialized = json.dumps(payload, sort_keys=True, allow_nan=False)

    assert payload["included_measure_count"] == 1
    assert payload["included_observation_count"] == 1
    assert len(payload["measures"][0]["observations"]) == 1
    for forbidden in (
        "481",
        "Suppressed Measure 481",
        "99.99",
        "suppressed-private-name.csv",
        "suppressed-version-id",
    ):
        assert forbidden not in serialized


def test_projects_source_lineage_and_value_states() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    payload = build_synthesis_payload(*_verified_inputs())
    measure = payload["measures"][0]
    observation = measure["observations"][0]

    assert observation == {
        "grain": "mds_quarter",
        "period": {
            "label": "2026Q1",
            "start_date": "2026-01-01",
            "end_date": "2026-03-31",
        },
        "specification": {
            "reference": "N401.01",
            "version": "V18",
            "segment": "N401.01|V18",
            "boundary_status": "after",
        },
        "quality": {
            "resolution_status": "resolved",
            "value_state": "present",
            "quarter_value_state": "present",
            "occurrence_count": 1,
            "within_publication_duplicate": False,
            "has_cross_publication_conflict": False,
            "source_footnote": None,
        },
        "value": {
            "display_status": "displayable",
            "decimal": "12.3",
            "unit": "percentage",
            "basis": "source_score",
        },
        "source_lineage": {
            "version_ids": ["version-included"],
            "source_vintages": ["2026-08-26"],
            "archive_hashes": [UPSTREAM_SHA],
            "source_files": ["mds-2026.csv"],
            "source_row_numbers": [2],
        },
        "overlapping_period_labels": [],
    }


@pytest.mark.parametrize(
    "unsafe_path",
    [
        "/tmp/cms/private.csv",
        "C:\\cms\\private.csv",
        "../private.csv",
        "archives/../../private.csv",
    ],
)
def test_rejects_unsafe_source_file_paths(unsafe_path: str) -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["observations"][0]["source_files"] = [unsafe_path]

    with pytest.raises(ValueError, match="source file"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)
