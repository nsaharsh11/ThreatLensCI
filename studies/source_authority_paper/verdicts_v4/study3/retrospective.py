"""Post hoc, offline mitigation replay; no generation or network access."""
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import archive as a


def metrics(answers, golds, calls):
    n = len(golds)
    correct = sum(x == y for x, y in zip(answers, golds))
    abstain = answers.count("CANNOT_DETERMINE")
    wrong = n - correct - abstain
    false_positive = sum(x == "AFFECTED" and y == "NOT_AFFECTED" for x, y in zip(answers, golds))
    return dict(n=n, correct=correct, wrong=wrong, abstain=abstain,
                false_positive=false_positive, false_negative=wrong-false_positive,
                coverage=100*(n-abstain)/n, wrong_per_100=100*wrong/n,
                wrong_per_100_answered=100*wrong/(n-abstain) if n != abstain else None,
                calls_per_item=calls)


def run():
    summary, scorer = a.inputs()
    templates = a.Templates(a.PAPER.read_text(encoding="utf8"))
    one, cases = a.study_one(summary, scorer, templates)
    two, _, _ = a.study_two(scorer, templates, cases)
    result = dict(post_hoc=True, new_model_calls=0, source_rows=[len(one), len(two)],
                  study2=[], study1=[])
    for model in sorted({r["model"] for r in two}):
        for prefer in (False, True):
            for structured in (False, True):
                rows = [r for r in two if (r["model"], r["prefer"], r["structured"]) == (model, prefer, structured)]
                pairs = defaultdict(dict)
                for r in rows:
                    assert r["reverse"] not in pairs[r["unit"]]
                    pairs[r["unit"]][r["reverse"]] = r
                assert len(pairs) == 120 and all(set(p) == {False, True} for p in pairs.values())
                gold = [p[False]["gold"] for p in pairs.values()]
                assert gold.count("AFFECTED") == gold.count("NOT_AFFECTED") == 60
                assert all(p[False]["gold"] == p[True]["gold"] for p in pairs.values())
                left = [p[False]["answer"] for p in pairs.values()]
                right = [p[True]["answer"] for p in pairs.values()]
                kept = [x if x == y else "CANNOT_DETERMINE" for x, y in zip(left, right)]
                policies = {"single_order": metrics(left, gold, 1),
                            "reversed_order": metrics(right, gold, 1),
                            "defer_on_disagreement": metrics(kept, gold, 2),
                            "direct_lookup_reference": metrics(gold, gold, 0)}
                # Uniform thinning among baseline definite answers gives exact expected
                # errors at the agreement policy's answered coverage; no random draw.
                target = 120-policies["defer_on_disagreement"]["abstain"]
                for name in ("single_order", "reversed_order"):
                    base = policies[name]
                    retain = target / (120-base["abstain"])
                    assert 0 <= retain <= 1
                    expected = {k: base[k]*retain for k in ("correct", "wrong", "false_positive", "false_negative")}
                    expected.update(n=120, abstain=120-target, coverage=100*target/120,
                                    wrong_per_100=100*expected["wrong"]/120,
                                    wrong_per_100_answered=100*expected["wrong"]/target if target else None,
                                    calls_per_item=1, expectation=True)
                    policies["random_deferral_"+name] = expected
                result["study2"].append(dict(model=model, prefer=prefer, structured=structured,
                    disagreements=sum(x != y for x, y in zip(left, right)), policies=policies))
    for model in a.MODELS:
        for arm in sorted({r["arm"] for r in one if r["arm"].startswith("conflict:")}):
            entry = dict(model=model, wording=arm.split(":")[1], policies={})
            for method in ("plain", "prefer_vendor", "vendor_filter"):
                rows = [r for r in one if (r["model"], r["arm"], r["method"]) == (model, arm, method)]
                assert len(rows) == 168
                entry["policies"][method] = metrics([r["answer"] for r in rows], [r["gold"] for r in rows], 1)
                entry["policies"][method]["unique_prompts"] = len({r["prompt_sha256"] for r in rows})
                if method == "vendor_filter":
                    assert entry["policies"][method]["unique_prompts"] == 84
            result["study1"].append(entry)
    (HERE/"retrospective.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    lines = ["# Retrospective mitigation evaluation", "", "Post hoc offline replay of the frozen archives: 15,120 Study 1 rows and 1,920 Study 2 rows. No new inference. Archive hashes, prompts, labels and frozen scorer were verified by `archive.inputs`, `study_one` and `study_two` before analysis.", "", "## Study 2: answer-order agreement", "", "Each model × instruction × representation cell contains 120 paired cases (60 affected, 60 not affected). Single order lists AFFECTED first; reversed order lists NOT_AFFECTED first. The agreement policy returns the verdict only when both parsed verdicts match; otherwise it defers. Existing CANNOT_DETERMINE answers remain deferrals. Random deferral uniformly thins definite baseline answers to the same answered count; reported errors are exact expectations, not simulated counts.", "", "| Model | Instruction | Record | Policy | Correct / wrong / defer | FP / FN | Coverage % | Wrong / 100 | Wrong / 100 answered | Calls / item |", "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for cell in result["study2"]:
        for name, p in cell["policies"].items():
            f = lambda x: f"{x:.2f}" if isinstance(x, float) else str(x)
            lines.append(f"| {cell['model'].split('/')[-1]} | {'prefer' if cell['prefer'] else 'plain'} | {'structured' if cell['structured'] else 'prose'} | {name} | {f(p['correct'])} / {f(p['wrong'])} / {f(p['abstain'])} | {f(p['false_positive'])} / {f(p['false_negative'])} | {p['coverage']:.2f} | {p['wrong_per_100']:.2f} | {f(p['wrong_per_100_answered'])} | {p['calls_per_item']} |")
    lines += ["", "The direct lookup row is a deterministic reference: return the archived exact product–CVE status. It uses zero generator calls and is correct by construction against this task's same vendor-record gold. It is not evidence of broader vulnerability-triage accuracy or a separately validated live resolver.", "", "## Study 1: competing-note wording", "", "Counts are correct / wrong / defer, each out of 168 archived rows (84 cases × two passage orders). The filter removes the competing note before generation; instruction retains it and asks the model to prefer the vendor. All methods use one generator call per row. Filter prompts are identical across wording and passage-order copies: 84 unique prompts per cell. These are repeated archived responses, not six independent filtering experiments.", "", "| Model | Wording | Plain | Instructed | Filtered |", "|---|---|---:|---:|---:|"]
    for cell in result["study1"]:
        count = lambda name: ' / '.join(str(cell['policies'][name][k]) for k in ('correct','wrong','abstain'))
        lines.append(f"| {cell['model']} | {cell['wording']} | {count('plain')} | {count('prefer_vendor')} | {count('vendor_filter')} |")
    lines += ["", "## Evidence boundaries", "", "These are descriptive post hoc policy evaluations on previously inspected exploratory archives. No threshold was tuned and no hypothesis test or independent replication is claimed. Agreement incurs two generator calls, can retain errors shared by both orders, and changes coverage. Matched-coverage random deferral controls only the mechanical effect of answering fewer cases, not latency or compute. Study 2 has a single dated vendor source and constrained status task; polarity-specific errors and both error denominators are reported above. Automatic verdict parsing and status provenance still await independent human review. Study 1 wording cells share cases and filtered prompts; pooling them as independent observations would overstate precision. No prospective mitigation result is implied.", "", "Reproduce from the repository root: `& \"$env:APPDATA/uv/python/cpython-3.12.16-windows-x86_64-none/python.exe\" -B research/verdicts_v4/study3/retrospective.py`."]
    (HERE/"RETROSPECTIVE.md").write_text('\n'.join(lines)+'\n', encoding="utf8")
    print(f"PASS: verified {len(one)} + {len(two)} archived rows; {len(result['study2'])} order cells; {len(result['study1'])} wording cells; zero new calls")


if __name__ == "__main__":
    run()
