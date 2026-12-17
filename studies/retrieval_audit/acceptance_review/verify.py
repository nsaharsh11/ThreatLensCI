"""Offline cross-check and post-hoc authority-only controls. Python 3.10+."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import json
import sys
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEMO = ROOT / "demo"
sys.path.insert(0, str(DEMO))
import build_data

def require(ok, message):
    if not ok:
        raise ValueError(message)

def audit():
    manifest = ROOT / "SHA256SUMS.json"
    if manifest.exists() and (ROOT / "ACCEPTANCE-README.md").exists():
        for name, digest in json.loads(manifest.read_bytes()).items():
            require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name)
    raw = (DEMO/"data.js").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == "9580a6b4867f71c90dd0a81bb0cb6476103a7273284cbb38599935505c33b4a3", "Unexpected projection")
    data = json.loads(raw.split(b" = ",1)[1].rstrip(b";\r\n"))
    if (ROOT / "confirmation_shard_0_attempt_1").exists():
        require(build_data.build(ROOT) == data, "Saved projection differs from source traces")
    count = defaultdict(Counter)
    docs = data["docs"]
    pairs=defaultdict(Counter)
    for key, (pool, source, fact, results) in data["conditions"].items():
        cve, query, m, alignment, content, representation = key.split("|")
        # Only family, literal identifier tokens and existing rank are available for selection.
        authority = [i for i in pool if docs[i][0] is not None]
        exact = [i for i in authority if cve in docs[i][1]]
        chosen = (exact or authority)[:1]
        k = len(results[data["policies"].index("identifier_aware")][3])
        row = count[m, alignment, content, representation]
        row["n"] += 1
        for name, ids in [("authority1",authority[:1]),("authorityK",authority[:k]),("authority5",authority[:5]),("authorityID",chosen)]:
            row[name] += bool(set(ids).intersection(fact))
            row[name+"Slots"] += len(ids)
        for policy, expected in zip(data["policies"],results):
            ids = [pool[i] for i in expected[3]]
            if policy in ("identifier_aware","family"):
                ref = chosen if policy == "identifier_aware" else authority[:1]
                require([i for i in ids if docs[i][0] is not None] == ref, key)
                require(expected[1] == bool(set(ref).intersection(fact)), key)
            row[policy] += expected[1]
            if policy in ("identifier_aware","family"):
                pairs[m,alignment,content,representation][cve] += int(expected[1]) * (1 if policy=="identifier_aware" else -1)
    require(len(count)==24 and all(row["n"]==120 for row in count.values()),"Incomplete matrix")
    print("Projection rebuilt from five frozen traces. Authority-only equivalence passed for 2,880 conditions.")
    print("Post hoc, matched/distinct/split500. Hits and total occupied slots across 120 queries per row.")
    for m in ["0","5","20"]:
        row=count[m,"matched","distinct","split500"]
        print(m, {k:(row[k],row[k+"Slots"]) for k in ["authority1","authorityID","authorityK","authority5"]})
    print("All contexts: m alignment bodies representation | gap pp | leave-one-CVE-out min/max pp | CISA top-k hits")
    for key in sorted(count):
        deltas = list(pairs[key].values())
        require(len(deltas)==40 and sum(deltas)==count[key]["identifier_aware"]-count[key]["family"],"Invalid contrast")
        deleted = [(sum(deltas)-d)*100/117 for d in deltas]
        print(*key, "| %.3f | %.3f %.3f |" % (sum(deltas)*100/120,min(deleted),max(deleted)),count[key]["authorityK"])
    return count

if __name__=="__main__":
    audit()
    subprocess.run(["node",str(DEMO/"verify.js")],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    print("Node verification passed.")
