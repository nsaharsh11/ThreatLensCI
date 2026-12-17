"""Verify the archived study and reproduce its scores without running models."""

import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

from study import jobs_for, score, validate_cases


ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "artifacts"
EXPORT_SHA256 = "82d1f68f344b16524c07d5846064811c5bd9c95fd39a183651f04b0cfe9cc4a3"
FROZEN_FILES = ("study.py", "cloud_run.py", "PROTOCOL.md", "manifest.json")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def replay():
    export = (ARTIFACTS / "strengthening_results.zip").read_bytes()
    if sha256(export) != EXPORT_SHA256:
        raise ValueError("Run archive checksum mismatch")
    with ZipFile(ARTIFACTS / "locked_study.zip") as frozen, ZipFile(io.BytesIO(export)) as run:
        lock_bytes = frozen.read("LOCK.json")
        lock = json.loads(lock_bytes)
        if run.read("LOCK.json") != lock_bytes or set(lock["hashes"]) != set(FROZEN_FILES):
            raise ValueError("Study and run locks differ or have an unexpected schema")
        for filename in FROZEN_FILES:
            payload = frozen.read(filename)
            if sha256(payload) != lock["hashes"][filename]:
                raise ValueError(f"Invalid frozen artifact: {filename}")
            if filename != "manifest.json":
                checkout = (ROOT / filename).read_text(encoding="utf-8").encode("utf-8")
                if checkout != payload:
                    raise ValueError(f"Checkout differs from frozen artifact: {filename}")

        cases = json.loads(frozen.read("manifest.json"))
        validate_cases(cases)
        state = json.loads(run.read("checkpoint.json"))
        if state["lock_sha256"] != sha256(lock_bytes):
            raise ValueError("Checkpoint lock mismatch")

        jobs = list(jobs_for(cases))
        rows, summary = score(jobs, state["responses"])
        expected = [dict(row, environment_id=state["row_environment"][row["id"]]) for row in rows]
        archived_rows = [json.loads(line) for line in run.read("responses.jsonl").splitlines()]
        if expected != archived_rows or summary != json.loads(run.read("summary.json")):
            raise ValueError("Replayed rows or analysis differ from the run archive")
        if summary != json.loads((ARTIFACTS / "summary.json").read_bytes()):
            raise ValueError("Published summary differs from the replay")
        with (ARTIFACTS / "condition_table.csv").open(encoding="utf-8", newline="") as table:
            conditions = list(csv.DictReader(table))
        expected_conditions = [{key: str(value) for key, value in cell.items()} for cell in summary["cells"]]
        if conditions != expected_conditions:
            raise ValueError("Published condition table differs from the replay")
        return len(cases), len(rows), summary


if __name__ == "__main__":
    cases, responses, summary = replay()
    print(f"Verified {cases} cases, {responses:,} response rows, and the full summary.")
    for name, effect in summary["effects"].items():
        point, lower, upper = effect["points_ci"]
        print(f"{name:22} {point:+5.1f} pp   [{lower:+5.1f}, {upper:+5.1f}]")
