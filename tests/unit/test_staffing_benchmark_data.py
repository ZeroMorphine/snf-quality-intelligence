from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from snf_quality_intelligence.staffing_benchmark_data import (
    load_staffing_benchmark_context,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CROSSWALK_PATH = REPO_ROOT / "config" / "staffing_benchmark_crosswalk.json"
CROSSWALK = json.loads(CROSSWALK_PATH.read_text(encoding="utf-8"))
P1_COLUMNS = list(dict.fromkeys(
    entry["p1_column"]
    for entry in CROSSWALK["entries"]
    if entry["p1_column"] is not None
))


def _provider_attributes() -> dict[str, object]:
    return {
        "reported_nurse_aide_staffing_hours_per_resident_per_day": "2.35",
        "reported_lpn_staffing_hours_per_resident_per_day": "0.86",
        "reported_rn_staffing_hours_per_resident_per_day": "0.69164",
        "reported_licensed_staffing_hours_per_resident_per_day": "1.55",
        "reported_total_nurse_staffing_hours_per_resident_per_day": "3.90085",
        "total_number_of_nurse_staff_hours_per_resident_per_day_on_the_weekend": "3.43",
        "registered_nurse_hours_per_resident_per_day_on_the_weekend": "0.48",
        "reported_physical_therapist_staffing_hours_per_resident_per_day": "0.07",
        "total_nursing_staff_turnover": "45.3",
        "registered_nurse_turnover": "42.5",
        "number_of_administrators_who_have_left_the_nursing_home": "1",
        "nursing_case_mix_index": "1.41025",
        "nursing_case_mix_index_ratio": "0.82631",
        "case_mix_nurse_aide_staffing_hours_per_resident_per_day": "1.93965",
        "case_mix_lpn_staffing_hours_per_resident_per_day": "0.71217",
        "case_mix_rn_staffing_hours_per_resident_per_day": "0.68621",
        "case_mix_total_nurse_staffing_hours_per_resident_per_day": "3.87024",
        "case_mix_weekend_total_nurse_staffing_hours_per_resident_per_day": "3.40609",
        "adjusted_nurse_aide_staffing_hours_per_resident_per_day": "2.91",
        "adjusted_lpn_staffing_hours_per_resident_per_day": "1.30",
        "adjusted_rn_staffing_hours_per_resident_per_day": "0.71",
        "adjusted_total_nurse_staffing_hours_per_resident_per_day": "4.92",
        "adjusted_weekend_total_nurse_staffing_hours_per_resident_per_day": "3.80",
        "staffing_rating_footnote": None,
        "reported_staffing_footnote": "",
        "physical_therapist_staffing_footnote": "12",
        "total_nursing_staff_turnover_footnote": "28",
        "registered_nurse_turnover_footnote": None,
        "administrator_turnover_footnote": "0",
    }


def _benchmark_row(
    geography: str,
    *,
    processing_date: str = "2026-11-01",
    overrides: dict[str, str | None] | None = None,
) -> dict[str, str | None]:
    values: dict[str, str | None] = {
        "State or Nation": geography,
        "Processing Date": processing_date,
    }
    for column in P1_COLUMNS:
        values[column] = "3.0"
    is_wisconsin = geography == "WI"
    values.update({
        "Staffing Rating": "4.0" if is_wisconsin else "3.0",
        "Reported Nurse Aide Staffing Hours per Resident per Day": (
            "2.40" if is_wisconsin else "2.35"
        ),
        "Reported LPN Staffing Hours per Resident per Day": (
            "0.90" if is_wisconsin else "0.86"
        ),
        "Reported RN Staffing Hours per Resident per Day": (
            "0.55" if is_wisconsin else "0.69"
        ),
        "Reported Licensed Staffing Hours per Resident per Day": (
            "1.45" if is_wisconsin else "1.55"
        ),
        "Reported Total Nurse Staffing Hours per Resident per Day": (
            "3.85" if is_wisconsin else "3.90"
        ),
        "Total number of nurse staff hours per resident per day on the weekend": (
            "3.50" if is_wisconsin else "3.43"
        ),
        "Registered Nurse hours per resident per day on the weekend": (
            "0.49" if is_wisconsin else "0.48"
        ),
        "Reported Physical Therapist Staffing Hours per Resident Per Day": (
            "0.08" if is_wisconsin else "0.07"
        ),
        "Total nursing staff turnover": "46.0" if is_wisconsin else "45.3",
        "Registered Nurse turnover": "43.0" if is_wisconsin else "42.5",
        "Number of administrators who have left the nursing home": (
            "1.0" if is_wisconsin else "0.5"
        ),
        "Nursing Case-Mix Index": "1.45" if is_wisconsin else "1.41",
        "Case-Mix RN Staffing Hours per Resident per Day": (
            "0.70" if is_wisconsin else "0.69"
        ),
        "Case-Mix Total Nurse Staffing Hours per Resident per Day": (
            "3.90" if is_wisconsin else "3.87"
        ),
        "Case-Mix Weekend Total Nurse Staffing Hours per Resident per Day": (
            "3.43" if is_wisconsin else "3.41"
        ),
    })
    values.update(overrides or {})
    return values


def _build_database(
    path: Path,
    *,
    ccn: str = "525554",
    provider_source_id: str = "4pq5-n9py",
    attributes: dict[str, object] | None = None,
    duplicate_provider: bool = False,
    wi_rows: int = 1,
    nation_rows: int = 1,
    p1_processing_date: str = "2026-11-01",
    metadata_processing_date: str = "2026-11-01",
    source_dataset_id: str = "xcdc-v8bm",
    target_ccn: str = "525554",
    invariance_verified: bool = True,
    p1_overrides: dict[str, dict[str, str | None]] | None = None,
) -> Path:
    connection = duckdb.connect(str(path))
    connection.execute(
        """
        CREATE TABLE provider_information (
            ccn VARCHAR,
            provider_name VARCHAR,
            source_dataset_id VARCHAR,
            source_processing_date VARCHAR,
            staffing_rating VARCHAR,
            source_attributes JSON
        )
        """
    )
    provider = (
        ccn,
        "Bethel Home — Miravida Living",
        provider_source_id,
        "2026-10-01",
        "4",
        json.dumps(attributes if attributes is not None else _provider_attributes()),
    )
    connection.execute(
        "INSERT INTO provider_information VALUES (?, ?, ?, ?, ?, CAST(? AS JSON))",
        provider,
    )
    if duplicate_provider:
        connection.execute(
            "INSERT INTO provider_information VALUES (?, ?, ?, ?, ?, CAST(? AS JSON))",
            provider,
        )

    definitions = ", ".join(
        f'"{column}" VARCHAR'
        for column in ["State or Nation", *P1_COLUMNS, "Processing Date"]
    )
    connection.execute(f"CREATE TABLE state_us_averages ({definitions})")
    for _ in range(wi_rows):
        row = _benchmark_row(
            "WI",
            processing_date=p1_processing_date,
            overrides=(p1_overrides or {}).get("WI"),
        )
        columns = ["State or Nation", *P1_COLUMNS, "Processing Date"]
        connection.execute(
            "INSERT INTO state_us_averages VALUES ("
            + ", ".join(["?"] * len(columns))
            + ")",
            [row.get(column) for column in columns],
        )
    for _ in range(nation_rows):
        row = _benchmark_row(
            "NATION",
            processing_date=p1_processing_date,
            overrides=(p1_overrides or {}).get("NATION"),
        )
        columns = ["State or Nation", *P1_COLUMNS, "Processing Date"]
        connection.execute(
            "INSERT INTO state_us_averages VALUES ("
            + ", ".join(["?"] * len(columns))
            + ")",
            [row.get(column) for column in columns],
        )

    connection.execute(
        """
        CREATE TABLE benchmark_run_metadata (
            run_id VARCHAR,
            source_dataset_id VARCHAR,
            target_ccn VARCHAR,
            benchmark_processing_date VARCHAR,
            p0_table_invariance_verified BOOLEAN,
            source_p0_database_sha256 VARCHAR,
            crosswalk_sha256 VARCHAR
        )
        """
    )
    connection.execute(
        "INSERT INTO benchmark_run_metadata VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            "benchmark-run-001",
            source_dataset_id,
            target_ccn,
            metadata_processing_date,
            invariance_verified,
            "a" * 64,
            "b" * 64,
        ],
    )
    connection.close()
    return path


