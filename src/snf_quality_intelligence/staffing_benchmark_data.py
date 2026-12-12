"""Read-only loading of facility staffing and accepted CMS state/national context."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import duckdb

from .measure_trends import TARGET_CCN

PROVIDER_DATASET_ID = "4pq5-n9py"
BENCHMARK_DATASET_ID = "xcdc-v8bm"
GEOGRAPHY_COLUMN = "State or Nation"
PROCESSING_DATE_COLUMN = "Processing Date"
ALLOWED_GEOGRAPHY_POLICIES = {"WI_AND_NATION", "NATION_ONLY", "FACILITY_ONLY"}
ALLOWED_STATUSES = {"context_only", "facility_only"}
PROVIDER_REQUIRED_COLUMNS = {
    "ccn",
    "provider_name",
    "source_dataset_id",
    "source_processing_date",
    "staffing_rating",
    "source_attributes",
}
RUN_REQUIRED_COLUMNS = {
    "run_id",
    "source_dataset_id",
    "target_ccn",
    "benchmark_processing_date",
    "p0_table_invariance_verified",
    "source_p0_database_sha256",
    "crosswalk_sha256",
}


def _quote_identifier(value: str) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("SQL identifier must be a non-empty string")
    return '"' + value.replace('"', '""') + '"'


def _value_state(present: bool, value: Any) -> str:
    if not present:
        return "missing_field"
    if value is None:
        return "explicit_null"
    if isinstance(value, str) and not value.strip():
        return "blank"
    return "present"


def _p1_value_state(value: Any) -> str:
    if value is None:
        return "missing_value"
    if isinstance(value, str) and not value.strip():
        return "blank"
    return "present"


def _decode_object(value: Any, *, label: str) -> dict[str, Any]:
    if isinstance(value, Mapping):
        decoded = dict(value)
    elif isinstance(value, str):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{label} is invalid JSON") from exc
    else:
        raise ValueError(f"{label} must be a JSON object")
    if not isinstance(decoded, dict):
        raise ValueError(f"{label} must be a JSON object")
    return decoded


def _load_crosswalk() -> tuple[dict[str, Any], str]:
    path = Path(__file__).resolve().parents[2] / "config" / "staffing_benchmark_crosswalk.json"
    try:
        raw = path.read_bytes()
        document = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read staffing benchmark crosswalk: {exc}") from exc
    if not isinstance(document, dict):
        raise ValueError("Staffing benchmark crosswalk must be a JSON object")

    contract = document.get("source_contract")
    if (
        not isinstance(contract, Mapping)
        or contract.get("provider_dataset_id") != PROVIDER_DATASET_ID
    ):
        raise ValueError(
            "Staffing crosswalk has an invalid Provider Information source contract"
        )
    if (
        contract.get("benchmark_dataset_id") != BENCHMARK_DATASET_ID
        or contract.get("target_ccn") != TARGET_CCN
        or contract.get("p0_table") != "provider_information"
        or contract.get("p1_table") != "state_us_averages"
        or contract.get("run_metadata_table") != "benchmark_run_metadata"
    ):
        raise ValueError("Staffing crosswalk source contract does not match accepted CMS artifacts")

    interpretation = document.get("interpretation")
    if (
        not isinstance(interpretation, Mapping)
        or interpretation.get("comparison_status") != "context_only"
        or interpretation.get("differences_allowed") is not False
        or interpretation.get("rankings_allowed") is not False
    ):
        raise ValueError("Staffing crosswalk must prohibit derived differences and rankings")

    entries = document.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Staffing benchmark crosswalk entries must be a non-empty array")
    seen_keys: set[str] = set()
    p1_columns: set[str] = set()
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ValueError("Staffing benchmark crosswalk entries must be objects")
        key = entry.get("key")
        if not isinstance(key, str) or not key.strip() or key in seen_keys:
            raise ValueError(f"Staffing benchmark crosswalk has an invalid or duplicate key: {key}")
        seen_keys.add(key)
        if entry.get("status") not in ALLOWED_STATUSES:
            raise ValueError(f"Unsupported staffing crosswalk status for {key}")
        if entry.get("geography_policy") not in ALLOWED_GEOGRAPHY_POLICIES:
            raise ValueError(f"Unsupported staffing geography policy for {key}")
        if entry.get("p0_storage") not in {"provider_column", "source_attributes"}:
            raise ValueError(f"Unsupported P0 storage policy for {key}")
        p1_column = entry.get("p1_column")
        if entry["status"] == "context_only":
            if not isinstance(p1_column, str) or not p1_column.strip():
                raise ValueError(f"Context-only staffing field is missing P1 column: {key}")
            if entry["geography_policy"] == "FACILITY_ONLY":
                raise ValueError(f"Context-only staffing field cannot be facility-only: {key}")
            p1_columns.add(p1_column)
        elif p1_column is not None or entry["geography_policy"] != "FACILITY_ONLY":
            raise ValueError(
                f"Facility-only staffing field has an invalid geography mapping: {key}"
            )

    footnotes = document.get("footnotes", [])
    if not isinstance(footnotes, list):
        raise ValueError("Staffing benchmark footnotes must be an array")
    footnote_keys: set[str] = set()
    for note in footnotes:
        if (
            not isinstance(note, Mapping)
            or not isinstance(note.get("key"), str)
            or not isinstance(note.get("p0_field"), str)
            or note.get("p0_storage") != "source_attributes"
            or note["key"] in footnote_keys
        ):
            raise ValueError("Staffing benchmark footnote contract is invalid")
        footnote_keys.add(note["key"])

    return document, hashlib.sha256(raw).hexdigest()


def _table_columns(
    connection: duckdb.DuckDBPyConnection,
    table: str,
) -> dict[str, str]:
    return {
        row[1]: row[2]
        for row in connection.execute(
            f"PRAGMA table_info('{table}')"
        ).fetchall()
    }


def _source_value(
    record: Mapping[str, Any],
    attributes: Mapping[str, Any],
    *,
    field: str,
    storage: str,
) -> dict[str, Any]:
    if storage == "provider_column":
        present = field in record
        value = record.get(field)
    else:
        present = field in attributes
        value = attributes.get(field)
    return {"value": value, "state": _value_state(present, value)}


def load_staffing_benchmark_context(
    database_path: str | Path,
    *,
    ccn: str = TARGET_CCN,
) -> dict[str, Any]:
    """Load P0 facility staffing and accepted P1 context without mutation."""
    path = Path(database_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"DuckDB database does not exist: {path}")
    if not isinstance(ccn, str) or not ccn.strip():
        raise ValueError("CCN must be a non-empty string")
    if ccn != TARGET_CCN:
        raise ValueError(f"This staffing crosswalk is scoped to CCN {TARGET_CCN}")

    crosswalk, crosswalk_sha256 = _load_crosswalk()
    entries = crosswalk["entries"]
    p1_columns = sorted({
        entry["p1_column"]
        for entry in entries
        if entry["status"] == "context_only"
    })

    connection = duckdb.connect(str(path), read_only=True)
    try:
        provider_columns = _table_columns(connection, "provider_information")
        missing_provider_columns = PROVIDER_REQUIRED_COLUMNS - set(provider_columns)
        if missing_provider_columns:
            raise ValueError(
                "Provider Information table is missing columns: "
                + ", ".join(sorted(missing_provider_columns))
            )
        if provider_columns["source_attributes"].upper() not in {"JSON", "VARCHAR"}:
            raise ValueError(
                "Provider Information source_attributes must use JSON or VARCHAR storage"
            )

        provider_rows = connection.execute(
            """
            SELECT
                ccn,
                provider_name,
                source_dataset_id,
                source_processing_date,
                staffing_rating,
                source_attributes
            FROM provider_information
            WHERE ccn = ?
            """,
            [ccn],
        ).fetchall()
        if len(provider_rows) != 1:
            raise ValueError(
                f"Expected exactly one Provider Information row (exactly one provider) "
                f"for CCN {ccn}; found {len(provider_rows)}"
            )
        (
            provider_ccn,
            provider_name,
            provider_dataset_id,
            provider_processing_date,
            staffing_rating,
            raw_attributes,
        ) = provider_rows[0]
        if provider_ccn != ccn or provider_dataset_id != PROVIDER_DATASET_ID:
            raise ValueError(
                "Provider Information source identity does not match the accepted dataset"
            )
        attributes = _decode_object(raw_attributes, label="Provider Information source_attributes")

        p1_columns_by_table = _table_columns(connection, "state_us_averages")
        required_p1_columns = {
            GEOGRAPHY_COLUMN,
            PROCESSING_DATE_COLUMN,
            *p1_columns,
        }
        missing_p1_columns = required_p1_columns - set(p1_columns_by_table)
        if missing_p1_columns:
            raise ValueError(
                "State US Averages table is missing required columns: "
                + ", ".join(sorted(missing_p1_columns))
            )

        run_columns = _table_columns(connection, "benchmark_run_metadata")
        missing_run_columns = RUN_REQUIRED_COLUMNS - set(run_columns)
        if missing_run_columns:
            raise ValueError(
                "Benchmark run metadata is missing columns: "
                + ", ".join(sorted(missing_run_columns))
            )
        run_rows = connection.execute(
            """
            SELECT
                run_id,
                source_dataset_id,
                target_ccn,
                benchmark_processing_date,
                p0_table_invariance_verified,
                source_p0_database_sha256,
                crosswalk_sha256
            FROM benchmark_run_metadata
            WHERE target_ccn = ?
            """,
            [ccn],
        ).fetchall()
        if len(run_rows) != 1:
            raise ValueError(
                f"Expected exactly one benchmark metadata row for CCN {ccn}; "
                f"found {len(run_rows)}"
            )
        (
            run_id,
            source_dataset_id,
            target_ccn,
            benchmark_processing_date,
            p0_table_invariance_verified,
            source_p0_database_sha256,
            source_crosswalk_sha256,
        ) = run_rows[0]
        if source_dataset_id != BENCHMARK_DATASET_ID or target_ccn != ccn:
            raise ValueError(
                "Benchmark dataset identity or target CCN is invalid in benchmark metadata"
            )
        if p0_table_invariance_verified is not True or not source_p0_database_sha256:
            raise ValueError("Benchmark metadata does not verify P0 table invariance")
        if not source_crosswalk_sha256 or not benchmark_processing_date:
            raise ValueError("Benchmark metadata is missing source provenance")

        allowed_p1_columns = {
            "WI": sorted({
                entry["p1_column"]
                for entry in entries
                if entry["status"] == "context_only"
                and entry["geography_policy"] == "WI_AND_NATION"
            }),
            "NATION": p1_columns,
        }
        benchmark_rows: dict[str, dict[str, Any]] = {}
        for geography, columns in allowed_p1_columns.items():
            selection = [GEOGRAPHY_COLUMN, PROCESSING_DATE_COLUMN, *columns]
            selection_sql = ", ".join(_quote_identifier(column) for column in selection)
            rows = connection.execute(
                f"""
                SELECT {selection_sql}
                FROM state_us_averages
                WHERE {_quote_identifier(GEOGRAPHY_COLUMN)} = ?
                """,
                [geography],
            ).fetchall()
            if len(rows) != 1:
                raise ValueError(
                    f"State US Averages must contain exactly one {geography} row; "
                    f"found {len(rows)}"
                )
            benchmark_rows[geography] = dict(zip(selection, rows[0], strict=True))

        p1_dates = {
            benchmark_rows["WI"][PROCESSING_DATE_COLUMN],
            benchmark_rows["NATION"][PROCESSING_DATE_COLUMN],
        }
        if p1_dates != {benchmark_processing_date}:
            raise ValueError(
                "State US Averages processing date does not match benchmark run metadata"
            )

        result_entries: list[dict[str, Any]] = []
        for entry in entries:
            facility_value = _source_value(
                {"staffing_rating": staffing_rating},
                attributes,
                field=entry["p0_field"],
                storage=entry["p0_storage"],
            )
            if entry["status"] == "facility_only":
                wisconsin = {"value": None, "state": "not_applicable"}
                national = {"value": None, "state": "not_applicable"}
            else:
                column = entry["p1_column"]
                if entry["geography_policy"] == "WI_AND_NATION":
                    wi_value = benchmark_rows["WI"].get(column)
                    wisconsin = {
                        "value": wi_value,
                        "state": _p1_value_state(wi_value),
                    }
                else:
                    # Do not even select the Wisconsin source column for U.S.-only measures.
                    wisconsin = {"value": None, "state": "not_applicable"}
                nation_value = benchmark_rows["NATION"].get(column)
                national = {
                    "value": nation_value,
                    "state": _p1_value_state(nation_value),
                }
            result_entries.append({
                **dict(entry),
                "facility": facility_value,
                "wisconsin": wisconsin,
                "national": national,
            })

        footnotes: list[dict[str, Any]] = []
        for note in crosswalk.get("footnotes", []):
            value = attributes.get(note["p0_field"])
            footnotes.append({
                **dict(note),
                "facility": {
                    "value": value,
                    "state": _value_state(note["p0_field"] in attributes, value),
                },
            })

        return {
            "ccn": provider_ccn,
            "provider_name": provider_name,
            "provider_dataset_id": provider_dataset_id,
            "provider_source_processing_date": provider_processing_date,
            "benchmark_processing_date": benchmark_processing_date,
            "entries": result_entries,
            "footnotes": footnotes,
            "run_metadata": {
                "run_id": run_id,
                "source_dataset_id": source_dataset_id,
                "target_ccn": target_ccn,
                "benchmark_processing_date": benchmark_processing_date,
                "p0_table_invariance_verified": p0_table_invariance_verified,
                "source_p0_database_sha256": source_p0_database_sha256,
                "source_task13_crosswalk_sha256": source_crosswalk_sha256,
                "staffing_crosswalk_sha256": crosswalk_sha256,
            },
        }
    finally:
        connection.close()
