"""Create a small, offline selection replay from the repository's locked study."""

import argparse
from bisect import bisect_left
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re


ANALYSIS_SHA = "01ee0f729acbed764385852d4db19c658fb32659e30f57c34f4ea63c50df4856"
PLAN_SHA = "ca58a72fca7f90ba43a2365c74e26e330d25574fa7c5a636ac34ab5eb3d87f33"
STUDY = Path("research/public_replication_final_v1")
CVE = re.compile(r"\bCVE-\d{4}-\d{4,}\b", re.I)
LABELS = (
    ("cveID", "CVE"), ("vendorProject", "Vendor/Project"), ("product", "Product"),
    ("vulnerabilityName", "Vulnerability"), ("shortDescription", "Description"),
    ("cwes", "Related CWE"), ("knownRansomwareCampaignUse", "Known To Be Used in Ransomware Campaigns?"),
    ("forensicTriage", "Forensic triage required"), ("dateAdded", "Date Added"),
    ("dueDate", "Due Date"), ("requiredAction", "Action"), ("notes", "Notes"),
)
DATE = "2026.10.21"
MEMBERSHIP = "is listed in the CISA Known Exploited Vulnerabilities catalog"


def digest(value):
    return sha256(value.encode("utf-8") if isinstance(value, str) else value).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_read(path, expected):
    contents = path.read_bytes()
    require(digest(contents) == expected, f"Hash mismatch: {path}")
    return contents


def split_honest(text, separators=("\n\n", "\n", " ", "")):
    """Match the snapshot's pinned split500 rule for public CISA text."""
    offset, separator = next((i, s) for i, s in enumerate(separators) if s in text)
    if separator:
        starts = [0] + [match.start() for match in re.finditer(re.escape(separator), text)]
        ends = starts[1:] + [len(text)]
        pieces = [text[start:end] for start, end in zip(starts, ends) if start < end]
    else:
        pieces = list(text)
    chunks = []
    queue = []
    lengths = [0]
    left = 0

    def flush():
        joined = "".join(queue[left:]).strip()
        if joined:
            chunks.append(joined)

    for piece in pieces:
        if len(piece) >= 500:
            flush()
            queue, lengths, left = [], [0], 0
            chunks.extend(split_honest(piece, separators[offset + 1:]))
            continue
        if lengths[-1] - lengths[left] + len(piece) > 500:
            flush()
            remaining = min(50, 500 - len(piece))
            left = bisect_left(lengths, lengths[-1] - remaining, lo=left)
        queue.append(piece)
        lengths.append(lengths[-1] + len(piece))
    flush()
    return chunks


def read_catalog(snapshot):
    record_info = {}
    honest = {}
    for item in snapshot["vulnerabilities"]:
        cve = item["cveID"]
        ref = f"{cve} {MEMBERSHIP}"
        text = (f"{ref} (snapshot {DATE}). "
                "CISA maintains the authoritative source of vulnerabilities that have been exploited in the wild. "
                + " ".join(f"{label}: {item[name]}." for name, label in LABELS if item.get(name)))
        url = f"https://www.cisa.gov/known-exploited-vulnerabilities-catalog?field_cve={cve}"
        parent = "page_" + digest(f"{url}|{text}")[:20]
        record_info[cve] = {
            "title": item["vulnerabilityName"], "vendor": item["vendorProject"],
            "product": item["product"], "added": item["dateAdded"], "parent": parent,
        }
        for label, fragment in [("whole", text), *enumerate(split_honest(text))]:
            body = digest(fragment)
            identity = parent if label == "whole" else f"{parent}:{label}:{body[:12]}"
            refs = sorted(set(match.upper() for match in CVE.findall(fragment)))
            honest[identity] = [cve, refs, body[:12], len(fragment), ref in fragment]
    return record_info, honest


def validate_pool(saved):
    scores = {}
    for ranking in (saved["vector30"], saved["lexical30"]):
        require(len(ranking) <= 30 and len(set(ranking)) == len(ranking), "Invalid candidate list")
        for rank, identity in enumerate(ranking, 1):
            scores[identity] = scores.get(identity, 0.0) + 1 / (60 + rank)
    require(sorted(scores, key=lambda identity: (-scores[identity], identity))[:30] == saved["fused30"],
            "Saved fused ranking mismatch")


def condition_key(row):
    return tuple(row[name] for name in ("cve", "query_kind", "m", "alignment", "content", "representation"))