def test_loads_facility_wisconsin_and_national_context_without_deltas(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "staffing-context.duckdb")

    result = load_staffing_benchmark_context(database)

    fields = {item["key"]: item for item in result["entries"]}
    aide = fields["nurse_aide_hours"]
    assert aide["facility"]["value"] == "2.35"
    assert aide["wisconsin"]["value"] == "2.40"
    assert aide["national"]["value"] == "2.35"
    assert aide["status"] == "context_only"
    assert "delta" not in aide
    assert result["provider_source_processing_date"] == "2026-10-01"
    assert result["benchmark_processing_date"] == "2026-11-01"
    assert result["run_metadata"]["run_id"] == "benchmark-run-001"


def test_us_only_fields_have_no_wisconsin_value_returned(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "us-only.duckdb")

    result = load_staffing_benchmark_context(database)

    fields = {item["key"]: item for item in result["entries"]}
    rn_hours = fields["rn_hours"]
    assert rn_hours["geography_policy"] == "NATION_ONLY"
    assert rn_hours["wisconsin"] == {
        "value": None,
        "state": "not_applicable",
    }
    assert rn_hours["national"]["value"] == "0.69"
    assert "0.55" not in str(rn_hours["wisconsin"])


def test_facility_only_fields_do_not_have_benchmark_values(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "facility-only.duckdb")

    result = load_staffing_benchmark_context(database)

    fields = {item["key"]: item for item in result["entries"]}
    ratio = fields["nursing_case_mix_index_ratio"]
    assert ratio["facility"]["value"] == "0.82631"
    assert ratio["wisconsin"]["state"] == "not_applicable"
    assert ratio["national"]["state"] == "not_applicable"


