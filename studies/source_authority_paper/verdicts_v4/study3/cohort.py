"""Deterministic offline Study 3 inventory; reuses frozen v3 eligibility rules.

Excludes inspected/development/pilot, Study 1 and Study 2 identifiers and
source-title groups. No downloads, model calls, prior output writes or labels.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
V3 = HERE.parents[1]/"tmlr_strengthening_v3"
sys.path.insert(0, str(V3))
v3 = runpy.run_path(str(V3/"cohort.py"))
RECOVERY, ARCHIVE = v3["RECOVERY"], v3["ARCHIVE"]
assemble, table = v3["assemble"], v3["table"]
audit_record, balanced = v3["audit_record"], v3["balanced"]
AS_OF = "2026-12-18"


def main():
    _, _, old = assemble()
    exclude_groups = set(old["development_group_names"])
    val = V3.parent / "tmlr_v2/validation"
    exclude_groups.update(r["source_group"] for r in table(val/"packets/local_key.csv"))
    exclude_cves = set((RECOVERY/"results/inspected_cves.txt").read_text(encoding="utf-8-sig").split())
    exclude_cves.update(r["cve"] for r in table(val/"packets/local_key.csv"))
    exclude_cves.update(json.loads(line)["cluster_id"] for line in (RECOVERY/"dev/units.jsonl").read_text().splitlines())
    study2 = json.loads((V3/"results/cohort_candidate.json").read_bytes())
    exclude_cves.update(c["cve"] for c in study2)
    exclude_groups.update(c["group"] for c in study2)
    extract = runpy.run_path(str(RECOVERY/"count_vex.py"))
    candidates, attempted, stats = [], set(), Counter()
    sources = [(ARCHIVE/m, ARCHIVE/f) for m,f in (("manifest.csv","raw"),("manifest2.csv","raw2"))]
    sources.append((V3/"expansion/manifest.csv",V3/"expansion"))
    for manifest, folder in sources:
        if not manifest.exists():
            continue
        for row in table(manifest):
            if row["path"] in attempted:
                raise ValueError("Duplicate attempted archive path")
            attempted.add(row["path"])
            cve = Path(row["path"]).stem.upper()
            file = folder/f"{cve.lower()}.json"
            if row["status"]!="ok" or not file.exists():
                continue
            if cve in exclude_cves:
                stats["prior_cve"] += 1
                continue
            raw = file.read_bytes()
            fingerprint = sha256(raw).hexdigest()
            if fingerprint!=row["sha256"]:
                raise ValueError(f"{cve}: archive hash mismatch")
            doc = json.loads(raw)
            group = extract["source_of"](doc)
            if not group or group in exclude_groups:
                stats["prior_or_unknown_group"] += 1
                continue
            identifier, statuses, success = extract["pairs"](doc)
            if identifier!=cve or success!="ok":
                stats["ineligible_record"] += 1
                continue
            stamp = doc["document"]["tracking"]["current_release_date"]
            if stamp[:10] > AS_OF:
                stats["post_cutoff"] += 1
                continue
            for platform, package in sorted(statuses):
                if package.lower()!=group:
                    continue
                item_id = sha256(f"{cve}|{platform}|{package}".encode()).hexdigest()[:20]
                draft = dict(item_id=item_id, cve=cve, revision_date=stamp,
                             source_sha256=fingerprint,
                             source_url=f"https://security.access.redhat.com/data/csaf/v2/vex/{row['path']}",
                             product=f"{package} on Red Hat Enterprise Linux {platform}")
                try:
                    record = audit_record(draft, raw)
                except ValueError:
                    stats["exact_resolver_rejection"] += 1
                    continue
                if record["status"]!=statuses[platform,package]:
                    stats["resolver_disagreement"] += 1
                    continue
                candidates.append(dict(record,group=group,query_date=AS_OF))
    choices = balanced(candidates)
    size = max(choices)
    cases = list(choices[size])
    if len({c["cve"] for c in cases}) != size:
        raise ValueError("Duplicate selected CVE")
    if any(c["cve"] in exclude_cves or c["group"] in exclude_groups for c in cases):
        raise ValueError("Prior-study overlap")
    if any(sum(c["status"] == s for c in cases) != size//2 for s in ("AFFECTED", "NOT_AFFECTED")):
        raise ValueError("Unbalanced cohort")
    report = dict(as_of=AS_OF, eligible_cves=len({c["cve"] for c in candidates}),
                  eligible_groups=len({c["group"] for c in candidates}),
                  candidates_by_status=dict(Counter(c["status"] for c in candidates)),
                  eligible_inventory=[dict(cve=cve, group=group, statuses=sorted({c["status"] for c in candidates if c["cve"]==cve and c["group"]==group})) for cve,group in sorted({(c["cve"],c["group"]) for c in candidates})],
                  max_balanced_cases=size, selected_cases=size,
                  selected_by_status=dict(Counter(c["status"] for c in cases)),
                  selected_groups=len({c["group"] for c in cases}),
                  exclusions=dict(stats), excluded_cves=sorted(exclude_cves),
                  excluded_groups=sorted(exclude_groups),
                  archive_paths_scanned=len(attempted), human_reviews=0,
                  selection="Frozen v3 exact dynamic programming; sorted source groups, unique CVEs, at most two per group, capped at 128")
    (HERE/"cohort.json").write_text(json.dumps(cases, indent=2)+"\n", encoding="utf-8")
    (HERE/"COHORT_REPORT.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print({k: report[k] for k in ("eligible_cves", "eligible_groups", "max_balanced_cases", "selected_by_status", "selected_groups")})


if __name__ == "__main__":
    main()

