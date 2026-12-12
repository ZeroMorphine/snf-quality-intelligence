import hashlib
import json
from pathlib import Path

import pytest

from snf_quality_intelligence.cms_validation import validate_snapshot

CCN = "525554"
DATA = {
    "djen-97ju": {
        "source_name": "mds_quality_measures",
        "facility_level": True,
        "row": {
            "cms_certification_number_ccn": CCN, "provider_name": "Bethel Home",
            "measure_code": "401", "measure_description": "MDS measure",
            "resident_type": "Long Stay", "q1_measure_score": "1.0",
            "footnote_for_q1_measure_score": "", "q2_measure_score": "",
            "footnote_for_q2_measure_score": "", "q3_measure_score": "2",
            "footnote_for_q3_measure_score": "", "q4_measure_score": "3",
            "footnote_for_q4_measure_score": "", "four_quarter_average_score": "2",
            "footnote_for_four_quarter_average_score": "",
            "used_in_quality_measure_five_star_rating": "Y",
            "measure_period": "2025Q3-2026Q2", "processing_date": "2026-11-01",
        },
    },
    "ijh5-nb2v": {
        "source_name": "medicare_claims_quality_measures",
        "facility_level": True,
        "row": {
            "cms_certification_number_ccn": CCN, "provider_name": "Bethel Home",
            "measure_code": "521", "measure_description": "Claims measure",
            "resident_type": "Short Stay", "adjusted_score": "1.2",
            "observed_score": "2", "expected_score": "3", "footnote_for_score": "",
            "used_in_quality_measure_five_star_rating": "Y",
            "measure_period": "20250401-20260331", "processing_date": "2026-11-01",
        },
    },
    "qmdc-9999": {
        "source_name": "data_collection_intervals",
        "facility_level": False,
        "row": {
            "measure_code": "004", "measure_description": "Collection interval",
            "data_collection_period_from_date": "10/01/2023",
            "data_collection_period_through_date": "09/30/2025",
            "measure_date_range": "", "processing_date": "20261101",
        },
    },
    "4pq5-n9py": {
        "source_name": "provider_information",
        "facility_level": True,
        "row": {
            "cms_certification_number_ccn": CCN, "provider_name": "Bethel Home",
            "provider_address": "225 N Eagle St", "citytown": "Oshkosh",
            "state": "WI", "zip_code": "54902", "number_of_certified_beds": "100",
            "overall_rating": "4", "health_inspection_rating": "4",
            "qm_rating": "3", "staffing_rating": "4", "processing_date": "2026-11-01",
        },
    },
}


def build_snapshot(root: Path, rows: dict[str, list[dict]] | None = None) -> Path:
    rows = rows or {dataset_id: [item["row"].copy()] for dataset_id, item in DATA.items()}
    sources = []
    for dataset_id, spec in DATA.items():
        folder = root / spec["source_name"]
        pages = folder / "pages"
        pages.mkdir(parents=True)
        metadata = {"identifier": dataset_id, "title": spec["source_name"]}
        metadata_raw = json.dumps(metadata).encode()
        (folder / "metadata.json").write_bytes(metadata_raw)
        row_list = rows[dataset_id]
        page_raw = json.dumps({"count": len(row_list), "results": row_list}).encode()
        (pages / "000000.json").write_bytes(page_raw)
        facility = spec["facility_level"]
        sources.append({
            "source_name": spec["source_name"], "dataset_id": dataset_id,
            "identifier": dataset_id, "facility_level": facility,
            "ccn_filter": (
                {"property": "cms_certification_number_ccn", "operator": "=", "value": CCN}
                if facility else None
            ),
            "ccn_match_count": len(row_list) if facility else None,
            "row_count": len(row_list), "reported_total": len(row_list),
            "schema_fields": sorted({key for row in row_list for key in row}),
            "processing_dates": sorted({
                str(row["processing_date"]) for row in row_list
                if row.get("processing_date") not in (None, "")
            }),
            "duplicate_record_count": 0,
            "metadata_file": f"{spec['source_name']}/metadata.json",
            "metadata_byte_size": len(metadata_raw),
            "metadata_sha256": hashlib.sha256(metadata_raw).hexdigest(),
            "pages": [{
                "file": f"{spec['source_name']}/pages/000000.json",
                "offset": 0, "row_count": len(row_list),
                "byte_size": len(page_raw),
                "sha256": hashlib.sha256(page_raw).hexdigest(),
            }],
        })
    manifest = {
        "manifest_version": 1, "target_ccn": CCN,
        "retrieved_at_utc": "2026-12-12T01:57:37.505576+00:00",
        "source_count": 4, "sources": sources,
    }
    (root / "manifest.json").write_text(json.dumps(manifest))
    return root


def test_valid_four_source_snapshot_passes(tmp_path: Path) -> None:
    snapshot = build_snapshot(tmp_path / "snapshot")
    report = validate_snapshot(snapshot)
    assert report["status"] == "passed"
    assert report["errors"] == []
    assert len(report["checked_source_ids"]) == 4


