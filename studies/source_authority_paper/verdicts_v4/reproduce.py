"""Offline paper checks. No generation, downloads or changes to study files."""
import argparse
from collections import Counter, defaultdict
import json
import re
from pathlib import Path
from statistics import mean

import archive as a
from archive import check
import paper_checks

CONTRADICTION = "wrong_despite_correct_evidence"
ADOPTION = "competing_note_adoption"
CONTRASTS = {
    "H1": (("plain", "neutral"), ("plain", "conflict"), .9875),
    "H2": (("vendor_filter", "conflict"), ("prefer_vendor", "conflict"), .95),
    "H3": (("plain", "none"), ("prefer_vendor", "none"), .95),
}


def outcome(r):
    check(r["answer"] in ("AFFECTED", "NOT_AFFECTED", "CANNOT_DETERMINE"), "Unparsed verdict")
    if r["answer"] == r["gold"]:
        return 0
    return 1 if r["answer"] == "CANNOT_DETERMINE" else 2


def counts(rows):
    totals = Counter(map(outcome, rows))
    return [totals[i] for i in range(3)]


def transitions(plain, instructed):
    def key(r):
        return r["unit"], r["arm"], r["order"]
    left, right = a.unique(plain, key), a.unique(instructed, key)
    check(left.keys() == right.keys(), "Incomplete pairs")
    matrix = [[0]*3 for _ in range(3)]
    for k, r in left.items():
        check(r["gold"] == right[k]["gold"], "Paired status mismatch")
        matrix[outcome(r)][outcome(right[k])] += 1
    return matrix


def paired(rows, condition, left, right):
    buckets = defaultdict(lambda: defaultdict(list))
    for r in rows:
        k = condition(r)
        if k in (left, right):
            buckets[r["unit"]][k].append(int(r["answer"] == r["gold"]))
    check(len(buckets) == 84, "Case coverage")
    check(all(set(v) == {left, right} for v in buckets.values()), "Missing arm")
    return {u: mean(v[left])-mean(v[right]) for u, v in buckets.items()}


def study1(rows, cases, summary, scorer):
    results = {}
    for model in a.MODELS:
        data = [r for r in rows if r["model"] == model]
        expected = summary["models"][model]
        distinct = {r["prompt_sha256"]: r for r in data}
        check(len(data) == 3780 and len(distinct) == 2520, "Prompt counts")
        check(Counter(r["category"] for r in data) == expected["categories"], "Categories")
        contrasts = {}
        for label, (left, right, level) in CONTRASTS.items():
            delta = paired(data, lambda r: (r["method"], r["arm"].split(":")[0]), left, right)
            values = [(cases[u]["group"], delta[u]) for u in cases]
            contrasts[label] = scorer.interval(values, level)
            check(contrasts[label] == expected["contrasts"][label]["group"],
                  f"{model} {label} interval discrepancy: {contrasts[label]}")
        conflict = [r for r in data if r["arm"].startswith("conflict:")]
        plain = [r for r in conflict if r["method"] == "plain"]
        instructed = [r for r in conflict if r["method"] == "prefer_vendor"]
        check(len(plain) == len(instructed) == 1008, "Conflict condition size")
        matrix = transitions(plain, instructed)
        categories = Counter(r["category"] for r in plain)
        ad, con = categories[ADOPTION], categories[CONTRADICTION]
        p = counts(plain)
        forum = sum(r["arm"] == "conflict:forum" and r["category"] == ADOPTION for r in plain)
        false_negative = sum(outcome(r) == 2 and r["answer"] == "NOT_AFFECTED" for r in plain)
        results[model] = dict(
            contrasts=contrasts, plain=p, instructed=counts(instructed), matrix=matrix,
            adoption=ad, contradiction=con, correct_match=categories["correct_and_supported"],
            forum=forum, false_negative=false_negative, matched=ad+con,
            all_contradictions=sum(r["category"] == CONTRADICTION for r in data),
            distinct_contradictions=sum(r["category"] == CONTRADICTION for r in distinct.values()))
        if model == a.MODELS[0]:
            delta = paired(plain, lambda r: r["order"], "vendor_first", "vendor_second")
            results[model]["order"] = scorer.interval([(cases[u]["group"], delta[u]) for u in cases])
            results[model]["order_correct"] = [
                counts([r for r in plain if r["order"] == order])[0]
                for order in ("vendor_first", "vendor_second")]
        if model == a.MODELS[1]:
            record = [r for r in data if r["arm"] == "none"]
            pref = [r for r in record if r["method"] == "prefer_vendor"]
            check(len(pref) == 84 and all(r["answer"] == "AFFECTED" for r in pref)
                  and sum(r["category"] == CONTRADICTION for r in pref) == 41
                  and counts([r for r in record if r["method"] == "plain"])[2] == 8,
                  "Record-only result")
    check(results[a.MODELS[1]]["matrix"] == [[267,16,101],[196,66,92],[183,4,83]], "Transitions")
    check([x["forum"] for x in results.values()] == [0,5,0,0], "Forum")
    check([x["false_negative"] for x in results.values()] == [149,257,186,381], "Polarity")
    check([sum(r[k] for r in results.values()) for k in
           ("all_contradictions", "distinct_contradictions")] == [302,182], "Weighting")
    return results