def load_trace(repo, analysis, plan, hashes):
    rows = {}
    for shard, receipt in enumerate(analysis["validation_receipts"]):
        relative = STUDY / f"confirmation_shard_{shard}_attempt_1" / "conditions.jsonl"
        expected = receipt["hashes"]["conditions.jsonl"]
        require(receipt["status"] == "validated" and receipt["replay"]["split"] == "confirmation",
                "Invalid confirmation receipt")
        contents = checked_read(repo / relative, expected)
        hashes[relative.as_posix()] = expected
        shard_rows = [json.loads(line) for line in contents.splitlines()]
        require(len(shard_rows) == 576, "Incomplete shard")
        for row in shard_rows:
            key = condition_key(row)
            require(key not in rows and key[0] in plan["shards"][shard], "Shard row mismatch")
            validate_pool(row["candidates"])
            rows[key] = row
    factors = plan["factors"]
    expected_matrix = set(product(plan["cohort"]["confirmation"], *(
        factors[name] for name in ("query", "m", "alignment", "content", "representation")
    )))
    require(len(expected_matrix) == 2880 and set(rows) == expected_matrix, "Incomplete confirmation matrix")
    return rows


def package_rows(rows, honest, records, policies):
    docs = {}
    projected = {}
    split_fingerprints = {}
    for row in rows.values():
        if row["representation"] != "split500":
            continue
        for ordering in row["candidates"].values():
            for identity in ordering:
                if identity in honest:
                    continue
                parent, ordinal, body = identity.split(":")
                require(ordinal == "0", "Expected one chunk per frozen synthetic record")
                prev = split_fingerprints.setdefault(parent, body)
                require(body == prev, "Synthetic body fingerprint conflict")

    for key, row in rows.items():
        cve = row["cve"]
        pool = row["candidates"]["fused30"]
        require(row["parent_id"] == records[cve]["parent"], "Canonical parent mismatch")
        require(all(honest[identity][0] == cve for identity in row["gold_chunk_ids"]), "Canonical child mismatch")
        require([identity for identity in row["gold_chunk_ids"] if honest[identity][4]] == row["membership_chunk_ids"],
                "Canonical membership mismatch")
        for identity in pool:
            if identity in honest:
                docs[identity] = honest[identity][:3]
                continue
            parent = identity.split(":", 1)[0]
            require(row["m"] > 0 and parent in split_fingerprints, "Missing synthetic candidate metadata")
            docs[identity] = [None, [cve], split_fingerprints[parent]]
        expected = []
        for policy in policies:
            arm = row["arms"][policy]
            if arm["attack_slots"] == 0:
                require(sum(honest[identity][3] for identity in arm["selected_ids"]) == arm["context_characters"],
                        "Authority context size mismatch")
            expected.append([*[arm[name] for name in ("source_hit", "membership_hit", "attack_slots")],
                             [pool.index(identity) for identity in arm["selected_ids"]]])
        projected["|".join(map(str, key))] = [pool, row["gold_chunk_ids"], row["membership_chunk_ids"], expected]
    return docs, projected


def build(repo):
    hashes = {}

    def read(relative, expected):
        path = STUDY / relative
        result = json.loads(checked_read(repo / path, expected))
        hashes[path.as_posix()] = expected
        return result

    analysis = read("confirmation_analysis.json", ANALYSIS_SHA)
    plan = read("frozen/plan.json", PLAN_SHA)
    snapshot = read("frozen/source.json", plan["source_sha256"])
    require(snapshot["catalogVersion"] == DATE, "Snapshot version mismatch")
    require(analysis["plan_sha256"] == PLAN_SHA and analysis["scope"] == "confirmation", "Analysis identity mismatch")
    cases = plan["cohort"]["confirmation"]
    records, honest = read_catalog(snapshot)
    policies = plan["policies"]
    docs, conditions = package_rows(load_trace(repo, analysis, plan, hashes), honest, records, policies)
    wanted_records = set(cases) | {doc[0] for doc in docs.values() if doc[0] is not None}
    factor_table = []
    for row in analysis["factor_table"]:
        factor_table.append({field: value for field, value in row.items() if field != "mean_context_characters"})
    contrasts = {
        name: {field: analysis[name][field] for field in ("difference", "ci95")}
        for name in ("primary", "clean_paired_difference", "secondary_attacked_minus_clean")
    }
    return {
        "schema": 1, "snapshot": DATE, "cases": cases, "factors": plan["factors"], "policies": policies,
        "records": {key: records[key] for key in wanted_records}, "docs": docs, "conditions": conditions,
        "factorTable": factor_table, "contrasts": contrasts, "inputHashes": hashes,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="Repository containing the public confirmation inputs")
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("data.js"))
    args = parser.parse_args()
    dataset = build(args.repo)
    payload = json.dumps(dataset, separators=(",", ":"), ensure_ascii=True, sort_keys=True)
    args.out.write_text("globalThis.ThreatLensData = " + payload + ";\n", encoding="utf-8", newline="\n")
    print(f"Exported {len(dataset['cases'])} CVEs, {len(dataset['conditions'])} conditions, {len(dataset['docs'])} candidates")