def test_missing_required_record_field_fails(tmp_path: Path) -> None:
    rows = {key: [value["row"].copy()] for key, value in DATA.items()}
    del rows["djen-97ju"][0]["measure_period"]
    report = validate_snapshot(build_snapshot(tmp_path / "snapshot", rows))
    assert report["status"] == "failed"
    assert any("Missing required record fields" in item["message"] for item in report["errors"])


def test_extra_record_field_is_warning_not_silent(tmp_path: Path) -> None:
    rows = {key: [value["row"].copy()] for key, value in DATA.items()}
    rows["djen-97ju"][0]["new_cms_field"] = "value"
    report = validate_snapshot(build_snapshot(tmp_path / "snapshot", rows))
    assert report["status"] == "passed_with_warnings"
    assert any("Additional record fields" in item["message"] for item in report["warnings"])


@pytest.mark.parametrize(
    ("dataset_id", "field", "value"),
    [
        ("djen-97ju", "measure_period", "2025Q5-2026Q2"),
        ("ijh5-nb2v", "measure_period", "20251301-20260331"),
        ("qmdc-9999", "data_collection_period_from_date", "not-a-date"),
        ("ijh5-nb2v", "adjusted_score", "not-numeric"),
        ("djen-97ju", "processing_date", "2026-13-01"),
    ],
)
def test_invalid_period_date_or_score_fails(
    tmp_path: Path, dataset_id: str, field: str, value: str
) -> None:
    rows = {key: [item["row"].copy()] for key, item in DATA.items()}
    rows[dataset_id][0][field] = value
    report = validate_snapshot(build_snapshot(tmp_path / "snapshot", rows))
    assert report["status"] == "failed"


def test_ccn_mismatch_fails(tmp_path: Path) -> None:
    rows = {key: [item["row"].copy()] for key, item in DATA.items()}
    rows["ijh5-nb2v"][0]["cms_certification_number_ccn"] = "000001"
    report = validate_snapshot(build_snapshot(tmp_path / "snapshot", rows))
    assert report["status"] == "failed"


def test_duplicate_measure_natural_key_fails(tmp_path: Path) -> None:
    rows = {key: [item["row"].copy()] for key, item in DATA.items()}
    rows["djen-97ju"].append(rows["djen-97ju"][0].copy())
    report = validate_snapshot(build_snapshot(tmp_path / "snapshot", rows))
    assert report["status"] == "failed"
    assert any("duplicate natural key" in item["message"] for item in report["errors"])


def test_hash_mismatch_fails(tmp_path: Path) -> None:
    snapshot = build_snapshot(tmp_path / "snapshot")
    manifest = json.loads((snapshot / "manifest.json").read_text())
    manifest["sources"][0]["pages"][0]["sha256"] = "0" * 64
    (snapshot / "manifest.json").write_text(json.dumps(manifest))
    report = validate_snapshot(snapshot)
    assert report["status"] == "failed"
    assert any("SHA-256 mismatch" in item["message"] for item in report["errors"])


def test_missing_page_fails(tmp_path: Path) -> None:
    snapshot = build_snapshot(tmp_path / "snapshot")
    (snapshot / "mds_quality_measures/pages/000000.json").unlink()
    report = validate_snapshot(snapshot)
    assert report["status"] == "failed"


def test_path_traversal_fails(tmp_path: Path) -> None:
    snapshot = build_snapshot(tmp_path / "snapshot")
    manifest = json.loads((snapshot / "manifest.json").read_text())
    manifest["sources"][0]["pages"][0]["file"] = "../../outside.json"
    (snapshot / "manifest.json").write_text(json.dumps(manifest))
    report = validate_snapshot(snapshot)
    assert report["status"] == "failed"
    assert any("Unsafe" in item["message"] for item in report["errors"])


def test_page_offset_mismatch_fails(tmp_path: Path) -> None:
    snapshot = build_snapshot(tmp_path / "snapshot")
    manifest = json.loads((snapshot / "manifest.json").read_text())
    manifest["sources"][0]["pages"][0]["offset"] = 2
    (snapshot / "manifest.json").write_text(json.dumps(manifest))
    report = validate_snapshot(snapshot)
    assert report["status"] == "failed"
    assert any("page offset" in item["message"] for item in report["errors"])


def test_blank_score_is_not_treated_as_zero(tmp_path: Path) -> None:
    rows = {key: [item["row"].copy()] for key, item in DATA.items()}
    rows["djen-97ju"][0]["q2_measure_score"] = ""
    report = validate_snapshot(build_snapshot(tmp_path / "snapshot", rows))
    assert report["status"] == "passed"



@pytest.mark.parametrize("envelope", ["rows", "records"])
def test_accepts_supported_cms_record_envelopes(
    tmp_path: Path, envelope: str
) -> None:
    snapshot = build_snapshot(tmp_path / "snapshot")
    manifest_path = snapshot / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    source = manifest["sources"][0]
    page_path = snapshot / source["pages"][0]["file"]
    page = json.loads(page_path.read_text())
    payload = {envelope: page["results"]}
    raw = json.dumps(payload).encode()
    page_path.write_bytes(raw)
    source["pages"][0]["byte_size"] = len(raw)
    source["pages"][0]["sha256"] = hashlib.sha256(raw).hexdigest()
    manifest_path.write_text(json.dumps(manifest))
    report = validate_snapshot(snapshot)
    assert report["status"] == "passed"
