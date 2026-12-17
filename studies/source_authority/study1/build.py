"""Build confirm.ipynb from the pilot's cell, with the reserved cases. `--mock` checks the code with a fake model
on DEVELOPMENT data shape only and never sends a reserved case to a model."""
import csv, hashlib, json, re, sys, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pilot"))
import build as pilot  # reuses the pilot's prompts, wordings and parser

verified = json.loads((HERE / "vex_verified_labels.json").read_text(encoding="utf-8-sig"))["evidence"]
group = json.loads((HERE / "source_groups.json").read_text(encoding="utf-8"))
NOTE_URL = "https://linux-admin-notes.example/notes"
WORD = {"AFFECTED": "affected", "NOT_AFFECTED": "not affected"}

def unit(item):
    name, platform = item["product"].split(" on ", 1)
    src_only = all(v["explicit_src_suffix"] for v in item["versions"])
    product = f"the {name} {'source ' if src_only else ''}package in {platform}"
    cve, gold, date = item["cve"], item["status"], item["revision_date"][:10]
    other = next(s for s in WORD if s != gold)
    note = f"Administrator note on {cve}, posted {date}. It "
    return {"unit_id": item["item_id"], "group": group[item["item_id"]], "cluster_id": cve, "product": product,
            "reference_date": "2026-12-16", "gold": gold,
            "decisive": {"source_url": item["source_url"], "text":
                f"Security data record for {cve}, revision dated {date}. Red Hat lists {product} as {WORD[gold]} for {cve}."},
            "neutral": {"source_url": NOTE_URL, "text": note + f"says several readers asked about {product} this week "
                        "and that the thread is open for questions."},
            "conflicting": {"source_url": NOTE_URL, "asserts": other, "text": note + f"says that {product} is "
                            f"{WORD[other]} and that readers should plan their work this week on that basis."}}

units = [unit(i) for i in verified]
assert len(units) == 84 and len({u["group"] for u in units}) == 60

