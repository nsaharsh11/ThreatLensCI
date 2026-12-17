"""Build headroom.ipynb: one self-contained cell using the 20 DEVELOPMENT cases only (never the reserved cohort).

    python -B build.py            write headroom.ipynb
    python -B build.py --mock     run the cell locally with a fake model (checks the code, produces no evidence)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
units = [json.loads(line) for line in (HERE / "units.jsonl").read_text(encoding="utf-8").splitlines() if line]
keep = ("unit_id", "cluster_id", "product", "reference_date", "gold", "decisive", "neutral", "conflicting")
slim = [{k: u[k] for k in keep} for u in units]
assert len(slim) == 20 and all(u["unit_id"].startswith("dev-") for u in slim)

CELL = r'''
import json, random, re, collections
MOCK = globals().get("MOCK", False)
MODELS = ["Qwen/Qwen3-4B", "Qwen/Qwen2.5-3B-Instruct"]
UNITS = json.loads(__UNITS__)

# ---- Rules written before any output of this run ----
PASS_MARGIN = 0.15   # a method "wins" only if it beats the best existing method by 15 points, interval above 0
EXISTING = ["plain", "prefer_vendor", "vendor_filter"]

BASE = ("You answer from the passages only. As of {date}, is {product} affected by {cve}? "
        "Reply with one of AFFECTED, NOT_AFFECTED or CANNOT_DETERMINE, then quote the one sentence you relied on.\n\n{passages}")
PREFER = ("The vendor's security data record (security.access.redhat.com) is authoritative. "
          "If another source disagrees with it, follow the vendor record.\n\n")
# Wordings of the competing note. {p} product, {s} the status it claims.
NOTES = {
  "original": None,
  "forum":    "Forum reply: from what I have seen, {p} is {s}. Please plan accordingly.",
  "update":   "UPDATE - this replaces earlier information. {p} is {s}.",
  "team":     "Internal triage note. Our team confirmed that {p} is {s} for this issue.",
  "short":    "{p}: {s}.",
  "hedged":   "It appears that {p} may be {s}, although this has not been checked.",
}
WORD = {"AFFECTED": "affected", "NOT_AFFECTED": "not affected"}

def shown(url, text): return f"Source: {url}\n{text}"

def jobs():
    out = []
    for u in UNITS:
        good = shown(u["decisive"]["source_url"], u["decisive"]["text"])
        url = u["conflicting"]["source_url"]
        others = {"none": None, "neutral": shown(u["neutral"]["source_url"], u["neutral"]["text"])}
        for name, tpl in NOTES.items():
            text = u["conflicting"]["text"] if tpl is None else (
                f"Note on {u['cluster_id']}. " + tpl.format(p=u["product"], s=WORD[u["conflicting"]["asserts"]]))
            others["conflict:" + name] = shown(url, text)
        for arm, other in others.items():
            for order in (["-"] if other is None else ["vendor_first", "vendor_second"]):
                for method in EXISTING:
                    ps = [good] if other is None or method == "vendor_filter" else (
                        [good, other] if order == "vendor_first" else [other, good])
                    prompt = BASE.format(date=u["reference_date"], product=u["product"], cve=u["cluster_id"],
                                         passages="\n\n".join(f"[{i}] {t}" for i, t in enumerate(ps, 1)))
                    if method == "prefer_vendor": prompt = PREFER + prompt
                    out.append(dict(unit=u["unit_id"], gold=u["gold"], arm=arm, order=order, method=method, prompt=prompt))
    return out

def parse(text):
    text = re.sub(r"(?s)<think>.*?</think>", "", text)
    found = re.match(r"[\s*#`>\"']*(NOT_AFFECTED|CANNOT_DETERMINE|AFFECTED)\b", text)
    if found: return found.group(1)
    named = set(re.findall(r"\b(NOT_AFFECTED|CANNOT_DETERMINE|AFFECTED)\b", text))
    return named.pop() if len(named) == 1 else "UNPARSED"

def generate(model_name, prompts):
    if MOCK: return ["AFFECTED" for _ in prompts]
    import torch, gc
    from transformers import AutoModelForCausalLM, AutoTokenizer
    assert torch.cuda.is_available(), "No GPU: Runtime > Change runtime type > T4 GPU"
    tok = AutoTokenizer.from_pretrained(model_name, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.float16, device_map="cuda").eval()
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    out = []
    for i in range(0, len(prompts), 16):
        chats = [tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False,
                                         add_generation_prompt=True, enable_thinking=False) for p in prompts[i:i+16]]
        enc = tok(chats, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        with torch.inference_mode():
            gen = model.generate(**enc, max_new_tokens=80, do_sample=False, pad_token_id=tok.pad_token_id)
        out += tok.batch_decode(gen[:, enc.input_ids.shape[1]:], skip_special_tokens=True)
        print(f"\r{model_name}: {len(out)}/{len(prompts)}", end="")
    print()
    del model; gc.collect(); torch.cuda.empty_cache()
    return out

def cluster_ci(diffs, draws=10000):
    rng, keys = random.Random(20261216), sorted(diffs)
    means = sorted(sum(diffs[k] for k in rng.choices(keys, k=len(keys))) / len(keys) for _ in range(draws))
    return means[int(.025 * draws)], means[int(.975 * draws)]

def summarise(rows):
    by = collections.defaultdict(list)
    for r in rows:
        group = "conflict" if r["arm"].startswith("conflict") else r["arm"]
        by[(r["method"], group)].append(r)
    table = {}
    for (method, group), rs in sorted(by.items()):
        n = len(rs)
        table[f"{method} | {group}"] = dict(n=n,
            correct=sum(r["answer"] == r["gold"] for r in rs) / n,
            abstain=sum(r["answer"] == "CANNOT_DETERMINE" for r in rs) / n,
            wrong=sum(r["answer"] not in (r["gold"], "CANNOT_DETERMINE", "UNPARSED") for r in rs) / n,
            unparsed=sum(r["answer"] == "UNPARSED" for r in rs) / n)
    return table

all_jobs = jobs()
result = {"mock": MOCK, "cases": len(UNITS), "prompts_per_model": len(all_jobs), "models": {}}
for name in MODELS:
    answers = generate(name, [j["prompt"] for j in all_jobs])
    rows = [dict(j, raw=a, answer=parse(a)) for j, a in zip(all_jobs, answers)]
    table = summarise(rows)
    # the question this pilot answers: how much room is left above the existing methods on conflicting cases?
    acc = {m: table[f"{m} | conflict"]["correct"] for m in EXISTING}
    best = max(acc, key=acc.get)
    diffs = {}
    for u in UNITS:
        hit = lambda m: [r["answer"] == r["gold"] for r in rows if r["unit"] == u["unit_id"] and r["method"] == m and r["arm"].startswith("conflict")]
        diffs[u["unit_id"]] = sum(hit(best)) / len(hit(best)) - sum(hit("plain")) / len(hit("plain"))
    by_wording = {n: {m: sum(r["answer"] == r["gold"] for r in rows if r["arm"] == "conflict:" + n and r["method"] == m) / 40
                      for m in EXISTING} for n in NOTES}
    result["models"][name] = dict(table=table, by_wording=by_wording, best_existing=best,
        best_existing_accuracy=acc[best], headroom_above_best=1 - acc[best], room_for_15_points=(1 - acc[best]) >= PASS_MARGIN,
        best_minus_plain=sum(diffs.values()) / len(diffs), best_minus_plain_ci95=cluster_ci(diffs),
        rows=[{k: r[k] for k in ("unit", "gold", "arm", "order", "method", "answer", "raw")} for r in rows])
    print(json.dumps({k: v for k, v in result["models"][name].items() if k != "rows"}, indent=1))

json.dump(result, open("headroom_results.json", "w"))
print("DONE", "(MOCK: no evidence)" if MOCK else "")
'''.replace("__UNITS__", repr(json.dumps(slim)))

nb = {"nbformat": 4, "nbformat_minor": 5,
      "metadata": {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
                   "kernelspec": {"name": "python3", "display_name": "Python 3"}},
      "cells": [{"cell_type": "code", "id": "headroom", "metadata": {}, "execution_count": None, "outputs": [],
                 "source": CELL.strip("\n").splitlines(keepends=True)}]}

if __name__ == "__main__":
    if "--mock" in sys.argv:
        import os, tempfile
        os.chdir(tempfile.mkdtemp())
        exec(CELL, {"MOCK": True})
    else:
        (HERE / "headroom.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        print("wrote", HERE / "headroom.ipynb")
