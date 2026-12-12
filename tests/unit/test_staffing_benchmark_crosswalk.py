from __future__ import annotations

import json
from pathlib import Path

CROSSWALK_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "staffing_benchmark_crosswalk.json"
)


def _crosswalk() -> dict:
    return json.loads(CROSSWALK_PATH.read_text(encoding="utf-8"))


def test_crosswalk_has_sixteen_context_fields_and_eight_facility_only_fields() -> None:
    crosswalk = _crosswalk()
    entries = crosswalk["entries"]

    assert len(entries) == 24
    assert sum(entry["status"] == "context_only" for entry in entries) == 16
    assert sum(entry["status"] == "facility_only" for entry in entries) == 8
    assert len({entry["key"] for entry in entries}) == len(entries)


def test_context_fields_define_only_permitted_geographies() -> None:
    crosswalk = _crosswalk()
    entries = {
        entry["key"]: entry for entry in crosswalk["entries"]
    }

    for key in ("nurse_aide_hours", "lpn_hours", "licensed_hours",
                "weekend_rn_hours", "physical_therapist_hours",
                "total_nurse_turnover", "rn_turnover", "administrator_leavers",
                "staffing_rating"):
        assert entries[key]["geography_policy"] == "WI_AND_NATION"

    us_only = (
        "rn_hours",
        "total_nurse_hours",
        "weekend_total_nurse_hours",
        "nursing_case_mix_index",
        "case_mix_rn_hours",
        "case_mix_total_nurse_hours",
        "case_mix_weekend_total_nurse_hours",
    )
    for key in us_only:
        assert entries[key]["geography_policy"] == "NATION_ONLY"
        assert entries[key]["cms_dictionary_note"]


def test_no_context_field_authorizes_delta_or_ranking() -> None:
    crosswalk = _crosswalk()

    assert crosswalk["interpretation"]["comparison_status"] == "context_only"
    assert crosswalk["interpretation"]["differences_allowed"] is False
    assert crosswalk["interpretation"]["rankings_allowed"] is False
    assert crosswalk["interpretation"]["temporal_alignment"] == "not_established"
    assert all(
        entry["status"] in {"context_only", "facility_only"}
        for entry in crosswalk["entries"]
    )


def test_facility_only_fields_have_no_p1_counterpart() -> None:
    crosswalk = _crosswalk()

    facility_only = [
        entry for entry in crosswalk["entries"]
        if entry["status"] == "facility_only"
    ]
    assert all(entry["p1_column"] is None for entry in facility_only)
    assert all(entry["geography_policy"] == "FACILITY_ONLY" for entry in facility_only)


def test_source_contract_is_limited_to_accepted_existing_tables() -> None:
    contract = _crosswalk()["source_contract"]

    assert contract == {
        "provider_dataset_id": "4pq5-n9py",
        "benchmark_dataset_id": "xcdc-v8bm",
        "target_ccn": "525554",
        "p0_table": "provider_information",
        "p1_table": "state_us_averages",
        "run_metadata_table": "benchmark_run_metadata",
    }


def test_footnotes_are_retained_as_provider_annotations() -> None:
    crosswalk = _crosswalk()
    fields = {entry["p0_field"] for entry in crosswalk["footnotes"]}

    assert fields == {
        "staffing_rating_footnote",
        "reported_staffing_footnote",
        "physical_therapist_staffing_footnote",
        "total_nursing_staff_turnover_footnote",
        "registered_nurse_turnover_footnote",
        "administrator_turnover_footnote",
    }
