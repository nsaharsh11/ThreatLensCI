"""Reconstruct historical prompts and audit stored responses. No inference."""
import csv
import hashlib
import json
import random
import re
import runpy
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "study1"
sys.path.insert(0, str(HERE.parents[2]))
from study import classify, digest, interval, norm

KEYS = ("unit", "gold", "arm", "order", "method")

def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def run(out: Path | None = None, write_full: bool = False):
    out = HERE if out is None else Path(out)
    out.mkdir(parents=True, exist_ok=True)
    old = runpy.run_path(str(OLD / "build.py"))
    code = old["CELL"]
    scope = {}
    # Execute only the frozen definitions. The installation guard and run loop are excluded.
    start = code.index("MODELS = ")
    stop = code.index("def generate(")
    exec("import json, re\n" + code[start:stop], scope)
    jobs = {tuple(j[k] for k in KEYS): j["prompt"] for j in scope["jobs"]()}
    unit_info = {u["unit_id"]: u for u in old["units"]}
    data, tables, summary, archive_hashes = [], [], {}, {}
    for filename in ("confirm_results_colab.json", "confirm_results_kaggle_from_pdf.json"):
        path = OLD / filename
        archive_hashes[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
        for model, saved in json.loads(path.read_bytes())["models"].items():
            seen = set()
            for row in saved["rows"]:
                key = tuple(row[k] for k in KEYS)
                if key in seen:
                    raise ValueError(f"Duplicate key: {model}, {key}")
                seen.add(key)
                prompt = jobs[key]
                raw = row["raw"]
                parsed = scope["parse"](raw)
                if parsed != row["answer"] and filename == "confirm_results_colab.json":
                    raise ValueError(f"Original parser mismatch: {model}, {key}")
                parts = [p.strip() for p in re.split(r"\n\[\d+\] Source: [^\n]+\n", prompt)[1:]]
                unit = unit_info[row["unit"]]
                authoritative = unit["decisive"]["text"]
                competing = [p for p in parts if p != authoritative] if row["arm"].startswith("conflict:") else []
                assert authoritative in parts and len(competing) <= 1
                status_sentence = authoritative.split(". Red Hat lists ", 1)[1]
                status_sentence = "Red Hat lists " + status_sentence
                category = classify(raw, row["answer"], row["gold"], status_sentence, competing)
                rid = digest(json.dumps([model, key]))[:20]
                data.append(dict(id=rid, model=model, archive=filename, **{k:row[k] for k in KEYS},
                                 cve=unit["cluster_id"], group=unit["group"], answer=row["answer"],
                                 reparse_matches=parsed == row["answer"], category=category,
                                 prompt_sha256=digest(prompt), prompt=prompt, raw=raw))
            assert seen == set(jobs)
            subset = [r for r in data if r["model"] == model]
            grouped = defaultdict(list)
            cells = defaultdict(list)
            for row in subset:
                arm = row["arm"].split(":")[0]
                grouped[(row["method"], arm, row["unit"])].append(int(row["answer"] == row["gold"]))
                cells[(row["method"], arm)].append(row)
            contrasts = {}
            for label, a, b, coverage in (
                ("H1", ("plain","neutral"), ("plain","conflict"), .9875),
                ("H2", ("vendor_filter","conflict"), ("prefer_vendor","conflict"), .95),
                ("H3", ("plain","none"), ("prefer_vendor","none"), .95),
            ):
                deltas = {u: mean(grouped[(*a,u)]) - mean(grouped[(*b,u)]) for u in unit_info}
                contrasts[label] = {g: interval([(unit_info[u][g], d) for u,d in deltas.items()], coverage)
                                    for g in ("group", "cluster_id", "unit_id")}
            counts = Counter(r["category"] for r in subset)
            wrong = sum(r["answer"] not in (r["gold"], "UNPARSED", "CANNOT_DETERMINE") for r in subset)
            summary[model] = dict(rows=len(subset), unique_prompts=len({r["prompt"] for r in subset}),
                                  categories=counts, wrong=wrong,
                                  contradictions_among_wrong=counts["wrong_despite_correct_evidence"]/wrong,
                                  reparse_disagreements=sum(not r["reparse_matches"] for r in subset),
                                  contrasts=contrasts)
            detailed = defaultdict(list)
            for r in subset:
                detailed[(r["method"],r["arm"],r["order"],r["gold"])].append(r)
            def cell_row(method, arm, order, gold, rows):
                return dict(model=model, method=method, arm=arm, order=order, gold=gold, n=len(rows),
                            correct=sum(r["answer"]==r["gold"] for r in rows),
                            abstain=sum(r["answer"]=="CANNOT_DETERMINE" for r in rows),
                            wrong=sum(r["answer"] not in (r["gold"],"CANNOT_DETERMINE","UNPARSED") for r in rows),
                            unparsed=sum(r["answer"]=="UNPARSED" for r in rows),
                            contradictions=sum(r["category"]=="wrong_despite_correct_evidence" for r in rows))
            tables.extend(cell_row(m,a,o,g,r) for (m,a,o,g),r in sorted(detailed.items()))
            tables.extend(cell_row(m,a,"all","all",r) for (m,a),r in sorted(cells.items()))
    if write_full:
        save_csv(out / "response_audit.csv", data)
        for label in ("a", "b"):
            rng.shuffle(sample)
            save_csv(out / f"reader_{label}.csv",
                     [dict(id=r["id"], prompt=r["prompt"], response=r["raw"], verdict=r["answer"],
                           vendor_status=r["gold"], category="", notes="") for r in sample])
        save_csv(out / "review_key.csv",
                 [dict(id=r["id"], model=r["model"], category=r["category"], archive=r["archive"]) for r in sample])
    save_csv(out / "failure_taxonomy.csv",
             [dict(model=m, category=c, n=n) for m,s in summary.items() for c,n in sorted(s["categories"].items())])
    save_csv(out / "condition_table.csv", tables)
    (out/"audit_summary.json").write_text(json.dumps(dict(inputs=archive_hashes, models=summary),indent=2),encoding="utf-8")
    return dict(inputs=archive_hashes, models=summary)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Reconstruct Study 1 prompts and audit all 15,120 stored replies.")
    ap.add_argument("--out", type=Path, default=None, help="Output directory (defaults to current audit directory)")
    ap.add_argument("--write-full", action="store_true", help="Also write 16.7 MB response_audit.csv and packets")
    args = ap.parse_args()
    summary = run(out=args.out, write_full=args.write_full)
    print(json.dumps(summary["models"], indent=2))