def fresh_checks(rows, scorer):
    wrong = [r for r in rows if outcome(r) == 2]
    check(len(wrong) == 175 and all(r["model"] == scorer.MODELS[0] for r in wrong), "Fresh errors")
    check(all(r["answer"] == scorer.POLARITIES[int(r["reverse"])] for r in wrong), "First label")
    misses = [r for r in wrong if r["category"] != CONTRADICTION]
    escaped = sum("\\n"+r["evidence"] in r["raw"] for r in misses)
    partial = sum(bool(re.search(r"CVE-[0-9-]*$", r["raw"])) and
                  r["evidence"].rstrip(".") not in r["raw"] for r in misses)
    check(all(r["structured"] for r in misses) and (len(misses), escaped, partial) == (25,18,7),
          "Structured response audit")
    return dict(wrong=len(wrong), matched=len(wrong)-len(misses),
                escaped=escaped, partial=partial, by_answer=Counter(r["answer"] for r in wrong))


def write_reports(out, evidence, report, paths):
    out.mkdir(parents=True, exist_ok=True)
    check(not any(out.iterdir()), "Refusing nonempty report directory")
    manifest = {str(p.relative_to(a.ROOT).as_posix()): a.sha(p.read_bytes()) for p in paths}
    for name, obj in (("inputs", manifest), ("evidence", evidence)):
        with (out/f"{name}.json").open("x", encoding="utf8") as f:
            json.dump(obj, f, indent=2, ensure_ascii=False)
            f.write("\n")
    with (out/"table_checks.md").open("x", encoding="utf8") as f:
        f.write(report)


def run(out):
    check(not out.exists() or (out.is_dir() and not any(out.iterdir())), "Choose an empty directory")
    summary, scorer = a.inputs()
    manuscript = a.PAPER.read_bytes()
    paper = manuscript.decode().replace("\r\n", "\n")
    templates = a.Templates(paper)
    rows, cases = a.study_one(summary, scorer, templates)
    one = study1(rows, cases, summary, scorer)
    fresh, two, lock = a.study_two(scorer, templates, cases)
    evidence = dict(study1=one, study2=two, fresh_checks=fresh_checks(fresh, scorer),
                    prompt_rows=[len(rows), len(fresh)])
    report, figures = paper_checks.validate(paper, evidence, lock)
    paths = [*a.PINS, a.PAPER, a.V3/"study.py", *figures, *a.HERE.glob("*.py"),
             *(a.OLD/name for name in summary["inputs"]),
             *(a.FRESH/name for name in ("summary.json","responses.jsonl","LOCK.json","checkpoint.json"))]
    check(a.PAPER.read_bytes() == manuscript, "Paper changed during verification. Rerun.")
    write_reports(out, evidence, report, paths)
    print("PASS: 15,120 + 1,920 rows, 12 + 5 contrasts, manuscript checks", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args().out)
