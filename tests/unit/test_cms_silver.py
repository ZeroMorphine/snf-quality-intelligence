from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from test_cms_validation import DATA, build_snapshot

from snf_quality_intelligence.cms_silver import (
    map_source_record,
    transform_snapshot,
    value_state,
)

LINEAGE = {
    "bronze_snapshot_id": "snapshot-001",
    "bronze_manifest_sha256": "a" * 64,
    "bronze_metadata_sha256": "b" * 64,
    "bronze_page_file": "mds_quality_measures/pages/000000.json",
    "bronze_page_sha256": "c" * 64,
    "bronze_page_offset": 0,
    "bronze_record_index": 0,
}


@pytest.mark.parametrize(
    ("present", "value", "expected"),
    [
        (True, 0, "present"),
        (True, "0", "present"),
        (True, None, "explicit_null"),
        (True, "", "blank"),
        (False, None, "missing_field"),
    ],
)
def test_value_state_distinguishes_zero_null_blank_and_missing(
    present: bool, value: object, expected: str
) -> None:
    assert value_state(present, value) == expected


def test_documented_suppression_state_is_not_collapsed_to_blank() -> None:
    assert value_state(True, "", documented_state="suppressed") == "suppressed"


def test_mds_mapping_keeps_quarter_average_footnotes_and_period_separate() -> None:
    row = {
        "cms_certification_number_ccn": "525554",
        "provider_name": "Bethel Home",
        "measure_code": "401",
        "measure_description": "MDS measure",
        "resident_type": "Long Stay",
        "q1_measure_score": "0",
        "footnote_for_q1_measure_score": "28",
        "q2_measure_score": "",
        "footnote_for_q2_measure_score": "",
        "q3_measure_score": None,
        "footnote_for_q3_measure_score": "28",
        "q4_measure_score": "3",
        "footnote_for_q4_measure_score": "",
        "four_quarter_average_score": "1.5",
        "footnote_for_four_quarter_average_score": "",
        "used_in_quality_measure_five_star_rating": "Y",
        "measure_period": "2025Q3-2026Q2",
        "processing_date": "2026-11-01",
        "new_cms_field": "preserve-me",
    }
    result = map_source_record("djen-97ju", row, LINEAGE)
    assert result["ccn"] == "525554"
    assert result["quarterly_scores"] == {"q1": "0", "q2": "", "q3": None, "q4": "3"}
    assert result["four_quarter_average_score"] == "1.5"
    assert result["quarterly_footnotes"]["q1"] == "28"
    assert result["published_measure_period"] == "2025Q3-2026Q2"
    assert result["period_start"] == "2025-07-01"
    assert result["period_end"] == "2026-06-30"
    assert result["specification_resolution_status"] == "crosswalk_review_required"
    assert result["value_states"]["quarterly_scores.q1"] == "present"
    assert result["value_states"]["quarterly_scores.q2"] == "blank"
    assert result["value_states"]["quarterly_scores.q3"] == "unavailable"
    assert result["source_attributes"] == {"new_cms_field": "preserve-me"}
    assert result["source_record_sha256"] == hashlib.sha256(
        json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def test_claims_mapping_preserves_adjusted_observed_expected_and_exact_period() -> None:
    row = {
        "cms_certification_number_ccn": "525554",
        "provider_name": "Bethel Home",
        "measure_code": "521",
        "measure_description": "Claims measure",
        "resident_type": "Short Stay",
        "adjusted_score": "0",
        "observed_score": "2",
        "expected_score": "3",
        "footnote_for_score": "",
        "used_in_quality_measure_five_star_rating": "Y",
        "measure_period": "20250401-20260331",
        "processing_date": "2026-11-01",
    }
    result = map_source_record("ijh5-nb2v", row, LINEAGE)
    assert result["adjusted_score"] == "0"
    assert result["observed_score"] == "2"
    assert result["expected_score"] == "3"
    assert result["published_measure_period"] == "20250401-20260331"
    assert result["period_start"] == "2025-04-01"
    assert result["period_end"] == "2026-03-31"
    assert result["source_processing_date"] == "2026-11-01"


def test_intervals_are_not_assigned_a_facility_ccn() -> None:
    row = {
        "measure_code": "004",
        "measure_description": "Collection interval",
        "data_collection_period_from_date": "10/01/2023",
        "data_collection_period_through_date": "09/30/2025",
        "measure_date_range": "",
        "processing_date": "20261101",
    }
    result = map_source_record("qmdc-9999", row, LINEAGE)
    assert result["ccn"] is None
    assert result["value_states"]["ccn"] == "not_applicable"
    assert result["collection_period_start"] == "2023-10-01"
    assert result["collection_period_end"] == "2025-09-30"
    assert result["measure_date_range"] == ""


def test_provider_mapping_preserves_unmapped_fields_and_string_identifiers() -> None:
    row = {
        "cms_certification_number_ccn": "0525554",
        "provider_name": "Example",
        "provider_address": "1 Main St",
        "citytown": "Oshkosh",
        "state": "WI",
        "zip_code": "054902",
        "number_of_certified_beds": "100",
        "overall_rating": "4",
        "health_inspection_rating": "4",
        "qm_rating": "3",
        "staffing_rating": "4",
        "processing_date": "2026-11-01",
        "ownership_type": "Other",
    }
    result = map_source_record("4pq5-n9py", row, LINEAGE)
    assert result["ccn"] == "0525554"
    assert result["postal_code"] == "054902"
    assert result["certified_bed_count"] == "100"
    assert result["source_attributes"] == {"ownership_type": "Other"}


def test_unknown_source_is_rejected() -> None:
    with pytest.raises(ValueError, match="not an approved P0 source"):
        map_source_record("unknown", {}, LINEAGE)



def _snapshot_hashes(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def test_transform_is_repeatable_and_preserves_bronze(tmp_path: Path) -> None:
    snapshot = build_snapshot(tmp_path / "bronze" / "snapshot")
    before = _snapshot_hashes(snapshot)

    first = transform_snapshot(snapshot, tmp_path / "silver-a")
    second = transform_snapshot(snapshot, tmp_path / "silver-b")

    assert _snapshot_hashes(snapshot) == before
    first_manifest = json.loads((first / "manifest.json").read_text())
    second_manifest = json.loads((second / "manifest.json").read_text())
    assert first_manifest["bronze_manifest_sha256"] == hashlib.sha256(
        (snapshot / "manifest.json").read_bytes()
    ).hexdigest()
    assert first_manifest["outputs"] == second_manifest["outputs"]
    for output in first_manifest["outputs"]:
        assert (first / output["file"]).read_bytes() == (
            second / output["file"]
        ).read_bytes()
    assert first_manifest["source_count"] == 4
    mds = json.loads((first / "mds_quality_measures.jsonl").read_text().splitlines()[0])
    assert mds["bronze_page_file"].endswith("000000.json")
    assert mds["bronze_record_index"] == 0
    assert len(mds["source_record_sha256"]) == 64


def test_transform_rejects_invalid_bronze_without_publishing(tmp_path: Path) -> None:
    snapshot = build_snapshot(tmp_path / "bronze" / "snapshot")
    manifest_path = snapshot / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["sources"][0]["pages"][0]["sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(manifest))

    with pytest.raises(ValueError, match="validation failed"):
        transform_snapshot(snapshot, tmp_path / "silver")

    assert not (tmp_path / "silver").exists()



def test_transform_preserves_bronze_validation_warnings(tmp_path: Path) -> None:
    rows = {
        dataset_id: [item["row"].copy()]
        for dataset_id, item in DATA.items()
    }
    rows["djen-97ju"][0]["new_cms_field"] = "preserve-me"
    snapshot = build_snapshot(tmp_path / "bronze" / "snapshot", rows)

    result = transform_snapshot(snapshot, tmp_path / "silver")
    manifest = json.loads((result / "manifest.json").read_text())
    validation = json.loads((result / "validation.json").read_text())

    assert validation["status"] == "passed_with_warnings"
    assert validation["errors"] == []
    assert validation["warnings"] == [
        {
            "message": "Additional record fields: ['new_cms_field']",
            "source_id": "djen-97ju",
            "record": 0,
        }
    ]
    assert manifest["bronze_validation"] == validation
    assert manifest["transformation_warnings"] == []

    mds = json.loads(
        (result / "mds_quality_measures.jsonl").read_text().splitlines()[0]
    )
    assert mds["source_attributes"]["new_cms_field"] == "preserve-me"
    assert mds["value_states"]["source_attributes.new_cms_field"] == "present"


def test_unknown_footnote_is_retained_as_a_warning(tmp_path: Path) -> None:
    rows = {
        dataset_id: [item["row"].copy()]
        for dataset_id, item in DATA.items()
    }
    rows["djen-97ju"][0]["footnote_for_q1_measure_score"] = "99"
    snapshot = build_snapshot(tmp_path / "bronze" / "snapshot", rows)

    result = transform_snapshot(snapshot, tmp_path / "silver")
    manifest = json.loads((result / "manifest.json").read_text())
    assert any(
        warning["code"] == "unclassified_footnote"
        and warning["field"] == "footnote_for_q1_measure_score"
        for warning in manifest["transformation_warnings"]
    )


@pytest.mark.parametrize(
    ("source_id", "row"),
    [
        (
            "djen-97ju",
            {
                "cms_certification_number_ccn": "525554",
                "location": "Oshkosh, WI",
                "measure_code": "401",
                "measure_period": "2025Q3-2026Q2",
            },
        ),
        (
            "ijh5-nb2v",
            {
                "cms_certification_number_ccn": "525554",
                "location": "Oshkosh, WI",
                "measure_code": "521",
                "measure_period": "20250401-20260331",
            },
        ),
    ],
)
def test_mds_and_claims_map_source_location(
    source_id: str, row: dict[str, str]
) -> None:
    result = map_source_record(source_id, row, LINEAGE)
    assert result["source_location"] == "Oshkosh, WI"
    assert "location" not in result["source_attributes"]


@pytest.mark.parametrize("value", ["1/2/2025", "01/2/2025", "1/02/2025"])
def test_interval_dates_reject_non_padded_month_or_day(value: str) -> None:
    from snf_quality_intelligence.cms_silver import _iso_interval_date

    with pytest.raises(ValueError, match="MM/DD/YYYY"):
        _iso_interval_date(value, "collection_period_start")


def test_interval_dates_reject_invalid_calendar_date() -> None:
    from snf_quality_intelligence.cms_silver import _iso_interval_date

    with pytest.raises(ValueError, match="Invalid collection_period_start"):
        _iso_interval_date("02/30/2025", "collection_period_start")


def test_source_attributes_preserve_raw_values_and_classify_states() -> None:
    row = {
        "cms_certification_number_ccn": "525554",
        "measure_code": "401",
        "measure_period": "2025Q3-2026Q2",
        "extra_zero": 0,
        "extra_null": None,
        "extra_blank": "",
        "extra_text": "retained",
    }

    result = map_source_record("djen-97ju", row, LINEAGE)

    assert result["source_attributes"] == {
        "extra_zero": 0,
        "extra_null": None,
        "extra_blank": "",
        "extra_text": "retained",
    }
    assert result["value_states"]["source_attributes.extra_zero"] == "present"
    assert result["value_states"]["source_attributes.extra_null"] == "explicit_null"
    assert result["value_states"]["source_attributes.extra_blank"] == "blank"
    assert result["value_states"]["source_attributes.extra_text"] == "present"
