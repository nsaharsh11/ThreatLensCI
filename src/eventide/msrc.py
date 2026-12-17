"""Extract CVE-scoped assertions and acquire verifiable CVRF archive captures."""
from __future__ import annotations

import base64
import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from .evidence import MSRC, EvidenceStore, fetch

FLAG = re.compile(r"(?:^|;)\s*Exploited\s*:\s*(Yes|No)\s*(?=;|$)", re.I)
CORRECTION = re.compile(r"\bexploited\s+flag\b|\bexploitation\s+status\b", re.I)
MONTH = re.compile(r"[0-9]{4}-(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)")
ARCHIVE = "https://web.archive.org"
VULN = "{http://www.icasi.org/CVRF/schema/vuln/1.1}"
DOC = "{http://www.icasi.org/CVRF/schema/cvrf/1.1}cvrfdoc"


def field_value(item: dict) -> str:
    return (item.get("Description") or {}).get("Value", "")


def parse(raw: bytes, wanted: set[str]) -> tuple[list[dict], bool]:
    """Return complete CVE records and whether the complete document parsed."""
    if raw.lstrip().startswith(b"{"):
        result = []
        document = json.loads(raw)
        for index, item in enumerate(document["Vulnerability"]):
            cve = item.get("CVE")
            if cve not in wanted:
                continue
            result.append({"cve": cve, "path": f"/Vulnerability/{index}",
                           "flags": [{"value": field_value(t), "index": n} for n, t in
                                     enumerate(item.get("Threats") or []) if t.get("Type") == 1],
                           "revisions": [{"date": r.get("Date"), "number": r.get("Number"),
                                          "value": field_value(r)} for r in item.get("RevisionHistory") or []]})
        return result, True
    # Some archive responses stop at 5 MiB. Use only closed CVE elements from
    # the authentic prefix and never infer absence from that prefix.
    parser = ET.XMLPullParser(events=("start", "end"))
    parser.feed(raw)
    result = []
    index = 0
    complete = True
    root = None
    try:
        for event, node in parser.read_events():
            if root is None:
                if event != "start" or node.tag != DOC:
                    raise ValueError("unexpected CVRF XML root")
                root = node
            if event != "end" or node.tag != VULN + "Vulnerability":
                continue
            cve = node.findtext(VULN + "CVE")
            if cve in wanted:
                threats = node.findall(f"{VULN}Threats/{VULN}Threat")
                revisions = node.findall(f"{VULN}RevisionHistory/{VULN}Revision")
                result.append({"cve": cve, "path": f"/cvrfdoc/Vulnerability[{index + 1}]",
                               "flags": [{"value": t.findtext(VULN + "Description", ""), "index": n}
                                         for n, t in enumerate(threats) if t.get("Type") == "Exploit Status"],
                               "revisions": [{"date": r.findtext(VULN + "Date"),
                                              "number": r.findtext(VULN + "Number"),
                                              "value": r.findtext(VULN + "Description", "")} for r in revisions]})
            index += 1
            node.clear()
        parser.close()
    except ET.ParseError:
        if root is None or len(raw) != 5 * 1024 * 1024:
            raise
        complete = False
    return result, complete


def archive_month(store: EvidenceStore, month: str, limit: int = 2) -> list[dict]:
    if not MONTH.fullmatch(month) or not 1 <= limit <= 4:
        raise ValueError("expected YYYY-Mon and an archive limit of 1–4")
    url = MSRC + month
    params = urlencode({"url": url, "output": "json", "filter": "statuscode:200",
                        "fl": "timestamp,original,digest", "collapse": "digest", "limit": 24})
    index_url = ARCHIVE + "/cdx/search/cdx?" + params
    raw, transport = fetch(index_url, "application/json", max_bytes=100_000)
    index = store.record("archive_index", index_url, "archive_index_fetch", raw,
                         acquired_at=transport["completed_at"], month=month, transport=transport)
    if raw is None:
        return []
    try:
        rows = json.loads(raw)
    except (UnicodeError, ValueError):
        return []
    if not isinstance(rows, list) or not rows or rows[0] != ["timestamp", "original", "digest"]:
        return []
    results = []
    for row in rows[1:]:
        if not isinstance(row, list) or len(row) != 3 or not all(isinstance(v, str) for v in row):
            continue
        stamp, original, digest = row
        if (original != url or not re.fullmatch(r"[0-9]{14}", stamp)
                or not re.fullmatch(r"[A-Z2-7]{32}", digest)):
            continue
        observed = datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        replay_url = f"{ARCHIVE}/web/{stamp}id_/{url}"
        data, receipt = fetch(replay_url)
        actual = base64.b32encode(hashlib.sha1(data).digest()).decode() if data is not None else None
        checked = actual == digest
        results.append(store.record("msrc", url, "archive_replay", data, month=month,
                                    acquired_at=receipt["completed_at"],
                                    observed_at=observed.isoformat() if checked else None,
                                    archive_index_id=index["id"], replay_url=replay_url,
                                    archive_digest=digest, archive_digest_verified=checked, transport=receipt))
        if len(results) >= limit:
            break
    return results


def verify_archive(store: EvidenceStore, receipt: dict, receipts: dict[str, dict], raw: bytes) -> None:
    """Recheck the timestamp and payload against the preserved CDX index."""
    if receipt["kind"] != "archive_replay" or receipt.get("observed_at") is None:
        return
    stamp = datetime.fromisoformat(receipt["observed_at"]).astimezone(timezone.utc).strftime("%Y%m%d%H%M%S")
    index = receipts[receipt["archive_index_id"]]
    digest = base64.b32encode(hashlib.sha1(raw).digest()).decode()
    expected_url = f"{ARCHIVE}/web/{stamp}id_/{receipt['url']}"
    if (index["source"] != "archive_index" or index["month"] != receipt["month"]
            or digest != receipt["archive_digest"] or receipt["replay_url"] != expected_url
            or [stamp, receipt["url"], digest] not in json.loads(store.read(index))[1:]):
        raise ValueError(f"archive replay does not match the preserved CDX entry: {receipt['id']}")


def observations(store: EvidenceStore, wanted: set[str]) -> tuple[dict[str, list[dict]], list[dict]]:
    findings: dict[str, list[dict]] = {cve: [] for cve in wanted}
    coverage = []
    receipts = {receipt["id"]: receipt for receipt in store.receipts()}
    for receipt in receipts.values():
        if receipt["source"] != "msrc":
            continue
        entry = {"receipt_id": receipt["id"], "month": receipt["month"], "kind": receipt["kind"],
                 "observed_at": receipt.get("observed_at")}
        if receipt["sha256"] is None:
            coverage.append({**entry, "status": "FETCH_FAILED"})
            continue
        raw = store.read(receipt)
        verify_archive(store, receipt, receipts, raw)
        try:
            records, complete = parse(raw, wanted)
        except (ValueError, KeyError, ET.ParseError) as exc:
            coverage.append({**entry, "status": "PARSE_FAILED", "error": str(exc)})
            continue
        coverage.append({**entry, "status": "COMPLETE" if complete else "PARTIAL_PREFIX", "matches": len(records)})
        for record in records:
            flags = sorted({value.lower() for item in record["flags"] for value in FLAG.findall(item["value"])})
            findings[record["cve"]].append({**entry, **record, "values": flags, "complete_document": complete})
    return findings, coverage
