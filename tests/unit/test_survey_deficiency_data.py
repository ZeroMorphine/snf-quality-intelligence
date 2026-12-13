from __future__ import annotations

import hashlib
import json
from pathlib import Path

import duckdb
import pytest

from snf_quality_intelligence.survey_deficiency_data import (
    SURVEY_DEFICIENCY_FIELDS,
    load_survey_deficiency_summary,
)


def _attributes() -> dict[str, object]:
    return {
        "rating_cycle_1_standard_survey_footnote": None,
        "rating_cycle_1_total_number_of_health_deficiencies": "",
        "rating_cycle_1_number_of_standard_health_deficiencies": "0",
        "rating_cycle_1_number_of_complaint_health_deficiencies": "3",
        "rating_cycle_1_health_deficiency_score": "18.25",
        "rating_cycle_1_number_of_health_revisits": "1",
        "rating_cycle_1_health_revisit_score": "5",
        "rating_cycle_1_total_health_score": "23.25",
        "rating_cycle_2_standard_health_survey_date": "2025-05-09",
        "rating_cycle_2_standard_survey_footnote": "",
        "rating_cycle_2_3_total_number_of_health_deficiencies": "12",
        "rating_cycle_2_number_of_standard_health_deficiencies": "6",
        "rating_cycle_2_3_number_of_complaint_health_deficiencies": "4",
        "rating_cycle_2_3_health_deficiency_score": "42",
        "rating_cycle_2_3_number_of_health_revisits": "2",
        "rating_cycle_2_3_health_revisit_score": "10",
        "rating_cycle_2_3_total_health_score": "52",
        "total_weighted_health_survey_score": "75.25",
        "number_of_citations_from_infection_control_inspections": "2",
    }


def _build_database(
    path: Path,
    *,
    ccn: str = "525554",
    source_dataset_id: str = "4pq5-n9py",
    attributes: dict[str, object] | None = None,
    attributes_json: str | None = None,
    attributes_type: str = "JSON",
    duplicate_provider: bool = False,
    source_attributes_column: bool = True,
) -> Path:
    connection = duckdb.connect(str(path))
    source_column = (
        f", source_attributes {attributes_type}" if source_attributes_column else ""
    )
    connection.execute(
        f"""
        CREATE TABLE provider_information (
            ccn VARCHAR,
            provider_name VARCHAR,
            source_dataset_id VARCHAR,
            source_processing_date VARCHAR
            {source_column}
        )
        """
    )
    payload = (
        attributes_json
        if attributes_json is not None
        else json.dumps(attributes if attributes is not None else _attributes())
    )
    if source_attributes_column:
        cast = "CAST(? AS JSON)" if attributes_type == "JSON" else "?"
        statement = (
            "INSERT INTO provider_information VALUES (?, ?, ?, ?, " + cast + ")"
        )
        stored_payload = 1 if attributes_type == "INTEGER" else payload
        values = (
            ccn,
            "Bethel Home — Miravida Living",
            source_dataset_id,
            "2026-10-01",
            stored_payload,
        )
    else:
        statement = "INSERT INTO provider_information VALUES (?, ?, ?, ?)"
        values = (ccn, "Bethel Home — Miravida Living", source_dataset_id, "2026-10-01")
    connection.execute(statement, values)
    if duplicate_provider:
        connection.execute(statement, values)
    connection.close()
    return path


def test_loads_cycle_summary_fields_and_their_cms_semantics(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "survey-summary.duckdb")

    result = load_survey_deficiency_summary(database)

    assert result["ccn"] == "525554"
    assert result["provider_name"] == "Bethel Home — Miravida Living"
    assert result["source_dataset_id"] == "4pq5-n9py"
    assert result["source_processing_date"] == "2026-10-01"
    assert result["lineage"] is None
    assert result["source_record_sha256"] is None
    assert set(result["fields"]) == set(SURVEY_DEFICIENCY_FIELDS)
    assert result["fields"]["rating_cycle_1_number_of_standard_health_deficiencies"] == {
        "value": "0",
        "state": "present",
    }
    assert result["fields"]["rating_cycle_2_3_total_number_of_health_deficiencies"] == {
        "value": "12",
        "state": "present",
    }
    assert result["fields"]["number_of_citations_from_infection_control_inspections"] == {
        "value": "2",
        "state": "present",
    }


