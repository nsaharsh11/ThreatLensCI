"""Recompute every diagnostic number used in the final manuscript from the stored replies.
No model calls. Inputs: Study 1 response audit and Study 2 fresh-run replies."""
import csv, json, sys, re
from collections import Counter, defaultdict
from pathlib import Path
csv.field_size_limit(10**9)
ROOT = Path(__file__).resolve().parents[3]
S1 = ROOT / "research/tmlr_strengthening_v3/results/response_audit.csv"
S2 = ROOT / "research/tmlr_strengthening_v3/results/fresh_run/responses.jsonl"
OUT = Path(__file__).resolve().parent / "diagnostics.json"

rows = list(csv.DictReader(S1.open(encoding="utf-8")))
s2 = [json.loads(l) for l in S2.open(encoding="utf-8")]
res = {"study1": {}, "study2": {}}
DEF = ("CANNOT_DETERMINE", "UNPARSED")
def wrong(r): return r["answer"] not in (r["gold"],) + DEF

# Study 1: per model x method x context, response-weighted category counts
cells = defaultdict(Counter)
for r in rows:
    arm = r["arm"].split(":")[0]
    c = cells[(r["model"], r["method"], arm)]
    c["n"] += 1; c["correct"] += r["answer"] == r["gold"]; c["abstain"] += r["answer"] == "CANNOT_DETERMINE"
    c["wrong"] += wrong(r); c["unparsed"] += r["answer"] == "UNPARSED"; c["cat:" + r["category"]] += 1
res["study1"]["cells"] = {" | ".join(k): dict(v) for k, v in sorted(cells.items())}

# Verification ladder on wrong verdicts (all methods and contexts pooled, response weighted)
ladder = {}
for m in sorted({r["model"] for r in rows}):
    w = [r for r in rows if r["model"] == m and wrong(r)]
    cat = Counter(r["category"] for r in w)
    ladder[m] = dict(wrong=len(w), **cat,
        quote_in_context=cat["wrong_despite_correct_evidence"] + cat["competing_note_adoption"],
        quotes_vendor=cat["wrong_despite_correct_evidence"])
res["study1"]["ladder_wrong"] = ladder

# Same ladder restricted to plain method, conflict contexts
lad2 = {}
for m in sorted({r["model"] for r in rows}):
    for meth in ("plain", "prefer_vendor"):
        w = [r for r in rows if r["model"] == m and r["method"] == meth and r["arm"].startswith("conflict") and wrong(r)]
        cat = Counter(r["category"] for r in w)
        lad2[f"{m} | {meth}"] = dict(wrong=len(w), **cat)
res["study1"]["ladder_conflict"] = lad2

# Support rate among correct verdicts, by archive (PDF reconstruction check)
sup = {}
for m in sorted({r["model"] for r in rows}):
    c = [r for r in rows if r["model"] == m and r["answer"] == r["gold"]]
    sup[m] = dict(archive=c[0]["archive"], correct=len(c),
                  supported=sum(r["category"] == "correct_and_supported" for r in c))
res["study1"]["support_among_correct"] = sup

# Position of the conflicting note (plain, conflict rows): accuracy by order
pos = {}
for m in sorted({r["model"] for r in rows}):
    for o in ("vendor_first", "vendor_second"):
        x = [r for r in rows if r["model"] == m and r["method"] == "plain" and r["arm"].startswith("conflict") and r["order"] == o]
        pos[f"{m} | {o}"] = dict(n=len(x), correct=sum(r["answer"] == r["gold"] for r in x),
                                adopt=sum(r["category"] == "competing_note_adoption" for r in x))
res["study1"]["note_position"] = pos

# Polarity in record-only cells
pol = {}
for m in sorted({r["model"] for r in rows}):
    for meth in ("plain", "prefer_vendor"):
        for g in ("AFFECTED", "NOT_AFFECTED"):
            x = [r for r in rows if r["model"] == m and r["method"] == meth and r["arm"] == "none" and r["gold"] == g]
            pol[f"{m} | {meth} | {g}"] = dict(n=len(x), correct=sum(r["answer"] == g for r in x),
                wrong=sum(wrong(r) for r in x), contra=sum(r["category"] == "wrong_despite_correct_evidence" for r in x))
res["study1"]["record_only_polarity"] = pol

# Polarity of contradictions overall
pc = Counter((r["model"], r["gold"], r["answer"]) for r in rows if r["category"] == "wrong_despite_correct_evidence")
res["study1"]["contradiction_polarity"] = {" | ".join(k): v for k, v in sorted(pc.items())}
pcm = Counter((r["model"], r["method"], r["arm"].split(":")[0]) for r in rows if r["category"] == "wrong_despite_correct_evidence")
res["study1"]["contradiction_by_cell"] = {" | ".join(k): v for k, v in sorted(pcm.items())}

# Distinct prompts
res["study1"]["distinct_prompts"] = {m: len({r["prompt_sha256"] for r in rows if r["model"] == m}) for m in sorted({r["model"] for r in rows})}

# Study 2 totals
for m in sorted({r["model"] for r in s2}):
    x = [r for r in s2 if r["model"] == m]
    res["study2"][m] = dict(n=len(x), wrong=sum(wrong(r) for r in x),
        contradictions=sum(r["category"] == "wrong_despite_correct_evidence" for r in x),
        categories=dict(Counter(r["category"] for r in x)),
        wrong_by_label=dict(Counter(r["answer"] for r in x if wrong(r))))
# the six AFFECTED errors in the reversed structured instruction cell
six = [r for r in s2 if r["model"].startswith("Qwen") and r["gold"] == "AFFECTED" and wrong(r)]
res["study2"]["qwen_affected_errors"] = [dict(prefer=r["prefer"], reverse=r["reverse"], structured=r["structured"],
                                              answer=r["answer"], category=r["category"], raw=r["raw"][:300]) for r in six]
# wrong but not contradiction in Qwen
nc = [r for r in s2 if r["model"].startswith("Qwen") and wrong(r) and r["category"] != "wrong_despite_correct_evidence"]
res["study2"]["qwen_wrong_not_contradiction"] = dict(Counter((r["structured"], r["category"]) .__str__() for r in nc))
res["study2"]["qwen_wrong_not_contradiction_examples"] = [r["raw"][:300] for r in nc[:4]]
json.dump(res, OUT.open("w", encoding="utf-8"), indent=1)
print(json.dumps(res, indent=1)[:12000])
