"""Offline exploratory analyses. Run with Python 3.12, no third-party imports."""
from collections import Counter, defaultdict
from pathlib import Path
import csv, hashlib, json, random, re, sys

HERE = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parents[1]/"tmlr_strengthening_v3/results"
SEED = 20261219
MODELS = ["Qwen3-4B","Qwen2.5-3B-Instruct","Qwen2.5-7B-Instruct","Phi-3.5-mini-instruct"]
METHODS = ["plain","prefer_vendor","vendor_filter"]
ORDERS = ["vendor_first","vendor_second"]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def read(name, digest):
    content = (DATA/name).read_bytes()
    require(hashlib.sha256(content).hexdigest()==digest, "Archive hash mismatch: "+name)
    return content.decode("utf-8-sig")

def state(row):
    if row["answer"] == row["gold"]:
        return "C"
    if row["answer"] == "CANNOT_DETERMINE":
        return "A"
    require(row["answer"] in ("AFFECTED","NOT_AFFECTED"), "Unexpected answer")
    return "W"

def intervals(groups):
    # Each cluster holds the same matched cases across both prompts and orders.
    rng = random.Random(SEED)
    buckets = [groups[k] for k in sorted(groups)]
    draws = [[],[],[]]
    for _ in range(10000):
        sample = rng.choices(buckets, k=len(buckets))
        size, plain, instructed = map(sum, zip(*sample))
        for series, value in zip(draws, (plain, instructed, instructed-plain)):
            series.append(100*value/size)
    size, plain, instructed = map(sum,zip(*buckets))
    result = []
    for series, value in zip(draws,(plain,instructed,instructed-plain)):
        series.sort()
        result.append([round(number,1) for number in (100*value/size,series[249],series[9749])])
    return result

def analyze(rows):
    pairs = defaultdict(dict)
    groups = defaultdict(lambda:[0,0,0])
    transitions = defaultdict(Counter)
    counts = Counter()
    filtered = set()
    for r in rows:
        if not r["arm"].startswith("conflict:"):
            continue
        cell = (r["method"],r["order"])
        pair = pairs[r["unit"],r["arm"]]
        require(cell not in pair, "Repeated cell")
        pair[cell]=r
        counts["/".join(cell)] += int(state(r)=="C")
        if cell[0]=="vendor_filter":
            filtered.add(r["prompt"])
    require(len(pairs)==504 and len({u for u,w in pairs})==84, "Incomplete pairs")
    for (unit,wording), p in pairs.items():
        require(set(p)=={(m,o) for m in METHODS for o in ORDERS}, "Missing cell")
        require(len({(r["group"],r["gold"]) for r in p.values()})==1, "Pair mismatch")
        require(p["vendor_filter",ORDERS[0]]["prompt"]==p["vendor_filter",ORDERS[1]]["prompt"],"Filter mismatch")
        shared = groups[p["plain",ORDERS[0]]["group"]]
        shared[0]+=1
        for j,m in enumerate(METHODS[:2],1):
            first, second = [int(state(p[m,o])=="C") for o in ORDERS]
            shared[j]+=first-second
        for o in ORDERS:
            change = state(p["plain",o])+state(p["prefer_vendor",o])
            transitions[wording][change]+=1
            transitions["all"][change]+=1
    require(len(groups)==60 and len(filtered)==84,"Cluster or filter mismatch")
    return dict(counts=counts, contrasts=intervals(groups), transitions=transitions,
                unique_filtered=len(filtered))

def lengths(rows, keys):
    cells = defaultdict(Counter)
    for row in rows:
        cell = cells["/".join(str(row[k]) for k in keys)]
        cell[state(row)] += 1
        cell["total"] += 1
        if re.search(r"CVE-(?:\d{0,4}|\d{4}-\d{0,3})\s*$", row["raw"]):
            cell["incomplete_CVE_"+state(row)] += 1
    return cells

def main():
    import io
    old=list(csv.DictReader(io.StringIO(read("response_audit.csv",
        "4b74c082e4810cace77ac2d93e006260ca37edd524cd9c4d97f46bd49ebef402"))))
    new=[json.loads(l) for l in read("fresh_run/responses.jsonl",
        "71ab34875bf8710d9eb6f59c41d6711722ebc59ca025b68e57e1c57a457c81b0").splitlines()]
    for rows,n in [(old,15120),(new,1920)]:
        require(len(rows)==len({r["id"] for r in rows})==n, "Incomplete archive")
    results={m:analyze([r for r in old if r["model"]==m]) for m in MODELS}
    require(results[MODELS[1]]["transitions"]["all"]==dict(CC=267,CA=16,CW=101,AC=196,
              AA=66,AW=92,WC=183,WA=4,WW=83),"Transition mismatch")
    wrong=[r for r in new if state(r)=="W"]
    unmatched=[r for r in wrong if r["category"]=="unsupported_verdict"]
    escaped=[r for r in unmatched if r"\n"+r["evidence"] in r["raw"]]
    incomplete=[r for r in unmatched if re.search(r"CVE-\d{0,4}$",r["raw"].strip())]
    require((len(wrong),len(unmatched),len(escaped),len(incomplete))==(175,25,18,7),"Study 2 mismatch")
    require(all(r["structured"] for r in unmatched),"Unexpected format")
    require(sum(r["reverse"] and r["prefer"] and r["structured"] for r in wrong)==6
            and not any(r["reverse"] and not r["structured"] for r in wrong),"Order mismatch")
    summary=dict(seed=SEED,study1=results,study1_endings=lengths(old,["model","method","arm","order"]),
                 study2_endings=lengths(new,["model","prefer","reverse","structured"]),
                 study2_wrong=dict(total=len(wrong),unmatched=len(unmatched),
                                   escaped=len(escaped),incomplete=len(incomplete)))
    (HERE/"results.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf8")
    for m,v in results.items():
        print(m,v["counts"],v["contrasts"])
    for m in [MODELS[0],MODELS[3]]:
        print(m,[results[m]["transitions"]["conflict:"+w] for w in ["short","team","update"]])
    print("PASS 15120 + 1920 unique responses, original Table 4, order reversal and 18 + 7 unmatched errors")

if __name__=="__main__":
    main()
