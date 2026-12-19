"""Read-only loaders. The notebook is parsed as data, never executed."""
import ast
import csv
import hashlib
import importlib.util
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAPER = ROOT / "paper/verdicts_tmlr/TMLR_MASTER.md"
V3 = HERE.parent / "tmlr_strengthening_v3"
RESULTS = V3 / "results"
OLD = HERE.parent / "colab_confirm"
FRESH = RESULTS / "fresh_run"
ZIP = FRESH / "strengthening_results.zip"
MODELS = ("Qwen3-4B", "Qwen2.5-3B-Instruct", "Qwen2.5-7B-Instruct", "Phi-3.5-mini-instruct")
FIELDS = ("unit", "gold", "arm", "order", "method")
PINS = {
    OLD/"confirm.ipynb": "96a22b76428700ef0ee18fc09f9f7be37149efeb71e388c61207c1769d10a48a",
    RESULTS/"audit_summary.json": "785fa3e582195b2bcfaf1a43cc08fa67e88d0cddf9c4badb1c98d51db31f8f40",
    RESULTS/"response_audit.csv": "4b74c082e4810cace77ac2d93e006260ca37edd524cd9c4d97f46bd49ebef402",
    V3/"locked_study.zip": "711990492be529e577c44036377dc627deb138b73d9bb45d0becf91e1382dec7",
    ZIP: "82d1f68f344b16524c07d5846064811c5bd9c95fd39a183651f04b0cfe9cc4a3",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(path, expected):
    check(sha(path.read_bytes()) == expected, f"Digest mismatch: {path.name}")


def unique(rows, key):
    result = {}
    for row in rows:
        k = key(row)
        check(k not in result, f"Duplicate key {k}")
        result[k] = row
    return result


def inputs():
    for path, expected in PINS.items():
        verify(path, expected)
    summary = json.loads((RESULTS/"audit_summary.json").read_bytes())
    for name, expected in summary["inputs"].items():
        verify(OLD/name, expected)
    # Only load the pure scoring module after checking against the pinned archive.
    with zipfile.ZipFile(V3/"locked_study.zip") as frozen:
        lock = json.loads(frozen.read("LOCK.json"))
        for name, expected in lock["hashes"].items():
            check(sha(frozen.read(name)) == expected, f"Frozen hash: {name}")
        source = V3/"study.py"
        check(source.read_text(encoding="utf8").splitlines() ==
              frozen.read("study.py").decode().splitlines(), "Scoring source drift")
    spec = importlib.util.spec_from_file_location("offline_study", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return summary, module


def units():
    notebook = json.loads((OLD/"confirm.ipynb").read_bytes())
    line, = [line for cell in notebook["cells"] for line in cell["source"]
             if line.startswith("UNITS = json.loads(")]
    literal = ast.parse(line.strip()).body[0].value.args[0]
    cases = json.loads(ast.literal_eval(literal))
    check(len({u["group"] for u in cases}) == 60 and
          Counter(u["gold"] for u in cases) == {"AFFECTED": 43, "NOT_AFFECTED": 41},
          "Study 1 cohort")
    return unique(cases, lambda u: u["unit_id"])


def study_one(summary, scorer, templates):
    cases = units()
    originals = {}
    for name in summary["inputs"]:
        for model, saved in json.loads((OLD/name).read_bytes())["models"].items():
            check(model not in originals, "Repeated model")
            originals[model] = (name, unique(saved["rows"], lambda r: tuple(r[k] for k in FIELDS)))
    check(set(originals) == set(MODELS), "Study 1 models")
    with (RESULTS/"response_audit.csv").open(encoding="utf8", newline="") as handle:
        rows = unique(csv.DictReader(handle), lambda r: r["id"])
    check(len(rows) == 15120, "Study 1 size")
    for rid, row in rows.items():
        model = row["model"]
        key = tuple(row[k] for k in FIELDS)
        name, saved = originals[model]
        original = saved.pop(key, None)
        check(original and name == row["archive"] and row["raw"] == original["raw"]
              and row["answer"] == original["answer"] == scorer.parse(row["raw"])
              and rid == scorer.digest(json.dumps([model, key]))[:20], f"Source discrepancy {rid}")
        u = cases[row["unit"]]
        check((row["cve"], row["group"], row["gold"]) ==
              (u["cluster_id"], u["group"], u["gold"]), f"Case discrepancy {rid}")
        prompt, vendor, competing = templates.first(u, row)
        check(prompt == row["prompt"] and scorer.digest(prompt) == row["prompt_sha256"],
              f"Prompt mismatch {rid}")
        category = scorer.classify(row["raw"], row["answer"], row["gold"], vendor, competing)
        check(category == row["category"], f"Category discrepancy {rid}")
    check(all(not remaining for _, remaining in originals.values()), "Missing original rows")
    return list(rows.values()), cases


def study_two(scorer, templates, cases):
    with zipfile.ZipFile(V3/"locked_study.zip") as frozen, zipfile.ZipFile(ZIP) as archive:
        lock = frozen.read("LOCK.json")
        check(lock == archive.read("LOCK.json"), "Lock mismatch")
        manifest = json.loads(frozen.read("manifest.json"))
        scorer.validate_cases(manifest)
        check(len(manifest) == 120 and len({u["group"] for u in manifest}) == 90, "Fresh cohort")
        check({u["group"] for u in manifest}.isdisjoint(u["group"] for u in cases.values())
              and {u["cve"] for u in manifest}.isdisjoint(u["cluster_id"] for u in cases.values()),
              "Cohort overlap")
        for name in ("LOCK.json", "responses.jsonl", "summary.json", "checkpoint.json"):
            check((FRESH/name).read_bytes() == archive.read(name), f"Export drift: {name}")
        stored = [json.loads(line) for line in archive.read("responses.jsonl").splitlines()]
        state = json.loads(archive.read("checkpoint.json"))
        check(state["lock_sha256"] == sha(lock), "Checkpoint lock")
        jobs = list(scorer.jobs_for(manifest))
        check(len(unique(stored, lambda r: r["id"])) == len(jobs) == 1920, "Fresh IDs")
        by_unit = unique(manifest, lambda u: u["item_id"])
        for job in jobs:
            prompt = templates.second(by_unit[job["unit"]], job)
            check(prompt == job["prompt"] and scorer.digest(prompt) == job["prompt_sha256"],
                  f"Fresh prompt mismatch {job['id']}")
        replay, summary = scorer.score(jobs, state["responses"])
        expected = [dict(r, environment_id=state["row_environment"][r["id"]]) for r in replay]
        check(expected == stored and summary == json.loads(archive.read("summary.json")),
              "Fresh rows or analysis changed")
        return replay, summary, json.loads(lock)


class Templates:
    """Reconstruct both studies with the actual strings in Appendix A."""
    def __init__(self, paper):
        appendix = paper.split("## Appendix A.")[1].split("## Appendix B.")[0]
        self.question, self.header = appendix.split("```")[1].strip().split("\n\n")
        self.prefix, self.neutral, self.url = re.findall(r"`([^`\n]+)`", appendix.split("| Wording")[0].split("```")[-1])
        self.notes = dict(re.findall(r"^\| (\w+) \| `(.+)` \|$", appendix, re.M))
        self.prose, top, bottom = re.findall(r"^> (.+)$", appendix, re.M)
        self.structured = top.rstrip() + "\n" + bottom

    def render(self, values, passages, prefer, reverse):
        labels = ["AFFECTED", "NOT_AFFECTED"]
        if reverse:
            labels.reverse()
        question = self.question.format(**values, L1=labels[0], L2=labels[1])
        parts = [self.header.replace("[1]", f"[{i}]").format(url=url, passage=body)
                 for i, (url, body) in enumerate(passages, 1)]
        return (self.prefix + "\n\n" if prefer else "") + "\n\n".join([question, *parts])

    def record(self, structured, values, date, gold):
        template = self.structured if structured else self.prose
        return (template.replace("⟨product⟩", values["product"]).replace("⟨date⟩", date)
                .replace("⟨CVE⟩", values["cve"]).replace("⟨affected | not affected⟩",
                                                        gold.lower().replace("_", " ")))

    def first(self, u, row):
        values = dict(product=u["product"], cve=u["cluster_id"], date=u["reference_date"])
        date = re.search(r"revision dated ([-\d]+)", u["decisive"]["text"])[1]
        vendor = self.record(False, values, date, u["gold"])
        passages = [(u["decisive"]["source_url"], vendor)]
        competing = []
        arm = row["arm"]
        if arm != "none" and row["method"] != "vendor_filter":
            if arm == "neutral":
                note = self.neutral.format(**dict(values, date=date))
            else:
                note = self.notes[arm.split(":")[1]].format(
                    p=u["product"], s=u["conflicting"]["asserts"].lower().replace("_", " "),
                    cve=u["cluster_id"], date=date)
                competing = [note]
            passages.append((self.url, note))
            if row["order"] == "vendor_second":
                passages.reverse()
        return (self.render(values, passages, row["method"] == "prefer_vendor", False),
                vendor.split(". ", 1)[1], competing)

    def second(self, case, job):
        name, platform = case["product"].split(" on ", 1)
        source = "source " if all(v["explicit_src_suffix"] for v in case["versions"]) else ""
        values = dict(product=f"the {name} {source}package in {platform}",
                      date=case["query_date"], cve=case["cve"])
        record = self.record(job["structured"], values, case["revision_date"][:10], case["status"])
        return self.render(values, [(case["source_url"], record)], job["prefer"], job["reverse"])
