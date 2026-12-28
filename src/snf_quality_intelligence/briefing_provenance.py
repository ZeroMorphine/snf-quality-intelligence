"""Validate generation identity and write a draft without replacing existing files."""

import hashlib
import json
import re
from contextlib import ExitStack
from datetime import datetime, timedelta
from pathlib import Path

from .briefing_drafting import BRIEFING_DRAFT_SCHEMA
from .briefing_publication import compute_payload_sha256


def verify_database(path: Path, expected: str) -> str:
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if digest != expected:
        raise ValueError("Database does not match the accepted TASK-0014 SHA-256")
    return digest


def validate_source(payload, ccn, run_id, digest):
    facility = payload.get("facility")
    source = payload.get("source_snapshot")
    if (
        not isinstance(facility, dict)
        or facility.get("ccn") != ccn
        or not isinstance(facility.get("name"), str)
        or not facility["name"].strip()
        or payload.get("schema_version") != "1.0"
        or not isinstance(source, dict)
        or source.get("read_only") is not True
        or source.get("source_tables_unchanged") is not True
        or source.get("validation_status") != "passed"
        or source.get("task_0014_run_id") != run_id
        or source.get("accepted_derivative_sha256") != digest
        or not isinstance(source.get("upstream_source_sha256"), str)
        or not re.fullmatch("[a-f0-9]{64}", source["upstream_source_sha256"])
    ):
        raise ValueError("Invalid facility, payload schema or TASK-0014 source snapshot")
    try:
        timestamp = datetime.fromisoformat(source.get("processed_at_utc"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid TASK-0014 processing time") from exc
    if timestamp.utcoffset() != timedelta(0):
        raise ValueError("TASK-0014 processing time must be UTC")


def write_pair(output, sidecar, data, *, payload, draft, model, before, after, stdout=None):
    if before != after or before != payload["source_snapshot"]["accepted_derivative_sha256"]:
        raise ValueError("Database changed during generation")
    audit = {
        "audit_version": "1.1",
        "facility": payload["facility"],
        "source_snapshot": payload["source_snapshot"],
        "database": {"sha256_before": before, "sha256_after": after},
        "payload_schema_version": payload["schema_version"],
        "payload_sha256": compute_payload_sha256(payload),
        "draft_schema_version": draft["schema_version"],
        "draft_sha256": compute_payload_sha256(draft),
        "provider": "openai" if model else "local",
        "model": model,
        "prompt_version": "wording-v2" if model else "local-template-v2",
        "schema_sha256": compute_payload_sha256(BRIEFING_DRAFT_SCHEMA),
        "evaluation": "passed",
        "artifact": {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()},
        "human_review": "pending",
        "distribution_approved": False,
    }
    record = (json.dumps(audit, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with ExitStack() as cleanup:
        for path, content in ((sidecar, record), (output, data)):
            if path is None:
                continue
            with path.open("xb") as handle:
                cleanup.callback(path.unlink, missing_ok=True)
                if handle.write(content) != len(content):
                    raise OSError("Incomplete briefing write")
        if output is None and stdout is not None:
            if stdout.write(data) != len(data):
                raise OSError("Incomplete briefing stdout")
            stdout.flush()
        cleanup.pop_all()