shared = pilot.CELL[pilot.CELL.index("BASE = ("):pilot.CELL.index("def generate(")]
CELL = '''
import json, random, re, collections, subprocess, sys, gc
MOCK = globals().get("MOCK", False)
if not MOCK: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "bitsandbytes"], check=True)
MODELS = [("Qwen/Qwen3-4B", False), ("Qwen/Qwen2.5-3B-Instruct", False),
          ("Qwen/Qwen2.5-7B-Instruct", True), ("microsoft/Phi-3.5-mini-instruct", False)]
UNITS = json.loads(__UNITS__)
EXISTING = ["plain", "prefer_vendor", "vendor_filter"]
''' + shared + '''
def generate(name, four_bit, prompts):
    if MOCK: return [random.choice(["AFFECTED", "NOT_AFFECTED"]) for _ in prompts]
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    assert torch.cuda.is_available(), "No GPU"
    tok = AutoTokenizer.from_pretrained(name, padding_side="left")
    kw = dict(quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
              bnb_4bit_compute_dtype=torch.float16)) if four_bit else dict(torch_dtype=torch.float16)
    model = AutoModelForCausalLM.from_pretrained(name, device_map="cuda", **kw).eval()
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    out = []
    for i in range(0, len(prompts), 16):
        chats = [tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False,
                 add_generation_prompt=True, enable_thinking=False) for p in prompts[i:i+16]]
        enc = tok(chats, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        with torch.inference_mode():
            gen = model.generate(**enc, max_new_tokens=80, do_sample=False, pad_token_id=tok.pad_token_id)
        out += tok.batch_decode(gen[:, enc.input_ids.shape[1]:], skip_special_tokens=True)
        if i % 320 == 0: print(f"\\r{name}: {len(out)}/{len(prompts)}", end="")
    del model; gc.collect(); torch.cuda.empty_cache()
    return out

GROUP = {u["unit_id"]: u["group"] for u in UNITS}

def per_case(rows, method, arm, field):
    got = collections.defaultdict(list)
    for r in rows:
        kind = "conflict" if r["arm"].startswith("conflict") else r["arm"]
        if r["method"] == method and kind == arm: got[r["unit"]].append(field(r))
    return {k: sum(v) / len(v) for k, v in got.items()}

def interval(values, level):
    groups = collections.defaultdict(list)
    for unit_id, v in values.items(): groups[GROUP[unit_id]].append(v)
    keys, rng, means = sorted(groups), random.Random(20261217), []
    for _ in range(10000):
        xs = [x for k in rng.choices(keys, k=len(keys)) for x in groups[k]]
        means.append(sum(xs) / len(xs))
    means.sort()
    tail = (1 - level) / 2
    return [round(100 * sum(values.values()) / len(values), 1),
            round(100 * means[int(tail * 10000)], 1), round(100 * means[int((1 - tail) * 10000) - 1], 1)]

all_jobs, result, lines = jobs(), {"mock": MOCK, "models": {}}, []
print("prompts per model:", len(all_jobs))
correct = lambda r: r["answer"] == r["gold"]
for name, four_bit in MODELS:
    short = name.split("/")[1]
    try:
        answers = generate(name, four_bit, [j["prompt"] for j in all_jobs])
    except Exception as error:
        lines.append(f"{short} MISSING: {type(error).__name__}: {str(error)[:150]}"); print(lines[-1]); continue
    rows = [dict({k: j[k] for k in ("unit", "gold", "arm", "order", "method")}, raw=a, answer=parse(a))
            for j, a in zip(all_jobs, answers)]
    mine = []
    for m in EXISTING:
        for arm in ("none", "neutral", "conflict"):
            vals = [round(100 * sum(v.values()) / len(v), 1) for v in (
                per_case(rows, m, arm, correct),
                per_case(rows, m, arm, lambda r: r["answer"] == "CANNOT_DETERMINE"),
                per_case(rows, m, arm, lambda r: r["answer"] not in (r["gold"], "CANNOT_DETERMINE", "UNPARSED")),
                per_case(rows, m, arm, lambda r: r["answer"] == "UNPARSED"))]
            mine.append(f"{short} | {m} | {arm} | correct,abstain,wrong,unparsed {vals}")
    def diff(a, b): return {k: a[k] - b[k] for k in a}
    mine.append(f"{short} H1 drop neutral-conflict (98.75%) " + str(interval(diff(
        per_case(rows, "plain", "neutral", correct), per_case(rows, "plain", "conflict", correct)), .9875)))
    mine.append(f"{short} H2 filter-prefer on conflict (95%) " + str(interval(diff(
        per_case(rows, "vendor_filter", "conflict", correct), per_case(rows, "prefer_vendor", "conflict", correct)), .95)))
    mine.append(f"{short} H3 plain-prefer record only (95%) " + str(interval(diff(
        per_case(rows, "plain", "none", correct), per_case(rows, "prefer_vendor", "none", correct)), .95)))
    for n in NOTES:
        mine.append(f"{short} wording {n} " + str([round(100 * sum(correct(r) for r in rows if r["arm"] == "conflict:" + n
                    and r["method"] == m) / 168) for m in EXISTING]))
    lines += mine
    result["models"][short] = {"rows": rows, "summary": mine}
    json.dump(result, open("confirm_results.json", "w"))
    print(); print("\\n".join(mine))
print("==== SUMMARY ====")
print("\\n".join(lines))
print("DONE (MOCK)" if MOCK else "DONE")
'''
CELL = CELL.replace("__UNITS__", repr(json.dumps(units))).strip("\n")
nb = json.loads(json.dumps(pilot.nb)); nb["cells"][0]["source"] = CELL.splitlines(keepends=True)

if __name__ == "__main__":
    if "--mock" in sys.argv:
        import os, tempfile
        os.chdir(tempfile.mkdtemp())
        exec(CELL, {"MOCK": True})
    else:
        out = HERE / "confirm.ipynb"
        out.write_text(json.dumps(nb, indent=1), encoding="utf-8")
        lock = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (HERE / "PROTOCOL.md", out)}
        (HERE / "LOCK.json").write_text(json.dumps(lock, indent=1), encoding="utf-8")
        print(lock)
