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
    family: str = "mds",
    resident_type: str = "Long Stay",
    unit: str = "percentage",
) -> dict[str, object]:
    return {
        "source_family": family,
        "measure_code": code,
        "measure_label": label,
        "resident_type": resident_type,
        "value_unit": unit,
        "specification_reference": f"N{code}.01",
        "specification_version": "V18",
        "direction": "higher_is_worse",
        "direction_basis": "An increase in this source score is adverse.",
        "direction_status": "approved",
        "forecast_disposition": disposition,
        "meaningful_change_threshold": {
            "status": "owner_review_required",
            "value": None,
            "unit": "percentage_points",
        },
        "reason_codes": ["synthetic-policy-fixture"],
    }


def _observation(
    *,
    code: str,
    label: str,
    period: str,
    score: str | None,
    source_file: str,
    version_id: str,
    family: str = "mds",
    resident_type: str = "Long Stay",
    grain: str = "mds_quarter",
    period_start: str | None = None,
    period_end: str | None = None,
    value_state: str = "present",
) -> dict[str, object]:
    if period_start is None or period_end is None:
        if grain == "mds_quarter":
            year = int(period[:4])
            quarter = int(period[-1])
            first_month = (quarter - 1) * 3 + 1
            last_month = first_month + 2
            month_lengths = (31, 28 + int(year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)),
                             31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
            period_start = period_start or f"{year:04d}-{first_month:02d}-01"
            period_end = period_end or (
                f"{year:04d}-{last_month:02d}-{month_lengths[last_month - 1]:02d}"
            )
        else:
            period_start = period_start or "2024-01-01"
            period_end = period_end or "2024-12-31"
    return {
        "source_family": family,
        "ccn": "525554",
        "measure_code": code,
        "measure_description": label,
        "resident_type": resident_type,
        "observation_grain": grain,
        "observation_period_label": period,
        "period_start": period_start,
        "period_end": period_end,
        "specification_reference": f"N{code}.01",
        "specification_version": "V18",
        "specification_segment": f"N{code}.01|V18",
        "specification_boundary_status": "after",
        "resolution_status": "resolved",
        "value_state": value_state,
        "occurrence_count": 1,
        "version_ids": [version_id],
        "source_vintages": ["2026-08-26"],
        "archive_hashes": [UPSTREAM_SHA],
        "source_files": [source_file],
        "source_row_numbers": [{"filename": source_file, "vintage": "2026-08-26", "row_number": 2}],
        "within_publication_duplicate": False,
        "has_cross_publication_conflict": False,
        "quarter_value_state": "present",
        "canonical_score": score if family == "mds" else None,
        "canonical_footnote": None,
        "canonical_adjusted_score": score if family == "claims" else None,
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



def _fixture_count_values(rows: list[dict[str, object]], field: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for row in rows:
        value = str(row[field])
        result[value] = result.get(value, 0) + 1
    return dict(sorted(result.items()))


def _sync_audit_counts(
    audit_report: dict[str, object],
    explorer_data: dict[str, object],
) -> None:
    observations = explorer_data["observations"]
    audit_report["source_run"]["observation_count"] = len(observations)
    audit_report["summary"]["observation_count"] = len(observations)
    for audit_measure in audit_report["measures"]:
        key = (
            audit_measure["source_family"],
            audit_measure["measure_code"],
            audit_measure["resident_type"],
        )
        rows = [
            row
            for row in observations
            if (
                row["source_family"],
                row["measure_code"],
                row["resident_type"],
            ) == key
        ]
        audit_measure["observation_summary"] = {
            "total": len(rows),
            "coverage_state": "observations_present" if rows else "no_observations",
            "by_grain": _fixture_count_values(rows, "observation_grain"),
            "by_resolution_status": _fixture_count_values(rows, "resolution_status"),
            "by_value_state": _fixture_count_values(rows, "value_state"),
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
    _sync_audit_counts(audit_report, explorer_data)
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
            "source_row_numbers": [
                {
                    "filename": "mds-2026.csv",
                    "vintage": "2026-08-26",
                    "row_number": 2,
                }
            ],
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




def test_rejects_source_row_filename_not_in_source_files() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["observations"][0]["source_row_numbers"] = [
        {
            "filename": "different-source.csv",
            "vintage": "2026-08-26",
            "row_number": 2,
        }
    ]

    with pytest.raises(ValueError, match="filename"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_recomputes_and_cross_checks_audit_coverage_counts() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    audit_report["measures"][0]["observation_summary"]["by_value_state"] = {
        "present": 0
    }

    with pytest.raises(ValueError, match="[Cc]overage"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_includes_no_observation_measure_without_inventing_zero() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["observations"] = [
        row
        for row in explorer_data["observations"]
        if row["measure_code"] == "481"
    ]
    _sync_audit_counts(audit_report, explorer_data)

    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)
    measure = payload["measures"][0]

    assert measure["coverage"]["state"] == "no_observations"
    assert measure["coverage"]["observation_count"] == 0
    assert measure["observations"] == []
    assert measure["comparisons"] == []
    assert payload["included_observation_count"] == 0


def test_projects_quarterly_and_annual_interpretations() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    quarterly_previous = _observation(
        code="401",
        label="Measure 401",
        period="2025Q4",
        score="11.90",
        source_file="mds-2025.csv",
        version_id="version-quarter-previous",
    )
    annual_policy = _policy_measure(
        code="454",
        label="Annual measure 454",
        disposition="descriptive_only",
    )
    annual_observations = [
        _observation(
            code="454",
            label="Annual measure 454",
            period="2024",
            score="4.25",
            source_file="mds-annual-2024.csv",
            version_id="version-annual-2024",
            grain="mds_annual_period",
            period_start="2024-01-01",
            period_end="2024-12-31",
        ),
        _observation(
            code="454",
            label="Annual measure 454",
            period="2025",
            score="4.75",
            source_file="mds-annual-2025.csv",
            version_id="version-annual-2025",
            grain="mds_annual_period",
            period_start="2025-01-01",
            period_end="2025-12-31",
        ),
    ]
    policy_document["measures"].append(annual_policy)
    audit_report["measures"].append(_audit_measure(annual_policy, annual_observations[0]))
    explorer_data["observations"].extend([quarterly_previous, *annual_observations])
    _sync_audit_counts(audit_report, explorer_data)

    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)
    measures = {
        measure["identity"]["measure_code"]: measure
        for measure in payload["measures"]
    }
    quarterly = measures["401"]["comparisons"][0]
    annual = measures["454"]["comparisons"][0]

    assert quarterly["status"] == "comparison_available"
    assert quarterly["previous_period"] == "2025Q4"
    assert quarterly["current_period"] == "2026Q1"
    assert quarterly["previous_score"] == "11.9"
    assert quarterly["current_score"] == "12.3"
    assert quarterly["source_change"] == "0.4"
    assert quarterly["change_unit"] == "percentage_points"
    assert annual["status"] == "comparison_available"
    assert annual["previous_period"] == "2024"
    assert annual["current_period"] == "2025"
    assert annual["source_change"] == "0.5"


def test_rolling_and_claims_grains_are_context_only() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    rolling_policy = _policy_measure(
        code="402",
        label="Rolling measure 402",
        disposition="descriptive_only",
    )
    claims_policy = _policy_measure(
        code="521",
        label="Claims measure 521",
        disposition="descriptive_only",
        family="claims",
        resident_type="Short Stay",
    )
    rolling_observation = _observation(
        code="402",
        label="Rolling measure 402",
        period="2025Q3-2026Q2",
        score="7.5",
        source_file="mds-rolling.csv",
        version_id="version-rolling",
        grain="mds_four_quarter_window",
        period_start="2025-07-01",
        period_end="2026-06-30",
    )
    claims_observation = _observation(
        code="521",
        label="Claims measure 521",
        period="20250401-20260331",
        score="8.5",
        source_file="claims-period.csv",
        version_id="version-claims",
        family="claims",
        resident_type="Short Stay",
        grain="claims_reporting_period",
        period_start="2025-04-01",
        period_end="2026-03-31",
    )
    policy_document["measures"].extend([rolling_policy, claims_policy])
    audit_report["measures"].extend(
        [
            _audit_measure(rolling_policy, rolling_observation),
            _audit_measure(claims_policy, claims_observation),
        ]
    )
    explorer_data["observations"].extend([rolling_observation, claims_observation])
    _sync_audit_counts(audit_report, explorer_data)

    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)
    measures = {
        measure["identity"]["measure_code"]: measure
        for measure in payload["measures"]
    }

    for code in ("402", "521"):
        comparison = measures[code]["comparisons"][0]
        assert comparison["status"] == "context_only"
        assert comparison["previous_period"] is None
        assert comparison["previous_score"] is None
        assert comparison["current_score"] is None
        assert comparison["source_change"] is None


def test_withheld_comparison_contains_no_numeric_delta() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    payload = build_synthesis_payload(*_verified_inputs())
    comparison = payload["measures"][0]["comparisons"][0]

    assert comparison["status"] == "comparison_withheld"
    assert comparison["previous_period"] is None
    assert comparison["previous_score"] is None
    assert comparison["current_score"] is None
    assert comparison["source_change"] is None


def test_preserves_zero_and_unavailable_states_without_conflation() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    zero_observation = explorer_data["observations"][0]
    zero_observation["canonical_score"] = "0.000"
    unavailable_observation = _observation(
        code="401",
        label="Measure 401",
        period="2025Q4",
        score=None,
        source_file="mds-2025.csv",
        version_id="version-unavailable",
        value_state="blank/missing",
    )
    explorer_data["observations"].append(unavailable_observation)
    _sync_audit_counts(audit_report, explorer_data)

    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)
    by_period = {
        observation["period"]["label"]: observation
        for observation in payload["measures"][0]["observations"]
    }

    assert by_period["2026Q1"]["value"]["display_status"] == "displayable"
    assert by_period["2026Q1"]["value"]["decimal"] == "0"
    assert by_period["2025Q4"]["value"]["display_status"] == "not_displayable"
    assert by_period["2025Q4"]["value"]["decimal"] is None



@pytest.mark.parametrize(
    ("vintage", "row_number"),
    [
        ("", 2),
        (None, 2),
        ("2026-08-26", 0),
        ("2026-08-26", True),
        ("2026-08-26", "2"),
    ],
)
def test_rejects_malformed_source_row_number_lineage(
    vintage: object,
    row_number: object,
) -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["observations"][0]["source_row_numbers"] = [
        {"filename": "mds-2026.csv", "vintage": vintage, "row_number": row_number}
    ]

    with pytest.raises(ValueError, match="row-number"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_decimal_serialization_preserves_precision_beyond_context_precision() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    precise_score = "0.123456789123456789123456789123456789"
    explorer_data["observations"][0]["canonical_score"] = precise_score

    payload = build_synthesis_payload(audit_report, explorer_data, policy_document)

    assert payload["measures"][0]["observations"][0]["value"]["decimal"] == precise_score


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("audit_status", "failed", "did not pass"),
        ("audit_mode", "read_write", "read-only"),
        ("target_ccn", "000000", "target CCN"),
    ],
)
def test_rejects_invalid_audit_state(
    field: str,
    value: str,
    message: str,
) -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    audit_report[field] = value

    with pytest.raises(ValueError, match=message):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_rejects_database_hash_mismatch() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    audit_report["database"]["sha256_after"] = "c" * 64

    with pytest.raises(ValueError, match="SHA-256 changed"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_rejects_source_run_identity_and_hash_mismatch() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["run_metadata"]["run_id"] = "different-run"

    with pytest.raises(ValueError, match="run IDs"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["run_metadata"]["source_database_sha256_after"] = "c" * 64

    with pytest.raises(ValueError, match="source hashes"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_rejects_source_processing_timestamp_without_timezone() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    audit_report["source_run"]["created_at_utc"] = "2026-12-12T18:46:52"
    explorer_data["run_metadata"]["created_at_utc"] = "2026-12-12T18:46:52"

    with pytest.raises(ValueError, match="timezone"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_rejects_duplicate_policy_keys_and_unsupported_disposition() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    policy_document["measures"].append(dict(policy_document["measures"][0]))

    with pytest.raises(ValueError, match="duplicate measure key"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)

    audit_report, explorer_data, policy_document = _verified_inputs()
    audit_report["measures"][0]["forecast_disposition"] = "eligible"
    policy_document["measures"][0]["forecast_disposition"] = "eligible"

    with pytest.raises(ValueError, match="unsupported policy disposition"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("canonical_score", True, "exact finite decimal"),
        ("canonical_score", 1.25, "exact finite decimal"),
        ("canonical_score", "NaN", "finite"),
        ("canonical_score", "Infinity", "finite"),
        ("canonical_score", "not-a-number", "valid decimal"),
    ],
)
def test_rejects_invalid_numeric_source_scores(
    field: str,
    value: object,
    message: str,
) -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["observations"][0][field] = value

    with pytest.raises(ValueError, match=message):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_rejects_invalid_period_dates_and_archive_hashes() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["observations"][0]["period_start"] = "2026-02-30"

    with pytest.raises(ValueError, match="ISO-8601 date"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)

    audit_report, explorer_data, policy_document = _verified_inputs()
    explorer_data["observations"][0]["archive_hashes"] = ["not-a-sha256"]

    with pytest.raises(ValueError, match="SHA-256"):
        build_synthesis_payload(audit_report, explorer_data, policy_document)


def test_payload_is_deterministic_and_serializes_without_nan_or_internal_metadata() -> None:
    from snf_quality_intelligence.synthesis_payload import build_synthesis_payload

    inputs = _verified_inputs()
    first = build_synthesis_payload(*inputs)
    second = build_synthesis_payload(*inputs)
    serialized = json.dumps(first, sort_keys=True, allow_nan=False)

    assert first == second
    assert "/private/local/path/accepted.duckdb" not in serialized
    assert "2099-01-01T00:00:00+00:00" not in serialized
    for forbidden_key in (
        '"path"',
        '"created_at_utc"',
        '"forecast_disposition"',
        '"meaningful_change_threshold"',
        '"history_requirement"',
        '"chronological_validation"',
    ):
        assert forbidden_key not in serialized