def test_preserves_provider_and_benchmark_field_states(tmp_path: Path) -> None:
    attributes = _provider_attributes()
    attributes["reported_staffing_footnote"] = ""
    attributes["physical_therapist_staffing_footnote"] = None
    del attributes["total_nursing_staff_turnover_footnote"]
    attributes["administrator_turnover_footnote"] = "0"
    database = _build_database(tmp_path / "field-states.duckdb", attributes=attributes)

    result = load_staffing_benchmark_context(database)
    footnotes = {item["key"]: item for item in result["footnotes"]}

    assert footnotes["reported_staffing_footnote"]["facility"]["state"] == "blank"
    assert (
        footnotes["physical_therapist_staffing_footnote"]["facility"]["state"]
        == "explicit_null"
    )
    assert (
        footnotes["total_nursing_staff_turnover_footnote"]["facility"]["state"]
        == "missing_field"
    )
    assert footnotes["administrator_turnover_footnote"]["facility"]["value"] == "0"
    assert footnotes["administrator_turnover_footnote"]["facility"]["state"] == "present"


def test_rejects_duplicate_provider_rows(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "duplicate-provider.duckdb", duplicate_provider=True)

    with pytest.raises(ValueError, match="exactly one Provider Information row"):
        load_staffing_benchmark_context(database)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"provider_source_id": "other"}, "Provider Information"),
        ({"source_dataset_id": "other"}, "Benchmark dataset"),
        ({"target_ccn": "000000"}, "benchmark metadata row"),
        ({"invariance_verified": False}, "invariance"),
        ({"wi_rows": 2}, "exactly one WI"),
        ({"nation_rows": 0}, "exactly one NATION"),
        ({"p1_processing_date": "2026-10-01"}, "processing date"),
        ({"metadata_processing_date": "2026-10-02"}, "processing date"),
    ],
)
def test_rejects_unverified_or_ambiguous_benchmark_inputs(
    tmp_path: Path, kwargs: dict, message: str
) -> None:
    database = _build_database(tmp_path / "invalid-input.duckdb", **kwargs)

    with pytest.raises(ValueError, match=message):
        load_staffing_benchmark_context(database)


def test_rejects_malformed_provider_attributes(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "malformed-attributes.duckdb")
    connection = duckdb.connect(str(database))
    connection.execute(
        "UPDATE provider_information SET source_attributes = CAST('[]' AS JSON)"
    )
    connection.close()

    with pytest.raises(ValueError, match="source_attributes"):
        load_staffing_benchmark_context(database)


def test_loader_preserves_database_hash(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "read-only.duckdb")
    before = hashlib.sha256(database.read_bytes()).hexdigest()

    load_staffing_benchmark_context(database)

    after = hashlib.sha256(database.read_bytes()).hexdigest()
    assert after == before



def test_preserves_missing_blank_and_zero_in_p1_geography_values(
    tmp_path: Path,
) -> None:
    column = "Reported Nurse Aide Staffing Hours per Resident per Day"
    database = _build_database(
        tmp_path / "p1-value-states.duckdb",
        p1_overrides={
            "WI": {column: None},
            "NATION": {column: ""},
        },
    )

    result = load_staffing_benchmark_context(database)
    aide = next(item for item in result["entries"] if item["key"] == "nurse_aide_hours")

    assert aide["wisconsin"] == {"value": None, "state": "missing_value"}
    assert aide["national"] == {"value": "", "state": "blank"}

    connection = duckdb.connect(str(database))
    connection.execute(
        """
        UPDATE state_us_averages
        SET "Reported Nurse Aide Staffing Hours per Resident per Day" = '0'
        WHERE "State or Nation" = 'WI'
        """
    )
    connection.close()
    zero_result = load_staffing_benchmark_context(database)
    zero_aide = next(
        item for item in zero_result["entries"] if item["key"] == "nurse_aide_hours"
    )
    assert zero_aide["wisconsin"] == {"value": "0", "state": "present"}