def test_preserves_absent_null_blank_and_zero_as_distinct_states(
    tmp_path: Path,
) -> None:
    database = _build_database(tmp_path / "field-states.duckdb")

    result = load_survey_deficiency_summary(database)
    fields = result["fields"]

    assert fields["rating_cycle_1_standard_survey_health_date"] == {
        "value": None,
        "state": "missing_field",
    }
    assert fields["rating_cycle_1_standard_survey_footnote"] == {
        "value": None,
        "state": "explicit_null",
    }
    assert fields["rating_cycle_1_total_number_of_health_deficiencies"] == {
        "value": "",
        "state": "blank",
    }
    assert fields["rating_cycle_1_number_of_standard_health_deficiencies"] == {
        "value": "0",
        "state": "present",
    }


def test_rejects_missing_database(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="DuckDB database"):
        load_survey_deficiency_summary(tmp_path / "missing.duckdb")


def test_rejects_missing_required_provider_information_schema(
    tmp_path: Path,
) -> None:
    database = _build_database(
        tmp_path / "missing-attributes.duckdb",
        source_attributes_column=False,
    )

    with pytest.raises(ValueError, match="source_attributes"):
        load_survey_deficiency_summary(database)


def test_rejects_duplicate_provider_rows(tmp_path: Path) -> None:
    database = _build_database(
        tmp_path / "duplicate-provider.duckdb",
        duplicate_provider=True,
    )

    with pytest.raises(ValueError, match="exactly one provider"):
        load_survey_deficiency_summary(database)


def test_rejects_non_provider_information_source(tmp_path: Path) -> None:
    database = _build_database(
        tmp_path / "wrong-source.duckdb",
        source_dataset_id="tbry-pc2d",
    )

    with pytest.raises(ValueError, match="P0 Provider Information"):
        load_survey_deficiency_summary(database)


@pytest.mark.parametrize(
    "payload",
    ["not-json", "[]", '"text"', "null", "42"],
)
def test_rejects_invalid_or_non_object_source_attributes(
    tmp_path: Path,
    payload: str,
) -> None:
    database = _build_database(
        tmp_path / "invalid-attributes.duckdb",
        attributes_json=payload,
        attributes_type="VARCHAR",
    )

    with pytest.raises(ValueError, match="source_attributes"):
        load_survey_deficiency_summary(database)


def test_rejects_unsupported_source_attributes_column_type(
    tmp_path: Path,
) -> None:
    database = _build_database(
        tmp_path / "invalid-type.duckdb",
        attributes_type="INTEGER",
        attributes={"some": "value"},
    )

    with pytest.raises(ValueError, match="source_attributes"):
        load_survey_deficiency_summary(database)


def test_loader_does_not_modify_database_file(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "read-only.duckdb")
    before = hashlib.sha256(database.read_bytes()).hexdigest()

    load_survey_deficiency_summary(database)

    after = hashlib.sha256(database.read_bytes()).hexdigest()
    assert after == before


def test_returns_existing_source_lineage_when_available(tmp_path: Path) -> None:
    database = _build_database(tmp_path / "with-lineage.duckdb")
    connection = duckdb.connect(str(database))
    lineage = {
        "bronze_snapshot_id": "cms-p0-2026-10-01",
        "bronze_page_file": "provider_information/page-0001.json",
        "bronze_page_offset": 0,
        "bronze_record_index": 7,
    }
    source_hash = "a" * 64
    connection.execute("ALTER TABLE provider_information ADD COLUMN lineage JSON")
    connection.execute(
        "ALTER TABLE provider_information ADD COLUMN source_record_sha256 VARCHAR"
    )
    connection.execute(
        "UPDATE provider_information SET lineage = CAST(? AS JSON), source_record_sha256 = ?",
        [json.dumps(lineage), source_hash],
    )
    connection.close()

    result = load_survey_deficiency_summary(database)

    assert result["lineage"] == lineage
    assert result["source_record_sha256"] == source_hash
